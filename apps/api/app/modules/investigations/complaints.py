"""DR-07 v0.10: the Weaviate collection of screened review comments (spec §5, §6.4, §6.6, §9).

What is stored and searched for the complaint lookup `get_delivery_complaints`. The network
calls go through `app.core.weaviate` (plan §18 #16); this module only decides what is sent:

- at build time, per review: review ID, score, answer date, screened comment and its vector;
- at search time: the query vector, the candidate review IDs, the distance and the limit.

No seller, order, customer or product ID is ever sent (spec §13 OQ-22). Only the collection
named by `WEAVIATE_COLLECTION` is ever created or deleted (spec §13 OQ-25).
"""

from __future__ import annotations

import json
import math
import re
import sqlite3
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import date
from typing import Callable, Sequence

from app.core import config
from app.core.llm import create_embeddings
from app.core.weaviate import WeaviateClient, WeaviateUnavailable, get_weaviate_client
from app.modules.investigations.service import (
    ComplaintCandidate,
    Figure,
    Subject,
    complaint_candidates,
    complaints_figure,
)

MAX_DISTANCE = 0.60  # spec §13 OQ-23; revisited in the quality check
MAX_HITS = 5  # BR94
WRITE_BATCH_SIZE = 100
WRITE_TIMEOUT_SECONDS = 60.0
SCHEMA_TIMEOUT_SECONDS = 30.0
# Build only (plan §18 #21): on a 429 the same request is sent again after each wait, then
# the build fails as before. The search never retries.
BUILD_RETRY_WAITS = (2.0, 5.0, 10.0, 20.0, 30.0)
REVIEW_ID = re.compile(r"[0-9a-f]{32}")  # spec §9: checked before it is written into a query

# Object IDs are UUID v5 of the review ID, so a rebuild gives the same IDs (spec §5).
OBJECT_NAMESPACE = uuid.UUID("5b1f3c1e-6f0a-5c4e-9a57-0d4e8f2c7a10")


class ComplaintsUnavailable(Exception):
    """The complaint search cannot be used; `kind` is logged (never a URL, key or text)."""

    def __init__(self, kind: str):
        super().__init__(kind)
        self.kind = kind


@dataclass(frozen=True)
class ComplaintObject:
    """One review as stored in Weaviate: exactly the spec §5 fields."""

    review_id: str
    score: int
    answered_on: date
    comment: str  # already screened
    vector: Sequence[float]


@dataclass(frozen=True)
class Hit:
    review_id: str
    distance: float


def object_id(review_id: str) -> str:
    return str(uuid.uuid5(OBJECT_NAMESPACE, review_id))


def collection_schema(collection: str) -> dict:
    """The class definition: app-supplied vectors (no vectorizer), cosine distance."""
    return {
        "class": collection,
        "description": "Screened Olist review comments for the DR-07 complaint lookup",
        "vectorizer": "none",
        "vectorIndexConfig": {"distance": "cosine"},
        "properties": [
            {"name": "review_id", "dataType": ["text"], "tokenization": "field"},
            {"name": "score", "dataType": ["int"]},
            {"name": "answered_on", "dataType": ["text"], "tokenization": "field"},
            {"name": "comment", "dataType": ["text"]},
        ],
    }


def connect(*, http=None) -> tuple[WeaviateClient, str]:
    """The configured client and collection name, or `ComplaintsUnavailable("not_configured")`."""
    collection = config.weaviate_collection()
    if collection is None:
        raise ComplaintsUnavailable("not_configured")
    try:
        return get_weaviate_client(http=http), collection
    except WeaviateUnavailable as exc:
        raise ComplaintsUnavailable(exc.kind) from exc


def _checked_collection(collection: str) -> str:
    if collection != config.weaviate_collection():
        raise ValueError("only the configured collection is ever touched")
    return collection


def _sleep(seconds: float) -> None:
    time.sleep(seconds)


def _build_request(client: WeaviateClient, method: str, path: str, **kwargs):
    """One build-time request, retried only when Weaviate answers 429 (plan §18 #21)."""
    for wait in (*BUILD_RETRY_WAITS, None):
        try:
            return client.request(method, path, **kwargs)
        except WeaviateUnavailable as exc:
            if exc.kind != "rate_limited" or wait is None:
                raise ComplaintsUnavailable(exc.kind) from exc
        _sleep(wait)
    raise AssertionError("unreachable")


