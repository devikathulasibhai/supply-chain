"""DR-06: the review index file (spec tasks/work/OV-04/DR-06/spec.md §5, §6.3, §6.4)."""

import os
import sqlite3
from datetime import date

import pytest

from app.modules.reviews import index as review_index
from app.modules.reviews.index import IndexUnavailable, load_index, normalise, write_index

D = date(2018, 6, 30)


@pytest.fixture(autouse=True)
def fresh_index_cache():
    review_index.clear_cache()
    yield
    review_index.clear_cache()


def write(path, vectors, model="m", dimensions=3):
    return write_index(path, model=model, dimensions=dimensions, as_of=D, screening_version="1",
                       built_at="2026-12-29T00:00:00Z", vectors=vectors)


def test_the_index_holds_only_ids_and_normalised_vectors_with_its_metadata(tmp_path):
    path = tmp_path / "index.db"
    assert write(path, [("a", [3.0, 4.0, 0.0]), ("b", [0.0, 0.0, 2.0])]) == 2
    conn = sqlite3.connect(path)
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    columns = [row[1] for row in conn.execute("PRAGMA table_info(review_vectors)")]
    meta = dict(conn.execute("SELECT key, value FROM meta"))
    conn.close()
    assert tables == {"meta", "review_vectors"}
    assert columns == ["review_id", "vector"]  # no review text is stored (spec §5)
    assert meta == {"model": "m", "dimensions": "3", "as_of": "2018-06-30", "screening_version": "1",
                    "built_at": "2026-12-29T00:00:00Z", "reviews": "2"}
    index = load_index(path, model="m", dimensions=3)
    assert list(index.vectors["a"]) == pytest.approx([0.6, 0.8, 0.0])
    assert list(index.vectors["b"]) == pytest.approx([0.0, 0.0, 1.0])


def test_a_vector_of_the_wrong_size_is_refused(tmp_path):
    with pytest.raises(ValueError):
        write(tmp_path / "index.db", [("a", [1.0, 2.0])])


def test_oq08_a_missing_index_file_is_unavailable(tmp_path):
    with pytest.raises(IndexUnavailable):
        load_index(tmp_path / "absent.db", model="m", dimensions=3)


@pytest.mark.parametrize("model, dimensions", [("other", 3), ("m", 4)])
def test_oq08_an_index_built_for_another_model_or_size_is_unavailable(tmp_path, model, dimensions):
    path = tmp_path / "index.db"
    write(path, [("a", [1.0, 0.0, 0.0])])
    with pytest.raises(IndexUnavailable):
        load_index(path, model=model, dimensions=dimensions)


def test_a_file_that_is_not_an_index_is_unavailable(tmp_path):
    path = tmp_path / "index.db"
    sqlite3.connect(path).close()  # an empty SQLite file
    with pytest.raises(IndexUnavailable):
        load_index(path, model="m", dimensions=3)


def test_the_index_is_read_once_per_file_state(tmp_path, monkeypatch):
    path = tmp_path / "index.db"
    write(path, [("a", [1.0, 0.0, 0.0])])
    reads = []
    real_read = review_index._read
    monkeypatch.setattr(review_index, "_read", lambda p: reads.append(p) or real_read(p))
    load_index(path, model="m", dimensions=3)
    load_index(path, model="m", dimensions=3)
    assert len(reads) == 1
    os.remove(path)
    write(path, [("a", [1.0, 0.0, 0.0]), ("b", [0.0, 1.0, 0.0])])
    os.utime(path, ns=(1, 1))  # a different file state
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
               review("c", "ps3"), review("late", "ps1", answered="2018-07-02 10:00:00")]
    return pairs, reviews


def run_build(db, path, client, batch_size=500):
    return review_index.build(db, path, client=client, model="m", dimensions=2, as_of=D,
                              built_at="2026-12-29T00:00:00+00:00", batch_size=batch_size)


def test_build_embeds_screened_reviews_in_batches_and_stores_no_text(build_db, open_db, tmp_path):
    db = open_db(build_db(*three_reviews()))
    client = FakeEmbeddingClient()
    path = tmp_path / "index.db"
    result = run_build(db, path, client, batch_size=2)
    assert result == review_index.BuildResult(read=4, screened_out=1, embedded=3)
    assert [len(call["input"]) for call in client.calls] == [2, 1]
    sent = [text for call in client.calls for text in call["input"]]
    assert "Falei com a Sra. Helena" not in sent  # screened out: never sent (AC-79)
    assert all("98765" not in text for text in sent)  # the phone number is replaced first
    index = load_index(path, model="m", dimensions=2)
    assert set(index.vectors) == {"a", "b", "c"}
    assert index.screening_version == "2"  # spec §13 OQ-12
    assert not (tmp_path / "index.db.tmp").exists()


def test_a_failed_batch_leaves_the_old_index_unchanged(build_db, open_db, tmp_path):
    db = open_db(build_db(*three_reviews()))
    path = tmp_path / "index.db"
    run_build(db, path, FakeEmbeddingClient())
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    with pytest.raises(RuntimeError):
        run_build(db, path, FakeEmbeddingClient(error=RuntimeError("rate limited")))
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before
    assert not (tmp_path / "index.db.tmp").exists()


def test_the_command_needs_a_key_and_writes_nothing_without_one(monkeypatch, tmp_path, capsys):
    llm.get_llm_client.cache_clear()
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("REVIEW_INDEX_PATH", str(tmp_path / "index.db"))
    assert review_index.main() == 1
    assert not (tmp_path / "index.db").exists()
    assert "not built" in capsys.readouterr().out
    llm.get_llm_client.cache_clear()


def test_the_command_reads_the_database_and_writes_the_configured_index(build_db, monkeypatch, tmp_path, capsys):
    database = build_db(*three_reviews())
    before = hashlib.sha256(database.read_bytes()).hexdigest()
    client = SizedFakeClient()
    monkeypatch.setattr(llm, "get_llm_client", lambda: client)
    monkeypatch.setenv("DATABASE_PATH", str(database))
    monkeypatch.setenv("REVIEW_INDEX_PATH", str(tmp_path / "index.db"))
    assert review_index.main() == 0
    out = capsys.readouterr().out
    assert "4 reviews read, 1 screened out, 3 embedded" in out
    assert hashlib.sha256(database.read_bytes()).hexdigest() == before  # the database is only read
    assert set(load_index(tmp_path / "index.db", model="text-embedding-3-small", dimensions=256).vectors) == {"a", "b", "c"}


def test_the_command_reports_a_failed_call_and_exits_non_zero(build_db, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(llm, "get_llm_client", lambda: FakeEmbeddingClient(error=RuntimeError("boom")))
    monkeypatch.setenv("DATABASE_PATH", str(build_db(*three_reviews())))
    monkeypatch.setenv("REVIEW_INDEX_PATH", str(tmp_path / "index.db"))
    assert review_index.main() == 1
    assert "not built (RuntimeError)" in capsys.readouterr().out
    assert not (tmp_path / "index.db").exists()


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
        review_index.build(db, tmp_path / "index.db", client=SizedFakeClient(), model="m", dimensions=2,
                           as_of=service.DATA_DATE, built_at="t", batch_size=2)
    finally:
        db.close()
    assert seen == [(review_index.BATCH_TIMEOUT_SECONDS, review_index.BATCH_MAX_RETRIES)] * 2
    assert review_index.BATCH_TIMEOUT_SECONDS > llm.EMBEDDING_TIMEOUT_SECONDS
