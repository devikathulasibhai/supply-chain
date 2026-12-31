"""Expected demand: the series to the data date and the standard estimate (spec OV-08 §7.1).

Demand is OV-07's measure (OV-07 intent BR97): one unit per order-item line, on its
order's purchase day, cancelled orders included, read through OV-07's ``units_by_day``.
Only sales on or before the data date ``D`` count (BR111). Nothing here calls the AI or
writes anything: the AI lives in ``agent.py``, which this module never imports.
"""

import os
import sqlite3
import threading
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

from app.modules.demand.schemas import DailyUnits, DateRange
from app.modules.demand.service import UNCATEGORISED_KEY, category_ref, first_order_day, units_by_day
from app.modules.outlook import forecast as fc
from app.modules.outlook.schemas import (
    Accuracy,
    CategoryExpected,
    CategoryForecast,
    CategoryOption,
    Estimate,
    Outlook,
)
from app.modules.risks.service import DATA_DATE  # one data date for OV-04, OV-07 and OV-08

MIN_UNITS = 20  # fewer units in the 56 days ending on D are too few sales (intent BR113)
BREAKDOWN_SIZE = 5  # the largest rises and the largest falls (spec §6.5)

BreakdownBy = Literal["category", "customer_state"]


class OutlookError(Exception):
    """A request the service cannot answer. ``code`` and ``message`` follow spec §8."""

    code = "OUTLOOK_ERROR"
    message = ""

    def __init__(self) -> None:
        super().__init__(self.message)


class ExpectedDemandUnavailable(OutlookError):
    code = "EXPECTED_DEMAND_UNAVAILABLE"
    message = "Expected demand is not available right now"  # intent §11


class TooFewSales(OutlookError):
    code = "TOO_FEW_SALES"
    message = "There are too few sales to estimate demand."  # intent §11


def daily_units_to(db: sqlite3.Connection, as_of: date = DATA_DATE) -> dict[date, int]:
    """Units per purchase day from the first recorded order day to ``as_of`` (spec §7.1 step 2).

    A missing or unreadable table, or a stored date that is not ISO, raises
    ``ExpectedDemandUnavailable``, never a series of zeros (BR128).
    """
    try:
        first = first_order_day(db)
        if first is None or first > as_of:
            return {}
        return units_by_day(db, first, as_of)
    except (sqlite3.Error, ValueError) as exc:
        raise ExpectedDemandUnavailable() from exc


def has_enough_sales(series: fc.Series, as_of: date = DATA_DATE) -> bool:
    """Intent BR113: at least 20 units in the 56 days ending on ``as_of``."""
    return fc.units_in(series, fc.history(as_of)) >= MIN_UNITS


def last_28_total(series: fc.Series, as_of: date = DATA_DATE) -> int:
    """Intent BR118: the units in the 28 days ending on ``as_of``."""
    return fc.units_in(series, fc.history(as_of)[-fc.HORIZON_DAYS :])


def to_estimate(result: fc.Forecast) -> Estimate:
    accuracy = None
    if result.accuracy is not None:
        accuracy = Accuracy(
            average_error_percent=result.accuracy.average_error_percent,
            ranges_held=result.accuracy.ranges_held,
            tests=result.accuracy.tests,
        )
    return Estimate(
        method=result.method,
        method_label=fc.METHOD_LABELS[result.method],
        total=result.total,
        low=result.low,
        high=result.high,
        accuracy=accuracy,
        uncertain=result.uncertain,
    )


def outlook(db: sqlite3.Connection, as_of: date = DATA_DATE) -> Outlook:
    """``GET /api/demand/outlook``: the standard estimate, worked out with no AI (spec §6.1)."""
    series = daily_units_to(db, as_of)
    recorded = [DailyUnits(date=day, units=series.get(day, 0)) for day in fc.history(as_of)]
    period = DateRange(start=as_of + timedelta(days=1), end=as_of + timedelta(days=fc.HORIZON_DAYS))
    enough = has_enough_sales(series, as_of)
    estimate = None
    expected: list[DailyUnits] = []
    if enough:
        result = fc.forecast(fc.STANDARD_METHOD, series, as_of)
        estimate = to_estimate(result)
        expected = [
            DailyUnits(date=day, units=units) for day, units in zip(fc.horizon(as_of), result.daily)
        ]
    return Outlook(
        data_date=as_of,
        period=period,
        enough_sales=enough,
        last_28_total=last_28_total(series, as_of),
        recorded=recorded,
        expected=expected,
        estimate=estimate,
    )


# --- Change breakdown (agent lookups only; spec §7.1 step 5) -----------------------------


@dataclass(frozen=True)
class BreakdownRow:
    name: str  # OV-07's display category name, or a two-letter customer state
    units: int  # the 28 days ending on D
    previous_units: int  # the 28 days before

    @property
    def change_units(self) -> int:
        return self.units - self.previous_units


