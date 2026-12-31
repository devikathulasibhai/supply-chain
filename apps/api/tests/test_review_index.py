"""DR-06: the review documents folder (spec tasks/work/OV-04/DR-06/spec.md §5, §6.3, §6.4)."""

import json
import os
import shutil
import sqlite3
from datetime import date

import pytest

from app.modules.reviews import index as review_index
from app.modules.reviews.index import (
    IndexUnavailable,
    ReviewDocument,
    load_index,
    normalise,
    write_index,
)

D = date(2026, 6, 30)


@pytest.fixture(autouse=True)
def fresh_index_cache():
    review_index.clear_cache()
    yield
    review_index.clear_cache()


def write(path, vectors, model="m", dimensions=3, documents=None):
    return write_index(path, model=model, dimensions=dimensions, as_of=D, screening_version="1",
                       built_at="2026-12-29T00:00:00Z", vectors=vectors, documents=documents)


def test_the_folder_holds_documents_vectors_ids_and_a_manifest(tmp_path):
    path = tmp_path / "docs"
    documents = {"a": ReviewDocument(date(2026, 5, 1), 2, "Chegou atrasado"),
                 "b": ReviewDocument(date(2026, 5, 2), 5, "Tudo certo")}
    assert write(path, [("a", [3.0, 4.0, 0.0]), ("b", [0.0, 0.0, 2.0])], documents=documents) == 2
    assert sorted(p.name for p in path.iterdir()) == ["documents", "manifest.json", "review_ids.txt",
                                                      "vectors.bin"]
    assert sorted(p.name for p in (path / "documents").iterdir()) == ["a.md", "b.md"]
    assert (path / "documents" / "a.md").read_text(encoding="utf-8") == (
        "# Review a\n\n- Score: 2 of 5\n- Answered on: 2026-05-01\n\nChegou atrasado\n"
    )
    assert (path / "review_ids.txt").read_text(encoding="utf-8") == "a\nb\n"
    meta = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    assert meta == {"model": "m", "dimensions": 3, "as_of": "2026-06-30", "screening_version": "1",
                    "built_at": "2026-12-29T00:00:00Z", "reviews": 2}
    index = load_index(path, model="m", dimensions=3)
    assert list(index.vectors["a"]) == pytest.approx([0.6, 0.8, 0.0])
    assert list(index.vectors["b"]) == pytest.approx([0.0, 0.0, 1.0])


def test_a_vector_of_the_wrong_size_is_refused(tmp_path):
    with pytest.raises(ValueError):
        write(tmp_path / "docs", [("a", [1.0, 2.0])])


@pytest.mark.parametrize("review_id", ["../x", "a/b", "a\nb", ""])
def test_a_review_id_that_is_not_a_plain_name_is_never_used_as_a_path(tmp_path, review_id):
    with pytest.raises(ValueError):
        write(tmp_path / "docs", [(review_id, [1.0, 0.0, 0.0])])
    assert not (tmp_path / "x").exists()


def test_oq08_a_missing_folder_is_unavailable(tmp_path):
    with pytest.raises(IndexUnavailable):
        load_index(tmp_path / "absent", model="m", dimensions=3)


@pytest.mark.parametrize("model, dimensions", [("other", 3), ("m", 4)])
def test_oq08_a_folder_built_for_another_model_or_size_is_unavailable(tmp_path, model, dimensions):
    path = tmp_path / "docs"
    write(path, [("a", [1.0, 0.0, 0.0])])
    with pytest.raises(IndexUnavailable):
        load_index(path, model=model, dimensions=dimensions)


@pytest.mark.parametrize("damage", ["no manifest", "bad manifest", "short vectors", "extra id"])
def test_an_incomplete_or_damaged_folder_is_unavailable(tmp_path, damage):
    path = tmp_path / "docs"
    write(path, [("a", [1.0, 0.0, 0.0]), ("b", [0.0, 1.0, 0.0])])
    if damage == "no manifest":
        (path / "manifest.json").unlink()
    elif damage == "bad manifest":
        (path / "manifest.json").write_text("not json", encoding="utf-8")
    elif damage == "short vectors":
        (path / "vectors.bin").write_bytes((path / "vectors.bin").read_bytes()[:-4])
    else:
        (path / "review_ids.txt").write_text("a\nb\nc\n", encoding="utf-8")
    with pytest.raises(IndexUnavailable):
        load_index(path, model="m", dimensions=3)


