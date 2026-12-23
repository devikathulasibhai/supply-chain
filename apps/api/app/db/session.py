import sqlite3
from collections.abc import Iterator

from fastapi import HTTPException, status

from app.core.config import database_path


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency: a read-only connection to the Olist database.

    Responds 503 if the database has not been built yet (see app.db.importer).
    """
    path = database_path()
    if not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Olist database not found. Run `npm run data:import` first.",
        )
    conn = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()
