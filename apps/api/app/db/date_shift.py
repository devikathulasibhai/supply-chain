"""Move the Kaggle CSVs' dates onto the app's timeline, so each dataset's latest year is 2026.

Usage, from apps/api, after unzipping the Kaggle CSVs and before ``python -m app.db.importer``:

    python -m app.db.date_shift [--raw-dir DIR] [--backup-dir DIR]

The Kaggle downloads end before 2026; the app's fixed data date (``risks.service.DATA_DATE``) is
on the shifted timeline, so a fresh download must be shifted once before it is imported.

Policy:

- One offset per dataset, the same for all of its files and date columns (``DATASETS``):
  - Olist: the latest order-related date is 2018-11-12 (``order_estimated_delivery_date``), so
    2018 -> 2026 gives +8 years. For dates from 2016 to 2019 that is also a constant +2,922 days,
    because leap years line up (2016 <-> 2024), so every gap between two dates is kept exactly.
  - Retail store inventory, a separate dataset sharing no IDs with Olist: its days run from
    2022-01-01 to 2024-01-01, so 2024 -> 2026 gives +2 years. Its source years have no
    29 February, so the shifted daily series has no row for 29 February 2024; none is invented.
- Only the year digits change; month, day, time and format are kept. A 29 February that
  would land in a non-leap year becomes 28 February (cannot happen for these dates; kept as
  the documented rule).
- Empty values stay empty. A non-empty value that is not a date stops the run.
- Only the listed date columns change. Every other byte of every file, including quoting and
  line endings, is kept: fields are rewritten in place, rows are never re-serialised.
- Each dataset is shifted only when its latest year is the source year; one already on 2026
  is left alone, so the command can be run again safely. An optional dataset whose file is
  missing is skipped.

Safety: the source CSVs are copied to a timestamped backup folder with a ``manifest.json``
first. The shifted files are written to temporary files and checked row by row against the
originals before they replace them. A run on files already shifted changes nothing.
"""

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path

from app.core.config import REPO_ROOT, olist_raw_dir

TARGET_LAST_YEAR = 2026


@dataclass(frozen=True)
class Dataset:
    name: str
    source_last_year: int  # the year of the latest date in the Kaggle download
    columns: dict[str, tuple[str, ...]]  # CSV file -> its date columns
    timeline: tuple[str, str]  # (CSV file, column) whose latest year says which timeline it is on
    required: bool = True

    @property
    def offset(self) -> int:
        return TARGET_LAST_YEAR - self.source_last_year


DATASETS: tuple[Dataset, ...] = (
    Dataset(
        name="olist",
        source_last_year=2018,
        columns={  # the other Olist CSVs have no dates
            "olist_orders_dataset.csv": (
                "order_purchase_timestamp",
                "order_approved_at",
                "order_delivered_carrier_date",
                "order_delivered_customer_date",
                "order_estimated_delivery_date",
            ),
            "olist_order_items_dataset.csv": ("shipping_limit_date",),
            "olist_order_reviews_dataset.csv": ("review_creation_date", "review_answer_timestamp"),
        },
        timeline=("olist_orders_dataset.csv", "order_purchase_timestamp"),
    ),
    Dataset(
        name="retail_store_inventory",
        source_last_year=2024,
        columns={"retail_store_inventory.csv": ("Date",)},
        timeline=("retail_store_inventory.csv", "Date"),
        required=False,  # a separate Kaggle download
    ),
)

_DATE = re.compile(r"(\d{4})-(\d{2})-(\d{2})( \d{2}:\d{2}:\d{2})?")
_BARE_FIELD = re.compile(r"[^,\r\n]*")

csv.field_size_limit(10_000_000)


class DateShiftError(Exception):
    """The CSVs are not as expected; nothing was changed."""


@dataclass
class ColumnReport:
    shifted: int = 0
    empty: int = 0
    source_min: str | None = None
    source_max: str | None = None
    target_min: str | None = None
    target_max: str | None = None
    years: dict[str, int] = field(default_factory=dict)  # source year -> values


@dataclass
class ShiftResult:
    status: str  # "shifted" or "already_shifted" (nothing to do)
    backup_dir: Path | None = None
    datasets: dict[str, str] = field(default_factory=dict)  # name -> "shifted", "already_shifted" or "missing"
    rows: dict[str, int] = field(default_factory=dict)
    columns: dict[str, dict[str, ColumnReport]] = field(default_factory=dict)


def shift_value(value: str, offset: int) -> str:
    """With offset 8, '2017-09-19 09:45:35' -> '2025-09-19 09:45:35'. Raises DateShiftError for a non-date."""
    match = _DATE.fullmatch(value)
    if not match:
        raise DateShiftError(f"not a date: {value!r}")
    year, month, day = (int(g) for g in match.groups()[:3])
    try:
        date(year, month, day)
    except ValueError as exc:
        raise DateShiftError(f"not a valid date: {value!r}") from exc
    target_year = year + offset
    try:
        date(target_year, month, day)
    except ValueError:  # 29 February into a non-leap year
        day = 28
    if match.group(4):
        datetime.strptime(match.group(4).strip(), "%H:%M:%S")  # a bad time raises ValueError
    return f"{target_year:04d}-{month:02d}-{day:02d}{match.group(4) or ''}"


