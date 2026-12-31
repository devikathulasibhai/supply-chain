"""DR-06: the review documents, a folder that review evidence searches (RAG).

The folder (REVIEW_INDEX_PATH, default data/review-documents) holds:

- documents/<review_id>.md: one document per screened, commented review answered on or
  before D, with its ID, score, answer date and screened comment (personal details
  already replaced, comments that may name a person left out);
- vectors.bin: one normalised float32 embedding per document, in the order of
- review_ids.txt: one review ID per line;
- manifest.json: the embedding model and size, D, the screening version, the build time
  and the document count. It is written last, so a folder without it is not used.

It is never written into the imported database (constitution.md §3.4.10). The API only
reads the manifest, the IDs and the vectors; the documents are there to be read by people.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import sqlite3
import threading
from array import array
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

MANIFEST = "manifest.json"
VECTORS = "vectors.bin"
IDS = "review_ids.txt"
DOCUMENTS = "documents"
_SAFE_NAME = re.compile(r"^[A-Za-z0-9_-]{1,100}$")


class IndexUnavailable(Exception):
    """The folder is missing, unreadable, or built for another model or size."""


@dataclass(frozen=True)
class ReviewIndex:
    model: str
    dimensions: int
    as_of: str
    screening_version: str
    vectors: dict[str, array]


@dataclass(frozen=True)
class ReviewDocument:
    """What one review's document says: its answer date, score and screened comment."""

    answered_on: date
    score: int
    text: str


def normalise(vector: Sequence[float]) -> array:
    """The vector scaled to length 1, as float32 (a zero vector stays zero)."""
    length = math.sqrt(sum(x * x for x in vector))
    if length == 0:
        return array("f", vector)
    return array("f", (x / length for x in vector))


def document_name(review_id: str) -> str:
    """The document's file name; an ID that is not a plain name is never used as a path."""
    if not _SAFE_NAME.match(review_id):
        raise ValueError("a review ID that cannot be a file name")
    return f"{review_id}.md"


def document_text(review_id: str, document: ReviewDocument) -> str:
    return (
        f"# Review {review_id}\n\n"
        f"- Score: {document.score} of 5\n"
        f"- Answered on: {document.answered_on.isoformat()}\n\n"
        f"{document.text}\n"
    )


