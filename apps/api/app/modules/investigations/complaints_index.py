"""DR-07 v0.10: build the Weaviate collection for the complaint lookup (spec §6.3, §13 OQ-25).

    python -m app.modules.investigations.complaints_index      (from apps/api)

Reads `DATABASE_PATH` read-only, screens every past review comment with DR-06's `screen()`,
embeds the kept comments with `llm.create_embeddings`, then deletes and recreates the
collection named by `WEAVIATE_COLLECTION` and writes one object per review. It sends the
screened comments to OpenAI and to Weaviate Cloud and costs money: a person runs it, never a
request or a test. Only that one collection is ever deleted or created. If embedding fails,
Weaviate is not touched; if anything fails after the old collection is deleted, the half-built
collection is deleted too, so the lookup answers "Not available" until a rebuild.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from app.core.llm import create_embeddings
from app.modules.investigations import complaints
from app.modules.reviews.evidence import screen
from app.modules.reviews.index import BATCH_MAX_RETRIES, BATCH_SIZE, BATCH_TIMEOUT_SECONDS
from app.modules.risks import service


@dataclass(frozen=True)
class BuildResult:
    read: int
    screened_out: int
    written: int


def build(
    db: sqlite3.Connection,
    *,
    openai_client,
    weaviate_client,
    collection: str,
    model: str,
    dimensions: int,
    as_of: date,
    batch_size: int = BATCH_SIZE,
    write_batch_size: int = complaints.WRITE_BATCH_SIZE,
) -> BuildResult:
    """Screen, embed and write every usable past review into a fresh `collection`."""
    rows = service.index_reviews(db, as_of)
    kept = [(row, text) for row in rows if (text := screen(row.text)) is not None]
    objects: list[complaints.ComplaintObject] = []
    for start in range(0, len(kept), batch_size):
        batch = kept[start : start + batch_size]
        vectors = create_embeddings(
            [text for _, text in batch], client=openai_client, model=model, dimensions=dimensions,
            timeout=BATCH_TIMEOUT_SECONDS, max_retries=BATCH_MAX_RETRIES,
        )
        objects.extend(
            complaints.ComplaintObject(row.review_id, row.score, row.answered_on, text, vector)
            for (row, text), vector in zip(batch, vectors)
        )
    # Every vector is ready: only now is the collection replaced.
    complaints.delete_collection(weaviate_client, collection)
    try:
        complaints.ensure_collection(weaviate_client, collection)
        written = complaints.write_objects(weaviate_client, collection, objects, batch_size=write_batch_size)
    except BaseException:
        try:
            complaints.delete_collection(weaviate_client, collection)
        except Exception:  # noqa: BLE001 - the first failure is the one reported
            pass
        raise
    return BuildResult(read=len(rows), screened_out=len(rows) - len(kept), written=written)


def main() -> int:
    """Build the collection from DATABASE_PATH; 0 on success, 1 on any failure."""
    from app.core import config
    from app.core.llm import EMBEDDING_DIMENSIONS, LLMNotConfiguredError, get_llm_client

    try:
        openai_client = get_llm_client()
    except LLMNotConfiguredError as exc:
        print(f"Complaint collection not built: {exc}")
        return 1
    try:
        weaviate_client, collection = complaints.connect()
    except complaints.ComplaintsUnavailable:
        print("Complaint collection not built: set WEAVIATE_URL (https://) and WEAVIATE_API_KEY, "
              "and a WEAVIATE_COLLECTION of letters and digits starting with a capital.")
        return 1
    database = config.database_path()
    conn = sqlite3.connect(f"{Path(database).resolve().as_uri()}?mode=ro", uri=True)
    try:
        result = build(
            conn,
            openai_client=openai_client,
            weaviate_client=weaviate_client,
            collection=collection,
            model=config.openai_embedding_model(),
            dimensions=EMBEDDING_DIMENSIONS,
            as_of=service.DATA_DATE,
        )
    except Exception as exc:  # noqa: BLE001 - report the kind only, never a URL, key or text
        kind = getattr(exc, "kind", type(exc).__name__)
        print(f"Complaint collection not built ({kind}). If the old collection was already deleted, "
              "the lookup answers \"Not available\" until a rebuild.")
        return 1
    finally:
        conn.close()
        weaviate_client.close()
    print(
        f"Collection {collection} written: {result.read} reviews read, "
        f"{result.screened_out} screened out, {result.written} written."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