def test_a_folder_that_is_not_review_documents_is_unavailable(tmp_path):
    (tmp_path / "docs").mkdir()
    with pytest.raises(IndexUnavailable):
        load_index(tmp_path / "docs", model="m", dimensions=3)


def test_the_folder_is_read_once_per_state(tmp_path, monkeypatch):
    path = tmp_path / "docs"
    write(path, [("a", [1.0, 0.0, 0.0])])
    reads = []
    real_read = review_index._read
    monkeypatch.setattr(review_index, "_read", lambda p: reads.append(p) or real_read(p))
    load_index(path, model="m", dimensions=3)
    load_index(path, model="m", dimensions=3)
    assert len(reads) == 1
    shutil.rmtree(path)
    write(path, [("a", [1.0, 0.0, 0.0]), ("b", [0.0, 1.0, 0.0])])
    os.utime(path / "manifest.json", ns=(1, 1))  # a different folder state
    assert set(load_index(path, model="m", dimensions=3).vectors) == {"a", "b"}
    assert len(reads) == 2


def test_normalise_keeps_a_zero_vector():
    assert list(normalise([0.0, 0.0])) == [0.0, 0.0]


# --- T7: the build command (spec §6.3) ---------------------------------------------------

import hashlib  # noqa: E402

from app.core import llm  # noqa: E402
from tests.test_llm_embeddings import FakeEmbeddingClient  # noqa: E402
from tests.test_review_evidence import build as build_db  # noqa: E402,F401
from tests.test_review_evidence import past, review  # noqa: E402
from tests.test_risk_orders import fresh_cache, make_db, open_db, rk2_order  # noqa: E402,F401


class SizedFakeClient(FakeEmbeddingClient):
    """Returns vectors of the size the call asks for."""

    def create(self, **kwargs):
        self.vectors = [[1.0] + [0.0] * (kwargs["dimensions"] - 1) for _ in kwargs["input"]]
        return super().create(**kwargs)


def three_reviews():
    pairs = [rk2_order("t1"), past("ps1"), past("ps2"), past("ps3")]
    reviews = [review("a", "ps1"), review("b", "ps2", text="Liguei no (11) 98765-4321"),
               review("name", "ps3", text="Falei com a Sra. Helena"),
               review("c", "ps3"), review("late", "ps1", answered="2026-07-02 10:00:00")]
    return pairs, reviews


def run_build(db, path, client, batch_size=500):
    return review_index.build(db, path, client=client, model="m", dimensions=2, as_of=D,
                              built_at="2026-12-29T00:00:00+00:00", batch_size=batch_size)


def test_build_embeds_screened_reviews_in_batches_and_writes_screened_documents(build_db, open_db, tmp_path):
    db = open_db(build_db(*three_reviews()))
    client = FakeEmbeddingClient()
    path = tmp_path / "docs"
    result = run_build(db, path, client, batch_size=2)
    assert result == review_index.BuildResult(read=4, screened_out=1, embedded=3)
    assert [len(call["input"]) for call in client.calls] == [2, 1]
    sent = [text for call in client.calls for text in call["input"]]
    assert "Falei com a Sra. Helena" not in sent  # screened out: never sent (AC-79)
    assert all("98765" not in text for text in sent)  # the phone number is replaced first
    index = load_index(path, model="m", dimensions=2)
    assert set(index.vectors) == {"a", "b", "c"}
    assert index.screening_version == "3"  # spec §13 OQ-12, then the English rules
    documents = sorted(p.name for p in (path / "documents").iterdir())
    assert documents == ["a.md", "b.md", "c.md"]  # the comment naming a person has no document
    written = "".join((path / "documents" / name).read_text(encoding="utf-8") for name in documents)
    assert "98765" not in written and "[removed]" in written  # the phone number is replaced
    assert "Helena" not in written
    assert not (tmp_path / "docs.tmp").exists() and not (tmp_path / "docs.old").exists()