def delete_collection(client: WeaviateClient, collection: str) -> None:
    """Delete the configured collection; a missing one is not an error."""
    name = _checked_collection(collection)
    _build_request(client, "DELETE", f"/v1/schema/{name}", timeout=SCHEMA_TIMEOUT_SECONDS, allow=(404,))


def ensure_collection(client: WeaviateClient, collection: str) -> None:
    """Create the configured collection with the spec §5 properties."""
    name = _checked_collection(collection)
    _build_request(client, "POST", "/v1/schema", body=collection_schema(name), timeout=SCHEMA_TIMEOUT_SECONDS)


def _finite(vector: Sequence[float]) -> list[float]:
    values = [float(v) for v in vector]
    if not values or not all(math.isfinite(v) for v in values):
        raise ComplaintsUnavailable("bad_vector")
    return values


def write_objects(
    client: WeaviateClient,
    collection: str,
    objects: Sequence[ComplaintObject],
    *,
    batch_size: int = WRITE_BATCH_SIZE,
) -> int:
    """Write `objects` in batches; any object Weaviate rejects fails the whole write."""
    name = _checked_collection(collection)
    written = 0
    for start in range(0, len(objects), batch_size):
        batch = objects[start : start + batch_size]
        body = {
            "objects": [
                {
                    "class": name,
                    "id": object_id(o.review_id),
                    "properties": {
                        "review_id": o.review_id,
                        "score": int(o.score),
                        "answered_on": o.answered_on.isoformat(),
                        "comment": o.comment,
                    },
                    "vector": _finite(o.vector),
                }
                for o in batch
            ]
        }
        answer = _build_request(client, "POST", "/v1/batch/objects", body=body, timeout=WRITE_TIMEOUT_SECONDS)
        if not isinstance(answer, list) or len(answer) != len(batch):
            raise ComplaintsUnavailable("bad_response")
        for item in answer:
            result = item.get("result") if isinstance(item, dict) else None
            if not isinstance(result, dict) or result.get("errors"):
                raise ComplaintsUnavailable("write_rejected")
        written += len(batch)
    return written


def search_query(collection: str, vector: Sequence[float], review_ids: Sequence[str]) -> str:
    """The GraphQL `Get` of spec §6.4. Every value written into it is checked first:
    the collection name by config, the IDs against ^[0-9a-f]{32}$, the vector as finite floats."""
    name = _checked_collection(collection)
    ids = [i for i in review_ids if REVIEW_ID.fullmatch(i)]
    return (
        "{ Get { " + name + "("
        f"nearVector: {{vector: {json.dumps(_finite(vector))}, distance: {MAX_DISTANCE}}}, "
        f'where: {{path: ["review_id"], operator: ContainsAny, valueText: {json.dumps(ids)}}}, '
        f"limit: {MAX_HITS}"
        ") { review_id comment _additional { distance } } } }"
    )


def search(
    client: WeaviateClient,
    collection: str,
    vector: Sequence[float],
    review_ids: Sequence[str],
    *,
    timeout: float,
) -> list[Hit]:
    """The candidates closest to `vector`: at most 5, each within 0.60, closest first.

    IDs that are not 32 lower-case hexadecimal characters are left out of the query; with
    none left, no request is made. A hit is kept only if its review ID is among the
    candidates and its distance is a number within 0.60, whatever Weaviate answered.
    """
    allowed = {i for i in review_ids if REVIEW_ID.fullmatch(i)}
    if not allowed:
        return []
    query = search_query(collection, vector, sorted(allowed))
    try:
        data = client.graphql(query, timeout=timeout)
    except WeaviateUnavailable as exc:
        raise ComplaintsUnavailable(exc.kind) from exc
    found = (data.get("Get") or {}).get(collection) if isinstance(data.get("Get"), dict) else None
    if not isinstance(found, list):
        raise ComplaintsUnavailable("bad_response")
    hits: dict[str, Hit] = {}
    for item in found:
        if not isinstance(item, dict):
            raise ComplaintsUnavailable("bad_response")
        review_id = item.get("review_id")
        extra = item.get("_additional")
        distance = extra.get("distance") if isinstance(extra, dict) else None
        if not isinstance(review_id, str) or review_id not in allowed or isinstance(distance, bool) or not isinstance(distance, (int, float)):
            continue
        if not math.isfinite(distance) or distance > MAX_DISTANCE:
            continue
        if review_id not in hits or distance < hits[review_id].distance:
            hits[review_id] = Hit(review_id, float(distance))
    return sorted(hits.values(), key=lambda h: (h.distance, h.review_id))[:MAX_HITS]


