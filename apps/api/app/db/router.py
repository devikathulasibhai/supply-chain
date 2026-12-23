import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.db.olist import TABLES
from app.db.session import get_db

router = APIRouter(prefix="/dataset", tags=["dataset"])


class TableStatus(BaseModel):
    name: str
    source_file: str
    loaded: bool
    rows: int | None


class DatasetStatus(BaseModel):
    source: str
    tables: list[TableStatus]


@router.get("", response_model=DatasetStatus)
def dataset_status(db: Annotated[sqlite3.Connection, Depends(get_db)]) -> DatasetStatus:
    """Which Olist tables are loaded, and how many rows each holds."""
    existing = {
        row["name"] for row in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    }
    tables = []
    for table in TABLES:
        loaded = table.name in existing
        rows = db.execute(f'SELECT COUNT(*) FROM "{table.name}"').fetchone()[0] if loaded else None
        tables.append(
            TableStatus(name=table.name, source_file=table.csv_file, loaded=loaded, rows=rows)
        )
    return DatasetStatus(source="kaggle:olistbr/brazilian-ecommerce", tables=tables)
