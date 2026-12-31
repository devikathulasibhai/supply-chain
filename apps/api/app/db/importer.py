"""Load the Kaggle CSVs (Olist, plus the retail store inventory set) into the SQLite database the API reads.

Usage, from apps/api:

    python -m app.db.importer [--raw-dir DIR] [--db PATH]

The database is rebuilt from scratch on every run. It is written to a temporary
file first and swapped into place only when every table has loaded, so a failed
import never leaves a half-built database behind. CSVs that are not present are
skipped with a warning; a CSV whose header does not match the catalogue in
``app.db.olist`` stops the import.
"""

import argparse
import csv
import os
import sqlite3
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from app.core.config import database_path, olist_raw_dir
from app.db.olist import TABLES, Table

BATCH_SIZE = 10_000

# Some review comments are long; raise the csv module's default field limit.
csv.field_size_limit(10_000_000)


class OlistImportError(Exception):
    """A CSV could not be loaded as the catalogue expects."""


@dataclass
class ImportResult:
    loaded: dict[str, int]  # table name -> rows
    missing: list[str]  # CSV file names not found


def _create_table(conn: sqlite3.Connection, table: Table) -> None:
    cols = [f'"{name}" {sql_type}' for name, sql_type in table.columns]
    if table.primary_key:
        cols.append("PRIMARY KEY (" + ", ".join(f'"{c}"' for c in table.primary_key) + ")")
    conn.execute(f'CREATE TABLE "{table.name}" ({", ".join(cols)})')


def _create_indexes(conn: sqlite3.Connection, table: Table) -> None:
    for column in table.indexes:
        conn.execute(f'CREATE INDEX "ix_{table.name}_{column}" ON "{table.name}" ("{column}")')


def _rows(csv_path: Path, table: Table) -> Iterator[list[str | None]]:
    # utf-8-sig drops the byte-order mark some of the Olist files start with.
    with csv_path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header != table.expected_header:
            raise OlistImportError(
                f"{csv_path.name}: header {header} does not match expected {table.expected_header}"
            )
        width = len(header)
        for line_no, row in enumerate(reader, start=2):
            if len(row) != width:
                raise OlistImportError(f"{csv_path.name}:{line_no}: expected {width} fields, got {len(row)}")
            # Empty cells become NULL; SQLite's column affinity converts numeric text.
            yield [value if value != "" else None for value in row]


def _load_table(conn: sqlite3.Connection, csv_path: Path, table: Table) -> int:
    _create_table(conn, table)
    placeholders = ", ".join("?" for _ in table.columns)
    insert = f'INSERT INTO "{table.name}" VALUES ({placeholders})'
    count = 0
    batch: list[list[str | None]] = []
    for row in _rows(csv_path, table):
        batch.append(row)
        if len(batch) >= BATCH_SIZE:
            conn.executemany(insert, batch)
            count += len(batch)
            batch.clear()
    if batch:
        conn.executemany(insert, batch)
        count += len(batch)
    _create_indexes(conn, table)
    return count


# The geolocation CSV repeats each zip prefix about fifty times with slightly different points
# (1,000,163 rows for 19,015 prefixes). Nothing in the app reads it, so it is kept compact: one
# row per prefix, with the average point and the most common city and state.
GEOLOCATION = "olist_geolocation"
_COMPACT_GEOLOCATION = """
INSERT INTO "{new}"
SELECT a.geolocation_zip_code_prefix, a.lat, a.lng, c.geolocation_city, c.geolocation_state
  FROM (SELECT geolocation_zip_code_prefix, AVG(geolocation_lat) AS lat, AVG(geolocation_lng) AS lng
          FROM "{old}" GROUP BY geolocation_zip_code_prefix) a
  JOIN (SELECT geolocation_zip_code_prefix, geolocation_city, geolocation_state,
               ROW_NUMBER() OVER (PARTITION BY geolocation_zip_code_prefix
                                  ORDER BY COUNT(*) DESC, geolocation_city, geolocation_state) AS rank
          FROM "{old}" GROUP BY geolocation_zip_code_prefix, geolocation_city, geolocation_state) c
    ON c.geolocation_zip_code_prefix = a.geolocation_zip_code_prefix AND c.rank = 1
 ORDER BY a.geolocation_zip_code_prefix
"""


def compact_geolocation(conn: sqlite3.Connection) -> int:
    """Replace the geolocation table with one row per zip prefix; returns its rows.

    Run inside a transaction. The table keeps its name, columns and index.
    """
    table = next(t for t in TABLES if t.name == GEOLOCATION)
    staging = Table(name=GEOLOCATION + "_compact", csv_file=table.csv_file, columns=table.columns)
    conn.execute(f'DROP TABLE IF EXISTS "{staging.name}"')
    _create_table(conn, staging)
    conn.execute(_COMPACT_GEOLOCATION.format(new=staging.name, old=GEOLOCATION))
    conn.execute(f'DROP TABLE "{GEOLOCATION}"')
    conn.execute(f'ALTER TABLE "{staging.name}" RENAME TO "{GEOLOCATION}"')
    _create_indexes(conn, table)
    return conn.execute(f'SELECT COUNT(*) FROM "{GEOLOCATION}"').fetchone()[0]


def import_olist(raw_dir: Path, db_path: Path) -> ImportResult:
    """Rebuild ``db_path`` from the CSVs in ``raw_dir``."""
    result = ImportResult(loaded={}, missing=[])
    present = [t for t in TABLES if (raw_dir / t.csv_file).is_file()]
    result.missing = [t.csv_file for t in TABLES if t not in present]
    if not present:
        raise OlistImportError(f"No Olist CSV files found in {raw_dir}")

    db_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = db_path.with_name(db_path.name + ".tmp")
    tmp_path.unlink(missing_ok=True)

    conn = sqlite3.connect(tmp_path)
    try:
        conn.execute("PRAGMA journal_mode = OFF")
        conn.execute("PRAGMA synchronous = OFF")
        for table in present:
            with conn:
                result.loaded[table.name] = _load_table(conn, raw_dir / table.csv_file, table)
                if table.name == GEOLOCATION:
                    result.loaded[table.name] = compact_geolocation(conn)
        conn.execute("VACUUM")  # the dropped full geolocation table leaves free pages behind
    except BaseException:
        conn.close()
        tmp_path.unlink(missing_ok=True)
        raise
    conn.close()

    os.replace(tmp_path, db_path)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--raw-dir", type=Path, default=olist_raw_dir())
    parser.add_argument("--db", type=Path, default=database_path())
    args = parser.parse_args(argv)

    try:
        result = import_olist(args.raw_dir, args.db)
    except OlistImportError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    for name, rows in result.loaded.items():
        print(f"loaded {name}: {rows:,} rows")
    for csv_file in result.missing:
        print(f"warning: {csv_file} not found in {args.raw_dir}; skipped", file=sys.stderr)
    print(f"database written to {args.db}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