# --- the lookup itself (spec §6.5, §6.6, §7 step 3a; BR93–BR96; T24) ---------------------------

# Spec §13 OQ-24: a fixed text naming delivery problems; it holds no data. In English, the
# language of the review comments since they were translated.
QUERY_TEXT = ("late delivery, the product did not arrive, order not received, delivery delay, "
              "damaged or wrong product")
MAX_WAIT_SECONDS = 5.0  # spec §13 OQ-26: each of the embedding and the search
MAX_COMMENT_CHARS = 300  # spec §6.6: each comment sent to the AI

_query_vector: list[float] | None = None
_query_lock = threading.Lock()


def clear_cache() -> None:
    """Forget the query vector (tests)."""
    global _query_vector
    with _query_lock:
        _query_vector = None


def query_vector(openai_client, *, timeout: float) -> list[float]:
    """The fixed query text's vector, embedded once per process and kept in memory.

    One attempt, no retry, waiting at most `timeout`. A failure is not kept, so a later
    investigation tries again.
    """
    global _query_vector
    with _query_lock:
        if _query_vector is not None:
            return _query_vector
    (vector,) = create_embeddings([QUERY_TEXT], client=openai_client, timeout=timeout, max_retries=0)
    vector = _finite(vector)
    with _query_lock:
        _query_vector = vector
    return vector


@dataclass(frozen=True)
class ComplaintsResult:
    figure: Figure
    comments: list[str]  # for the AI's tool message only; never returned or logged
    outcome: str  # for the log: found, none, no_seller, not_configured or the failure kind


def _wait(time_left: Callable[[], float]) -> float:
    left = time_left()
    if left <= 0:
        raise ComplaintsUnavailable("timeout")
    return min(MAX_WAIT_SECONDS, left / 2)


def delivery_complaints(
    db: sqlite3.Connection,
    subject: Subject,
    *,
    openai_client,
    time_left: Callable[[], float],
) -> ComplaintsResult:
    """`get_delivery_complaints` for one order (spec §7 step 3a).

    The seller's past low-score screened comments come from the local database; Weaviate
    only ranks them. Every failure gives `complaints.found` null ("Not available") and no
    comments, and the investigation goes on (BR96). The comments returned are the local,
    screened ones, never text from Weaviate (plan §18 #18).
    """
    candidates: list[ComplaintCandidate] | None = None
    try:
        candidates = complaint_candidates(db, subject)
        if candidates is None:
            return ComplaintsResult(complaints_figure(None, candidates=0), [], "no_seller")
        if not candidates:
            return ComplaintsResult(complaints_figure(0, candidates=0), [], "none")
        client, collection = connect()
        try:
            vector = query_vector(openai_client, timeout=_wait(time_left))
            hits = search(client, collection, vector, [c.review_id for c in candidates],
                          timeout=_wait(time_left))
        finally:
            client.close()
    except ComplaintsUnavailable as exc:
        return ComplaintsResult(complaints_figure(None, candidates=0), [], exc.kind)
    except Exception as exc:  # noqa: BLE001 - any failure here is "Not available" (BR96)
        return ComplaintsResult(complaints_figure(None, candidates=0), [], type(exc).__name__)
    by_id = {c.review_id: c for c in candidates}
    comments = [by_id[h.review_id].comment[:MAX_COMMENT_CHARS] for h in hits]
    return ComplaintsResult(complaints_figure(len(hits), candidates=len(candidates)), comments,
                            "found" if hits else "none")