@dataclass(frozen=True)
class Breakdown:
    rises: list[BreakdownRow]  # largest rise first
    falls: list[BreakdownRow]  # largest fall first


@dataclass(frozen=True)
class Scope:
    """The section's filters: one customer state and one category key; None is all."""

    customer_state: str | None = None
    category: str | None = None  # a stored category name, or "uncategorised"


ALL = Scope()

# The joins every scoped query uses. Left joins, so an item whose product or customer is not
# on file still counts: under "Uncategorised", and in every state total but no state's own.
_SCOPED_FROM = (
    " FROM olist_order_items i"
    " JOIN olist_orders o ON o.order_id = i.order_id"
    " LEFT JOIN olist_products p ON p.product_id = i.product_id"
    " LEFT JOIN olist_product_category_name_translation t"
    "   ON t.product_category_name = p.product_category_name"
    " LEFT JOIN olist_customers c ON c.customer_id = o.customer_id"
    " WHERE o.order_purchase_timestamp >= ? AND o.order_purchase_timestamp < ?"
)


def _scope_conditions(scope: Scope) -> tuple[str, list[str]]:
    """Fixed SQL fragments for the filters; every value is bound with ?."""
    sql, params = "", []
    if scope.customer_state is not None:
        sql += " AND c.customer_state = ?"
        params.append(scope.customer_state)
    if scope.category == UNCATEGORISED_KEY:
        sql += " AND p.product_category_name IS NULL"
    elif scope.category is not None:
        sql += " AND p.product_category_name = ?"
        params.append(scope.category)
    return sql, params


# Two fixed key columns, chosen by the enum-checked ``by``.
_BREAKDOWN_KEYS: dict[str, str] = {
    "category": "p.product_category_name, t.product_category_name_english",
    "customer_state": "c.customer_state, NULL",
}


def change_breakdown(
    db: sqlite3.Connection, by: BreakdownBy, as_of: date = DATA_DATE, scope: Scope = ALL
) -> Breakdown:
    """The 5 largest rises and falls between the last 28 days and the 28 before (spec §6.5)."""
    keys = _BREAKDOWN_KEYS[by]  # KeyError for anything else: the agent checks ``by`` first
    days = fc.history(as_of)
    start = days[-fc.HORIZON_DAYS].isoformat()
    where, params = _scope_conditions(scope)
    if by == "customer_state":
        where += " AND c.customer_state IS NOT NULL"
    sql = (
        f"SELECT {keys}, SUM(o.order_purchase_timestamp >= ?) AS units,"
        f" SUM(o.order_purchase_timestamp < ?) AS previous_units{_SCOPED_FROM}{where}"
        f" GROUP BY 1, 2"
    )
    try:
        rows = db.execute(
            sql, (start, start, days[0].isoformat(), (as_of + timedelta(days=1)).isoformat(), *params)
        ).fetchall()
    except sqlite3.Error as exc:
        raise ExpectedDemandUnavailable() from exc
    entries = []
    for key, english, units, previous_units in rows:
        name = category_ref(key, english).name if by == "category" else key
        entries.append(BreakdownRow(name=name, units=units, previous_units=previous_units))
    rises = sorted((e for e in entries if e.change_units > 0), key=lambda e: (-e.change_units, e.name))
    falls = sorted((e for e in entries if e.change_units < 0), key=lambda e: (e.change_units, e.name))
    return Breakdown(rises=rises[:BREAKDOWN_SIZE], falls=falls[:BREAKDOWN_SIZE])


# --- Expected demand by category (the overview's section, the agent and the chatbot) ------

LOW_CONFIDENCE_UNITS = MIN_UNITS  # BR113's rule, applied to each category's own 56 days

_CATEGORY_DAYS_SQL = (
    "SELECT p.product_category_name, t.product_category_name_english,"
    " substr(o.order_purchase_timestamp, 1, 10) AS day, COUNT(*) AS units"
    f"{_SCOPED_FROM}{{where}}"
    " GROUP BY 1, 2, 3"
)
_STATES_SQL = f"SELECT DISTINCT c.customer_state{_SCOPED_FROM} AND c.customer_state IS NOT NULL"


def _category_days(
    db: sqlite3.Connection, scope: Scope, as_of: date
) -> dict[str, tuple[str, dict[date, int]]]:
    """Each category's units per day in the 56 days ending on ``as_of``: key → (name, series)."""
    days = fc.history(as_of)
    where, params = _scope_conditions(scope)
    rows = db.execute(
        _CATEGORY_DAYS_SQL.format(where=where),
        (days[0].isoformat(), (as_of + timedelta(days=1)).isoformat(), *params),
    ).fetchall()
    found: dict[str, tuple[str, dict[date, int]]] = {}
    for stored, english, day, units in rows:
        ref = category_ref(stored, english)
        name, series = found.setdefault(ref.key, (ref.name, {}))
        series[date.fromisoformat(day)] = series.get(date.fromisoformat(day), 0) + units
    return found