def records(text: str) -> Iterator[list[tuple[int, int]]]:
    """Each CSV record as the (start, end) spans of its raw fields, quotes included."""
    i, n, record = 0, len(text), []
    while i < n:
        if text[i] == '"':
            j = i + 1
            while True:
                k = text.find('"', j)
                if k == -1:
                    raise DateShiftError(f"unclosed quote at offset {i}")
                if text.startswith('""', k):
                    j = k + 2
                    continue
                end = k + 1
                break
        else:
            end = _BARE_FIELD.match(text, i).end()
        record.append((i, end))
        if end >= n:
            break
        if text[end] == ",":
            i = end + 1
            if i == n:  # a trailing comma ends the file with one more empty field
                record.append((n, n))
            continue
        if text[end] not in "\r\n":
            raise DateShiftError(f"unexpected character after field at offset {end}")
        i = end + 2 if text.startswith("\r\n", end) else end + 1
        yield record
        record = []
    if record:
        yield record


def _unquote(raw: str) -> tuple[str, bool]:
    if raw.startswith('"'):
        return raw[1:-1].replace('""', '"'), True
    return raw, False


def _read(path: Path) -> str:
    with path.open(encoding="utf-8", newline="") as f:
        return f.read()


def _header(text: str) -> list[str]:
    first = next(records(text), [])
    return [_unquote(text[s:e])[0].lstrip("\ufeff") for s, e in first]


def shift_text(
    text: str, columns: tuple[str, ...], name: str, offset: int
) -> tuple[str, int, dict[str, ColumnReport]]:
    """The CSV text with ``columns`` shifted, its data row count and a report per column."""
    header = _header(text)
    missing = [c for c in columns if c not in header]
    if missing:
        raise DateShiftError(f"{name}: columns {missing} not in header {header}")
    wanted = {header.index(c): c for c in columns}
    report = {c: ColumnReport() for c in columns}
    parts, last, rows = [], 0, -1
    for line_no, record in enumerate(records(text), start=1):
        rows += 1
        if line_no == 1:
            continue
        if len(record) != len(header):
            raise DateShiftError(f"{name}: record {line_no} has {len(record)} fields, expected {len(header)}")
        for index, column in wanted.items():
            start, end = record[index]
            value, quoted = _unquote(text[start:end])
            col = report[column]
            if value == "":
                col.empty += 1
                continue
            try:
                new = shift_value(value, offset)
            except (DateShiftError, ValueError) as exc:
                raise DateShiftError(f"{name}: record {line_no}, {column}: {exc}") from exc
            col.shifted += 1
            col.years[value[:4]] = col.years.get(value[:4], 0) + 1
            col.source_min = min(col.source_min or value, value)
            col.source_max = max(col.source_max or value, value)
            col.target_min = min(col.target_min or new, new)
            col.target_max = max(col.target_max or new, new)
            parts.append(text[last:start])
            parts.append(f'"{new}"' if quoted else new)
            last = end
    parts.append(text[last:])
    return "".join(parts), rows, report


def verify(original: Path, shifted: Path, columns: tuple[str, ...], offset: int) -> int:
    """Check, with the csv module, that only ``columns`` changed and each by the offset. Returns rows."""
    with original.open(encoding="utf-8-sig", newline="") as a, shifted.open(encoding="utf-8-sig", newline="") as b:
        ra, rb = csv.reader(a), csv.reader(b)
        header = next(ra)
        if next(rb) != header:
            raise DateShiftError(f"{shifted.name}: header changed")
        dated = {header.index(c) for c in columns}
        rows = 0
        for rows, (row_a, row_b) in enumerate(zip(ra, rb, strict=True), start=1):
            if len(row_a) != len(row_b):
                raise DateShiftError(f"{shifted.name}: row {rows} changed width")
            for i, (x, y) in enumerate(zip(row_a, row_b)):
                expected = (shift_value(x, offset) if x else x) if i in dated else x
                if y != expected:
                    raise DateShiftError(f"{shifted.name}: row {rows}, {header[i]}: {x!r} became {y!r}")
    return rows


def timeline_year(raw_dir: Path, dataset: Dataset) -> int:
    """The year of the latest value in the dataset's timeline column."""
    file, column = dataset.timeline
    with (raw_dir / file).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        latest = max((row[column] for row in reader if row[column]), default="")
    if not _DATE.fullmatch(latest):
        raise DateShiftError(f"{file}: no {column} dates found")
    return int(latest[:4])