def write_index(
    path: Path,
    *,
    model: str,
    dimensions: int,
    as_of: date,
    screening_version: str,
    built_at: str,
    vectors: Iterable[tuple[str, Sequence[float]]],
    documents: Mapping[str, ReviewDocument] | None = None,
) -> int:
    """Write a new review-documents folder at `path` (which must not exist); return the count."""
    path = Path(path)
    path.mkdir(parents=True)
    folder = path / DOCUMENTS
    folder.mkdir()
    ids: list[str] = []
    with open(path / VECTORS, "wb") as out:
        for review_id, vector in vectors:
            if len(vector) != dimensions:
                raise ValueError(f"vector of {len(vector)} values, expected {dimensions}")
            name = document_name(review_id)  # also refuses an ID with a line break
            normalise(vector).tofile(out)
            ids.append(review_id)
            if documents is not None and review_id in documents:
                (folder / name).write_text(document_text(review_id, documents[review_id]),
                                           encoding="utf-8")
    (path / IDS).write_text("".join(f"{review_id}\n" for review_id in ids), encoding="utf-8")
    manifest = {
        "model": model,
        "dimensions": dimensions,
        "as_of": as_of.isoformat(),
        "screening_version": screening_version,
        "built_at": built_at,
        "reviews": len(ids),
    }
    (path / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return len(ids)


_cache: dict[tuple, ReviewIndex] = {}
_cache_lock = threading.Lock()


def clear_cache() -> None:
    with _cache_lock:
        _cache.clear()


def file_key(path: Path) -> tuple | None:
    """The folder's identity and state (from its manifest), or None when there is none."""
    key = []
    for name in (MANIFEST, VECTORS, IDS):
        try:
            stat = os.stat(Path(path) / name)
        except OSError:
            return None
        key += [stat.st_size, stat.st_mtime_ns]
    return (os.path.abspath(path), *key)


def load_index(path: Path, *, model: str, dimensions: int) -> ReviewIndex:
    """The folder at `path`, read once per state; IndexUnavailable if unusable (spec §13 OQ-08)."""
    key = file_key(path)
    if key is None:
        raise IndexUnavailable("no review documents folder")
    with _cache_lock:
        index = _cache.get(key)
    if index is None:
        index = _read(Path(path))
        with _cache_lock:
            _cache.clear()  # keep only the current folder state
            _cache[key] = index
    if index.model != model or index.dimensions != dimensions:
        raise IndexUnavailable("the review documents were embedded with another model")
    return index


def _read(path: Path) -> ReviewIndex:
    try:
        meta = json.loads((path / MANIFEST).read_text(encoding="utf-8"))
        dimensions = int(meta["dimensions"])
        ids = (path / IDS).read_text(encoding="utf-8").splitlines()
        values = array("f")
        values.frombytes((path / VECTORS).read_bytes())
        if dimensions <= 0 or len(values) != len(ids) * dimensions or len(ids) != int(meta["reviews"]):
            raise IndexUnavailable("the review documents folder is incomplete")
        vectors = {
            review_id: values[n * dimensions : (n + 1) * dimensions] for n, review_id in enumerate(ids)
        }
        return ReviewIndex(
            model=str(meta["model"]),
            dimensions=dimensions,
            as_of=str(meta["as_of"]),
            screening_version=str(meta["screening_version"]),
            vectors=vectors,
        )
    except IndexUnavailable:
        raise
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise IndexUnavailable("the review documents folder cannot be read") from exc


def _remove(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


def _swap_in(new: Path, path: Path) -> None:
    """Put the finished folder `new` at `path`, removing the old one only after the move."""
    old = path.with_name(path.name + ".old")
    _remove(old)
    if path.exists():
        os.replace(path, old)
    try:
        os.replace(new, path)
    except OSError:
        if old.exists() and not path.exists():
            os.replace(old, path)  # put the old folder back
        raise
    _remove(old)


# --- The build command (spec §6.3): python -m app.modules.reviews.index -----------

BATCH_SIZE = 500
# A batch of 500 texts is slower than the one query text of a request (10 s, 1 retry), and one
# failed batch discards the whole build, so batches wait longer and retry more.
BATCH_TIMEOUT_SECONDS = 60.0
BATCH_MAX_RETRIES = 3


@dataclass(frozen=True)
class BuildResult:
    read: int
    screened_out: int
    embedded: int


def build(
    db: sqlite3.Connection,
    path: Path,
    *,
    client,
    model: str,
    dimensions: int,
    as_of: date,
    built_at: str,
    batch_size: int = BATCH_SIZE,
) -> BuildResult:
    """Screen and embed every usable review into a new review-documents folder at `path`.

    The folder is written beside `path` under a temporary name and replaces `path` only
    when every batch succeeded and every file is written; on any failure the old folder
    stays as it was.
    """
    from app.core.llm import create_embeddings
    from app.modules.risks import service
    from app.modules.reviews.evidence import SCREENING_VERSION, screen

    rows = service.index_reviews(db, as_of)
    documents = {
        row.review_id: ReviewDocument(row.answered_on, row.score, text)
        for row in rows
        if (text := screen(row.text)) is not None
    }
    kept = [(review_id, document.text) for review_id, document in documents.items()]
    vectors: list[tuple[str, list[float]]] = []
    for start in range(0, len(kept), batch_size):
        batch = kept[start : start + batch_size]
        embedded = create_embeddings(
            [text for _, text in batch], client=client, model=model, dimensions=dimensions,
            timeout=BATCH_TIMEOUT_SECONDS, max_retries=BATCH_MAX_RETRIES,
        )
        vectors.extend((review_id, vector) for (review_id, _), vector in zip(batch, embedded))
    path = Path(path)
    temporary = path.with_name(path.name + ".tmp")
    _remove(temporary)
    try:
        write_index(
            temporary,
            model=model,
            dimensions=dimensions,
            as_of=as_of,
            screening_version=SCREENING_VERSION,
            built_at=built_at,
            vectors=vectors,
            documents=documents,
        )
        _swap_in(temporary, path)
    finally:
        _remove(temporary)
    return BuildResult(read=len(rows), screened_out=len(rows) - len(kept), embedded=len(vectors))


def main() -> int:
    """Build the review documents from DATABASE_PATH into REVIEW_INDEX_PATH; 0 on success."""
    from datetime import datetime, timezone

    from app.core import config
    from app.core.llm import EMBEDDING_DIMENSIONS, LLMNotConfiguredError, get_llm_client
    from app.modules.risks.service import DATA_DATE

    try:
        client = get_llm_client()
    except LLMNotConfiguredError as exc:
        print(f"Review documents not built: {exc}")
        return 1
    database = config.database_path()
    target = config.review_index_path()
    conn = sqlite3.connect(f"{Path(database).resolve().as_uri()}?mode=ro", uri=True)
    try:
        result = build(
            conn,
            target,
            client=client,
            model=config.openai_embedding_model(),
            dimensions=EMBEDDING_DIMENSIONS,
            as_of=DATA_DATE,
            built_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
    except Exception as exc:  # noqa: BLE001 - report any failure and keep the old index
        print(f"Review documents not built ({type(exc).__name__}); any earlier folder is unchanged.")
        return 1
    finally:
        conn.close()
    print(
        f"Review documents written to {target}: {result.read} reviews read, "
        f"{result.screened_out} screened out, {result.embedded} embedded."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
