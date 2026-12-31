import sqlite3
from collections.abc import Iterator
from pathlib import Path

from fastapi import HTTPException, status

from app.core.config import database_path, decisions_db_path


DATABASE_MISSING = "Olist database not found. Run `npm run data:import` first."


def connect_readonly(path: Path) -> sqlite3.Connection:
    """A read-only connection to the database at ``path``, rows by column name."""
    # FastAPI runs a sync dependency and its route in different worker threads, so the
    # connection must not be tied to the thread that opened it. Each request still has its
    # own connection, used by one thread at a time (OV-08 plan §18 #16).
    conn = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency: a read-only connection to the Olist database.

    Responds 503 if the database has not been built yet (see app.db.importer).
    """
    path = database_path()
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=DATABASE_MISSING)
    conn = connect_readonly(path)
    try:
        yield conn
    finally:
        conn.close()


def get_decisions_db() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency: a read-write connection to the DR-07 decision store.

    The store is a separate file (`DECISIONS_DB_PATH`), never the imported database; it is
    created on first use and its pending migrations are applied (spec DR-07 §5, §13 OQ-02).
    Responds 503 DECISIONS_UNAVAILABLE when it cannot be opened or migrated.
    """
    from app.modules.investigations.decisions import DecisionsUnavailable, migrate

    unavailable = HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail={"code": DecisionsUnavailable.code, "message": DecisionsUnavailable.message},
    )
    path = decisions_db_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(path)
    except (sqlite3.Error, OSError) as exc:
        raise unavailable from exc
    try:
        migrate(conn)
    except DecisionsUnavailable as exc:
        conn.close()
        raise unavailable from exc
    try:
        yield conn
    finally:
        conn.close()