def dataset_status(raw_dir: Path, dataset: Dataset) -> str:
    """'to_shift', 'already_shifted' or 'missing'. Raises DateShiftError for any other timeline."""
    absent = [f for f in dataset.columns if not (raw_dir / f).is_file()]
    if absent:
        if dataset.required:
            raise DateShiftError(f"not found in {raw_dir}: {', '.join(absent)}")
        return "missing"
    year = timeline_year(raw_dir, dataset)
    if year == TARGET_LAST_YEAR:
        return "already_shifted"
    if year != dataset.source_last_year:
        raise DateShiftError(
            f"{dataset.name}: latest {dataset.timeline[1]} is in {year}; expected "
            f"{dataset.source_last_year} (Kaggle download) or {TARGET_LAST_YEAR} (already shifted)"
        )
    return "to_shift"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _backup(raw_dir: Path, backup_dir: Path) -> list[dict]:
    """Copy every CSV under ``raw_dir`` (keeping folders) into ``backup_dir``."""
    files = []
    for path in sorted(raw_dir.rglob("*")):
        if path.is_file() and path.suffix.lower() == ".csv":
            target = backup_dir / path.relative_to(raw_dir)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            digest = _sha256(path)
            if _sha256(target) != digest:
                raise DateShiftError(f"backup of {path.name} does not match the original")
            files.append({"file": path.relative_to(raw_dir).as_posix(), "bytes": path.stat().st_size, "sha256": digest})
    return files


def shift_dates(raw_dir: Path, backup_root: Path, now: datetime | None = None) -> ShiftResult:
    """Back up ``raw_dir``'s CSVs, then shift each dataset not yet on the 2026 timeline, in place."""
    statuses = {d.name: dataset_status(raw_dir, d) for d in DATASETS}  # every check before any change
    todo = [d for d in DATASETS if statuses[d.name] == "to_shift"]
    if not todo:
        return ShiftResult(status="already_shifted", datasets=statuses)

    now = now or datetime.now(timezone.utc)
    backup_dir = backup_root / f"raw-{now.strftime('%Y%m%dT%H%M%SZ')}"
    if backup_dir.exists():
        raise DateShiftError(f"{backup_dir} already exists")
    result = ShiftResult(status="shifted", backup_dir=backup_dir, datasets=dict(statuses))
    temps: dict[str, Path] = {}
    try:
        backed_up = _backup(raw_dir, backup_dir)
        for dataset in todo:
            for name, columns in dataset.columns.items():
                source = raw_dir / name
                text, rows, report = shift_text(_read(source), columns, name, dataset.offset)
                temp = source.with_name(source.name + ".tmp")
                with temp.open("w", encoding="utf-8", newline="") as f:
                    f.write(text)
                temps[name] = temp
                if verify(source, temp, columns, dataset.offset) != rows:
                    raise DateShiftError(f"{name}: row count changed")
                result.rows[name] = rows
                result.columns[name] = report
            result.datasets[dataset.name] = "shifted"
    except BaseException:
        for temp in temps.values():
            temp.unlink(missing_ok=True)
        raise

    def latest(dataset: Dataset) -> str:
        """Latest date in the timeline file (for Olist, the orders; not the 2020 shipping-limit outliers)."""
        return max(r.source_max for r in result.columns[dataset.timeline[0]].values() if r.source_max)

    manifest = {
        "created_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_folder": str(raw_dir),
        "rule": "every date + the dataset's year offset; only the year digits change",
        "leap_day_rule": "29 February into a non-leap year becomes 28 February",
        "datasets": {
            d.name: {"status": result.datasets[d.name], "year_offset": d.offset, "files": list(d.columns)}
            | ({"source_max_date": latest(d),
                "year_mapping": {str(y): y + d.offset for y in range(d.source_last_year - 2, d.source_last_year + 3)}}
               if d in todo else {})
            for d in DATASETS
        },
        "untouched": "every other column and file",
        "files_backed_up": backed_up,
        "rows": result.rows,
        "columns": {f: {c: vars(r) for c, r in cols.items()} for f, cols in result.columns.items()},
    }
    (backup_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    for name, temp in temps.items():
        os.replace(temp, raw_dir / name)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--raw-dir", type=Path, default=olist_raw_dir())
    parser.add_argument("--backup-dir", type=Path, default=REPO_ROOT / "data" / "backups")
    args = parser.parse_args(argv)
    try:
        result = shift_dates(args.raw_dir, args.backup_dir)
    except DateShiftError as exc:
        print(f"error: {exc}; nothing was changed", file=sys.stderr)
        return 1
    for name, status in result.datasets.items():
        if status == "already_shifted":
            print(f"{name}: already ends in {TARGET_LAST_YEAR}; not changed")
        elif status == "missing":
            print(f"{name}: CSV not found in {args.raw_dir}; skipped")
    if result.status == "already_shifted":
        print("nothing was changed")
        return 0
    print(f"backup and manifest written to {result.backup_dir}")
    for name, cols in result.columns.items():
        for column, r in cols.items():
            print(f"{name} {column}: {r.shifted:,} shifted, {r.empty:,} empty, {r.source_min} .. {r.source_max}"
                  f" -> {r.target_min} .. {r.target_max}")
    print("now run: python -m app.db.importer")
    return 0


if __name__ == "__main__":
    sys.exit(main())