def scoped_daily_units(db: sqlite3.Connection, scope: Scope, as_of: date = DATA_DATE) -> dict[date, int]:
    """Units per day in the 56 days ending on ``as_of`` for the filters; the agent's series."""
    try:
        found = _category_days(db, scope, as_of)
    except (sqlite3.Error, ValueError) as exc:
        raise ExpectedDemandUnavailable() from exc
    total: dict[date, int] = {}
    for _, series in found.values():
        for day, units in series.items():
            total[day] = total.get(day, 0) + units
    return total


def _percent(part: int, total: int) -> float:
    return fc.round_half_up(part / total * 100, 1) if total > 0 else 0.0


def _file_key(db: sqlite3.Connection) -> tuple | None:
    """The database file and its size and change time, or None for an in-memory database."""
    rows = db.execute("PRAGMA database_list").fetchall()
    path = next((row[2] for row in rows if row[1] == "main"), "")
    if not path:
        return None
    stat = os.stat(path)
    return (os.path.abspath(path), stat.st_size, stat.st_mtime_ns)


_forecasts: dict[tuple, CategoryForecast] = {}
_forecasts_lock = threading.Lock()
MAX_CACHED = 64


def clear_cache() -> None:
    with _forecasts_lock:
        _forecasts.clear()


def category_forecast(db: sqlite3.Connection, scope: Scope = ALL, as_of: date = DATA_DATE) -> CategoryForecast:
    """``_category_forecast``, worked out once per database file state, filters and day."""
    try:
        file_key = _file_key(db)
    except (sqlite3.Error, OSError) as exc:
        raise ExpectedDemandUnavailable() from exc
    if file_key is None:  # an in-memory database: never cached
        return _category_forecast(db, scope, as_of)
    key = (*file_key, scope, as_of)
    with _forecasts_lock:
        cached = _forecasts.get(key)
    if cached is None:
        cached = _category_forecast(db, scope, as_of)  # failures raise and cache nothing
        with _forecasts_lock:
            if len(_forecasts) >= MAX_CACHED or any(k[:3] != file_key for k in _forecasts):
                _forecasts.clear()  # keep only the current database state
            _forecasts[key] = cached
    return cached


def _category_forecast(db: sqlite3.Connection, scope: Scope, as_of: date) -> CategoryForecast:
    """Units ordered and expected demand for each category, and their totals (no AI).

    Each category's expected demand is the standard method (fc.STANDARD_METHOD) on that
    category's own 56 days ending on ``as_of``; the total is the sum of the categories, so the
    table always adds up. A category with fewer than 20 units in those 56 days is "low"
    confidence. Raises ExpectedDemandUnavailable when the data cannot be read.
    """
    days = fc.history(as_of)
    last_28 = days[-fc.HORIZON_DAYS :]
    try:
        found = _category_days(db, scope, as_of)
        everything = found if scope == ALL else _category_days(db, ALL, as_of)
        states = sorted(
            row[0]
            for row in db.execute(_STATES_SQL, (days[0].isoformat(), (as_of + timedelta(days=1)).isoformat()))
        )
    except (sqlite3.Error, ValueError) as exc:
        raise ExpectedDemandUnavailable() from exc

    rows = []
    for key, (name, series) in found.items():
        history_units = fc.units_in(series, days)
        rows.append(
            dict(
                key=key,
                name=name,
                units_ordered=fc.units_in(series, last_28),
                expected=fc.total_of(fc.daily_estimate(fc.STANDARD_METHOD, series, as_of)),
                confidence="low" if history_units < LOW_CONFIDENCE_UNITS else "normal",
                history_units=history_units,
            )
        )
    total = sum(row["expected"] for row in rows)
    rows.sort(key=lambda row: (-row["expected"], -row["units_ordered"], row["name"]))
    categories = [CategoryExpected(**row, percent=_percent(row["expected"], total)) for row in rows]
    options = sorted(
        (CategoryOption(key=key, name=name) for key, (name, _) in everything.items()),
        key=lambda option: (option.key == UNCATEGORISED_KEY, option.name.lower()),
    )
    return CategoryForecast(
        data_date=as_of,
        ordered_period=DateRange(start=last_28[0], end=as_of),
        period=DateRange(start=as_of + timedelta(days=1), end=as_of + timedelta(days=fc.HORIZON_DAYS)),
        method=fc.STANDARD_METHOD,
        method_label=fc.METHOD_LABELS[fc.STANDARD_METHOD],
        customer_state=scope.customer_state,
        category=scope.category,
        units_ordered=sum(row.units_ordered for row in categories),
        expected=total,
        low_confidence_units=LOW_CONFIDENCE_UNITS,
        categories=categories,
        customer_states=states,
        category_options=options,
    )
