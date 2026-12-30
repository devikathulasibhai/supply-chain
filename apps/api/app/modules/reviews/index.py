"""DR-06: the review index, a separate SQLite file of review vectors (spec §5, §6.3, §6.4).

The file holds one normalised float32 vector per screened, commented review answered
on or before D, and no review text. It is never written into the imported database
(constitution.md §3.4.10). The API only reads it.
"""

from __future__ import annotations

import math
import os
import sqlite3
import threading
from array import array
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

_SCHEMA = (
    "CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
    "CREATE TABLE review_vectors (review_id TEXT PRIMARY KEY, vector BLOB NOT NULL)",
)


class IndexUnavailable(Exception):
    """The index file is missing, unreadable, or built for another model or size."""


@dataclass(frozen=True)
class ReviewIndex:
    model: str
    dimensions: int
    as_of: str
    screening_version: str
    vectors: dict[str, array]


def normalise(vector: Sequence[float]) -> array:
    """The vector scaled to length 1, as float32 (a zero vector stays zero)."""
    length = math.sqrt(sum(x * x for x in vector))
    if length == 0:
        return array("f", vector)
    return array("f", (x / length for x in vector))


def write_index(
    path: Path,
    *,
    model: str,
    dimensions: int,
    as_of: date,
    screening_version: str,
    built_at: str,
    vectors: Iterable[tuple[str, Sequence[float]]],
) -> int:
    """Write a new index file at `path` (which must not exist); return the review count."""
    conn = sqlite3.connect(path)
    try:
        for statement in _SCHEMA:
            conn.execute(statement)
        count = 0
        for review_id, vector in vectors:
            if len(vector) != dimensions:
                raise ValueError(f"vector of {len(vector)} values, expected {dimensions}")
            conn.execute(
                "INSERT INTO review_vectors (review_id, vector) VALUES (?, ?)",
                (review_id, normalise(vector).tobytes()),
            )
            count += 1
        conn.executemany(
            "INSERT INTO meta (key, value) VALUES (?, ?)",
            [
                ("model", model),
                ("dimensions", str(dimensions)),
                ("as_of", as_of.isoformat()),
                ("screening_version", screening_version),
                ("built_at", built_at),
                ("reviews", str(count)),
            ],
        )
        conn.commit()
    finally:
        conn.close()
    return count


_cache: dict[tuple, ReviewIndex] = {}
_cache_lock = threading.Lock()


def clear_cache() -> None:
    with _cache_lock:
        _cache.clear()


def file_key(path: Path) -> tuple | None:
    """The file's identity and state, or None when it does not exist."""
    try:
        stat = os.stat(path)
    except OSError:
        return None
    return (os.path.abspath(path), stat.st_size, stat.st_mtime_ns)


def load_index(path: Path, *, model: str, dimensions: int) -> ReviewIndex:
    """The index at `path`, read once per file state; IndexUnavailable if unusable (spec §13 OQ-08)."""
    key = file_key(path)
    if key is None:
        raise IndexUnavailable("no review index file")
    with _cache_lock:
        index = _cache.get(key)
    if index is None:
        index = _read(path)
        with _cache_lock:
            _cache.clear()  # keep only the current file state
            _cache[key] = index
    if index.model != model or index.dimensions != dimensions:
        raise IndexUnavailable("the review index was built for another embedding model")
    return index


def _read(path: Path) -> ReviewIndex:
    try:
        conn = sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode=ro", uri=True)
    except sqlite3.Error as exc:
        raise IndexUnavailable("the review index cannot be opened") from exc
    try:
        meta = dict(conn.execute("SELECT key, value FROM meta").fetchall())
        dimensions = int(meta["dimensions"])
        vectors: dict[str, array] = {}
        for review_id, blob in conn.execute("SELECT review_id, vector FROM review_vectors"):
            vector = array("f")
            vector.frombytes(blob)
            if len(vector) != dimensions:
                raise IndexUnavailable("a vector in the review index has the wrong size")
            vectors[review_id] = vector
        return ReviewIndex(
            model=meta["model"],
            dimensions=dimensions,
            as_of=meta["as_of"],
            screening_version=meta["screening_version"],
            vectors=vectors,
        )
    except (sqlite3.Error, KeyError, ValueError) as exc:
        raise IndexUnavailable("the review index cannot be read") from exc
    finally:
        conn.close()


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
    """Screen and embed every usable review into a new index at `path`.

    The index is written to a temporary file that replaces `path` only when every
    batch succeeded; on any failure the old index stays as it was.
    """
    from app.core.llm import create_embeddings
    from app.modules.risks import service
    from app.modules.reviews.evidence import SCREENING_VERSION, screen

    rows = service.index_reviews(db, as_of)
    kept = [(row.review_id, text) for row in rows if (text := screen(row.text)) is not None]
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
    if temporary.exists():
        temporary.unlink()
    try:
        write_index(
            temporary,
            model=model,
            dimensions=dimensions,
            as_of=as_of,
            screening_version=SCREENING_VERSION,
            built_at=built_at,
            vectors=vectors,
        )
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()
    return BuildResult(read=len(rows), screened_out=len(rows) - len(kept), embedded=len(vectors))


def main() -> int:
    """Build the review index from DATABASE_PATH into REVIEW_INDEX_PATH; 0 on success."""
    from datetime import datetime, timezone

    from app.core import config
    from app.core.llm import EMBEDDING_DIMENSIONS, LLMNotConfiguredError, get_llm_client
    from app.modules.risks.service import DATA_DATE

    try:
        client = get_llm_client()
    except LLMNotConfiguredError as exc:
        print(f"Review index not built: {exc}")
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
        print(f"Review index not built ({type(exc).__name__}); any earlier index is unchanged.")
        return 1
    finally:
        conn.close()
    print(
        f"Review index written to {target}: {result.read} reviews read, "
        f"{result.screened_out} screened out, {result.embedded} embedded."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
