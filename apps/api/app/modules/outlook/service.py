"""Expected demand: the series to the data date and the standard estimate (spec OV-08 §7.1).

Demand is OV-07's measure (OV-07 intent BR97): one unit per order-item line, on its
order's purchase day, cancelled orders included, read through OV-07's ``units_by_day``.
Only sales on or before the data date ``D`` count (BR111). Nothing here calls the AI or
writes anything: the AI lives in ``agent.py``, which this module never imports.
"""

import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

from app.modules.demand.schemas import DailyUnits, DateRange
from app.modules.demand.service import category_ref, first_order_day, units_by_day
from app.modules.outlook import forecast as fc
from app.modules.outlook.schemas import Accuracy, Estimate, Outlook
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


# Two fixed texts, chosen by the enum-checked ``by``; every value is bound with ?.
_BREAKDOWN_SQL: dict[str, str] = {
    "category": (
        "SELECT p.product_category_name, t.product_category_name_english,"
        " SUM(o.order_purchase_timestamp >= ?) AS units,"
        " SUM(o.order_purchase_timestamp < ?) AS previous_units"
        " FROM olist_order_items i"
        " JOIN olist_orders o ON o.order_id = i.order_id"
        " JOIN olist_products p ON p.product_id = i.product_id"
        " LEFT JOIN olist_product_category_name_translation t"
        "   ON t.product_category_name = p.product_category_name"
        " WHERE o.order_purchase_timestamp >= ? AND o.order_purchase_timestamp < ?"
        " GROUP BY p.product_category_name, t.product_category_name_english"
    ),
    "customer_state": (
        "SELECT c.customer_state, NULL,"
        " SUM(o.order_purchase_timestamp >= ?) AS units,"
        " SUM(o.order_purchase_timestamp < ?) AS previous_units"
        " FROM olist_order_items i"
        " JOIN olist_orders o ON o.order_id = i.order_id"
        " JOIN olist_customers c ON c.customer_id = o.customer_id"
        " WHERE o.order_purchase_timestamp >= ? AND o.order_purchase_timestamp < ?"
        "   AND c.customer_state IS NOT NULL"
        " GROUP BY c.customer_state"
    ),
}


def change_breakdown(db: sqlite3.Connection, by: BreakdownBy, as_of: date = DATA_DATE) -> Breakdown:
    """The 5 largest rises and falls between the last 28 days and the 28 before (spec §6.5)."""
    sql = _BREAKDOWN_SQL[by]  # KeyError for anything else: the agent checks ``by`` first
    days = fc.history(as_of)
    start = days[-fc.HORIZON_DAYS].isoformat()
    try:
        rows = db.execute(
            sql, (start, start, days[0].isoformat(), (as_of + timedelta(days=1)).isoformat())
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