def test_a_rebuild_replaces_the_old_folder(build_db, open_db, tmp_path):
    db = open_db(build_db(*three_reviews()))
    path = tmp_path / "docs"
    run_build(db, path, FakeEmbeddingClient())
    (path / "documents" / "stale.md").write_text("old", encoding="utf-8")
    run_build(db, path, FakeEmbeddingClient())
    assert not (path / "documents" / "stale.md").exists()
    assert set(load_index(path, model="m", dimensions=2).vectors) == {"a", "b", "c"}
    assert not (tmp_path / "docs.tmp").exists() and not (tmp_path / "docs.old").exists()


def folder_digest(path):
    digest = hashlib.sha256()
    for file in sorted(p for p in path.rglob("*") if p.is_file()):
        digest.update(str(file.relative_to(path)).encode() + b"\0" + file.read_bytes())
    return digest.hexdigest()


def test_a_failed_batch_leaves_the_old_folder_unchanged(build_db, open_db, tmp_path):
    db = open_db(build_db(*three_reviews()))
    path = tmp_path / "docs"
    run_build(db, path, FakeEmbeddingClient())
    before = folder_digest(path)
    with pytest.raises(RuntimeError):
        run_build(db, path, FakeEmbeddingClient(error=RuntimeError("rate limited")))
    assert folder_digest(path) == before
    assert not (tmp_path / "docs.tmp").exists()


def test_the_command_needs_a_key_and_writes_nothing_without_one(monkeypatch, tmp_path, capsys):
    llm.get_llm_client.cache_clear()
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("REVIEW_INDEX_PATH", str(tmp_path / "docs"))
    assert review_index.main() == 1
    assert not (tmp_path / "docs").exists()
    assert "not built" in capsys.readouterr().out
    llm.get_llm_client.cache_clear()


def test_the_command_reads_the_database_and_writes_the_configured_index(build_db, monkeypatch, tmp_path, capsys):
    database = build_db(*three_reviews())
    before = hashlib.sha256(database.read_bytes()).hexdigest()
    client = SizedFakeClient()
    monkeypatch.setattr(llm, "get_llm_client", lambda: client)
    monkeypatch.setenv("DATABASE_PATH", str(database))
    monkeypatch.setenv("REVIEW_INDEX_PATH", str(tmp_path / "docs"))
    assert review_index.main() == 0
    out = capsys.readouterr().out
    assert "4 reviews read, 1 screened out, 3 embedded" in out
    assert hashlib.sha256(database.read_bytes()).hexdigest() == before  # the database is only read
    assert set(load_index(tmp_path / "docs", model="text-embedding-3-small", dimensions=256).vectors) == {"a", "b", "c"}


def test_the_command_reports_a_failed_call_and_exits_non_zero(build_db, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(llm, "get_llm_client", lambda: FakeEmbeddingClient(error=RuntimeError("boom")))
    monkeypatch.setenv("DATABASE_PATH", str(build_db(*three_reviews())))
    monkeypatch.setenv("REVIEW_INDEX_PATH", str(tmp_path / "docs"))
    assert review_index.main() == 1
    assert "not built (RuntimeError)" in capsys.readouterr().out
    assert not (tmp_path / "docs").exists()


def test_t15_the_build_gives_each_batch_longer_limits_than_a_request(build_db, monkeypatch, tmp_path):
    from app.core import llm
    from app.modules.risks import service

    seen = []
    real = llm.create_embeddings

    def spy(texts, **kwargs):
        seen.append((kwargs["timeout"], kwargs["max_retries"]))
        return real(texts, **kwargs)

    monkeypatch.setattr(llm, "create_embeddings", spy)
    pairs = [past(f"ps{i}") for i in range(3)]
    reviews = [review(f"r{i}", f"ps{i}") for i in range(3)]
    db = sqlite3.connect(build_db(pairs, reviews))
    try:
        review_index.build(db, tmp_path / "docs", client=SizedFakeClient(), model="m", dimensions=2,
                           as_of=service.DATA_DATE, built_at="t", batch_size=2)
    finally:
        db.close()
    assert seen == [(review_index.BATCH_TIMEOUT_SECONDS, review_index.BATCH_MAX_RETRIES)] * 2
    assert review_index.BATCH_TIMEOUT_SECONDS > llm.EMBEDDING_TIMEOUT_SECONDS
