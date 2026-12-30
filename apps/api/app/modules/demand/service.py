"""Demand trends (spec OV-07 §7).

Demand is units ordered: each order-item row is one unit, counted on the day its
order was placed, whatever the order's status (intent BR97). Everything is judged
as of OV-04's fixed data date D (intent BR98); nothing placed after D counts. The
two 28-day periods never move (BR99); the overview's date range only moves the
chart's start, and never before the first recorded order day (BR104). Read-only: nothing here writes to the database.
"""

import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta
from math import comb

from app.modules.demand.schemas import (
    CategoryDemand,
    CategoryRef,
    CategoryTrend,
    ChartRange,
    DailyUnits,
    DateRange,
    DemandTrend,
    LabelRule,
)
from app.modules.risks.service import DATA_DATE  # one data date for OV-04 and OV-07 (spec §13 OQ-08)

PERIOD_DAYS = 28
CHART_DAYS = 2 * PERIOD_DAYS  # at least 8 weeks (intent AC-104)

# Intent BR101 (D13, D14).
MIN_UNITS = 20
MIN_CHANGE_PERCENT = 15
CHANCE_DENOMINATOR = 20  # "less than 1 time in 20"
LIST_SIZE = 5  # intent BR103

UNCATEGORISED_KEY = "uncategorised"  # spec §13 OQ-04
UNCATEGORISED_NAME = "Uncategorised"


class DemandError(Exception):
    """A request the service cannot answer. ``code`` and ``message`` follow spec §8."""

    code = "DEMAND_ERROR"
    message = ""

    def __init__(self) -> None:
        super().__init__(self.message)


class DemandDataUnavailable(DemandError):
    code = "DEMAND_DATA_UNAVAILABLE"
    message = "Demand trends are not available right now."  # intent §11


class CategoryDemandUnavailable(DemandError):
    code = "DEMAND_DATA_UNAVAILABLE"
    message = "Demand for this category is not available right now."  # intent §11


class CategoryNotFound(DemandError):
    code = "CATEGORY_NOT_FOUND"
    message = "This category was not found."  # intent §11


@dataclass(frozen=True)
class Periods:
    """Spec §7.1 step 1: the two fixed periods, from D alone."""

    data_date: date
    start: date
    previous_start: date
    previous_end: date

    @classmethod
    def ending_on(cls, data_date: date) -> "Periods":
        start = data_date - timedelta(days=PERIOD_DAYS - 1)
        previous_end = start - timedelta(days=1)
        previous_start = previous_end - timedelta(days=PERIOD_DAYS - 1)
        return cls(data_date, start, previous_start, previous_end)

    @property
    def period(self) -> DateRange:
        return DateRange(start=self.start, end=self.data_date)

    @property
    def previous_period(self) -> DateRange:
        return DateRange(start=self.previous_start, end=self.previous_end)


@dataclass(frozen=True)
class ChartStart:
    start: date
    limited: bool  # from was before the first recorded order day, so the chart starts there


def first_order_day(db: sqlite3.Connection) -> date | None:
    """The first day with a recorded order, of any status (spec §7.1 step 2, §13 OQ-11)."""
    row = db.execute("SELECT MIN(order_purchase_timestamp) FROM olist_orders").fetchone()
    if row is None or row[0] is None:
        return None
    return date.fromisoformat(row[0][:10])


def chart_start(periods: Periods, start_from: date | None, first_day: date | None) -> ChartStart:
    """Spec §7.1 step 2: the earlier of the range's start and the 56 days ending on D,
    but never before the first recorded order day ``first_day``.

    The limit only applies to ``start_from``: the chart always keeps the 56 days ending
    on D. ``limited`` is true only when the chart then starts on ``first_day`` itself
    (spec §6.1, §13 OQ-12).
    """
    base = periods.previous_start
    requested = base if start_from is None else min(start_from, base)
    floor = base if first_day is None else min(first_day, base)
    start = max(requested, floor)
    return ChartStart(start=start, limited=requested < floor and floor == first_day)


def _day_after(day: date) -> str:
    """The exclusive upper bound for a purchase timestamp on ``day``, as text."""
    return (day + timedelta(days=1)).isoformat()


# Spec §7.1 step 3. Every value is bound with ?; the category condition is one of two
# fixed fragments, never built from input.
_DAILY_SQL = (
    "SELECT substr(o.order_purchase_timestamp, 1, 10) AS day, COUNT(*) AS units"
    " FROM olist_order_items i"
    " JOIN olist_orders o ON o.order_id = i.order_id"
    "{join}"
    " WHERE o.order_purchase_timestamp >= ? AND o.order_purchase_timestamp < ?"
    "{where}"
    " GROUP BY day"
)
_CATEGORY_JOIN = " JOIN olist_products p ON p.product_id = i.product_id"
_CATEGORY_IS = " AND p.product_category_name = ?"
_CATEGORY_IS_NULL = " AND p.product_category_name IS NULL"


def units_by_day(
    db: sqlite3.Connection, start: date, end: date, category_key: str | None = None
) -> dict[date, int]:
    """Units per purchase day in [start, end], every status counted (BR97)."""
    params: list[str] = [start.isoformat(), _day_after(end)]
    if category_key is None:
        sql = _DAILY_SQL.format(join="", where="")
    elif category_key == UNCATEGORISED_KEY:
        sql = _DAILY_SQL.format(join=_CATEGORY_JOIN, where=_CATEGORY_IS_NULL)
    else:
        sql = _DAILY_SQL.format(join=_CATEGORY_JOIN, where=_CATEGORY_IS)
        params.append(category_key)
    rows = db.execute(sql, params).fetchall()
    return {date.fromisoformat(row[0]): row[1] for row in rows}


def daily_series(counts: dict[date, int], start: date, end: date) -> list[DailyUnits]:
    """One entry per day from start to end, 0 where nothing was ordered (BR107)."""
    days = (end - start).days + 1
    return [
        DailyUnits(date=day, units=counts.get(day, 0))
        for day in (start + timedelta(days=offset) for offset in range(days))
    ]


def change_percent(current: int, previous: int) -> float | None:
    """Spec §7.1 step 5: unrounded, None when there is nothing earlier (BR100)."""
    if previous == 0:
        return None
    return (current - previous) / previous * 100


def _sum(counts: dict[date, int], start: date, end: date) -> int:
    return sum(units for day, units in counts.items() if start <= day <= end)


# --- Category labels (spec §7.2) ---------------------------------------------------------

_CATEGORY_SQL = (
    "SELECT p.product_category_name AS category,"
    " t.product_category_name_english AS english,"
    " SUM(o.order_purchase_timestamp >= ?) AS units,"
    " SUM(o.order_purchase_timestamp < ?) AS previous_units"
    " FROM olist_order_items i"
    " JOIN olist_orders o ON o.order_id = i.order_id"
    " JOIN olist_products p ON p.product_id = i.product_id"
    " LEFT JOIN olist_product_category_name_translation t"
    "   ON t.product_category_name = p.product_category_name"
    " WHERE o.order_purchase_timestamp >= ? AND o.order_purchase_timestamp < ?"
    " GROUP BY p.product_category_name, t.product_category_name_english"
)


def category_ref(stored: str | None, english: str | None) -> CategoryRef:
    """Spec §13 OQ-04: key and shown name for a stored category (or none)."""
    if stored is None:
        return CategoryRef(key=UNCATEGORISED_KEY, name=UNCATEGORISED_NAME)
    return CategoryRef(key=stored, name=english or stored)


def is_unlikely_chance(a: int, b: int) -> bool:
    """Exact two-sided binomial test, p = 1/2, n = a + b: True when p < 1/20.

    If demand had not changed, each unit would be equally likely to fall in either of
    the two equal periods. p = min(1, 2 * sum(C(n, i), i = 0..min(a, b)) / 2**n), and
    p < 1/20 is tested in integers so no rounding can move a category across the line
    (spec §7.2 step 2, §13 OQ-02).
    """
    n = a + b
    if a == b:
        return False
    tail = sum(comb(n, i) for i in range(min(a, b) + 1))
    return 2 * tail * CHANCE_DENOMINATOR < 2**n


def label_for(a: int, b: int) -> str | None:
    """Spec §7.2 step 2: "increasing", "decreasing" or None (BR101, BR102)."""
    if a + b < MIN_UNITS or a == b:
        return None
    if b > 0 and abs(a - b) * 100 < MIN_CHANGE_PERCENT * b:
        return None
    if not is_unlikely_chance(a, b):
        return None
    return "increasing" if a > b else "decreasing"


def _ordered(trends: list[CategoryTrend]) -> list[CategoryTrend]:
    """Spec §7.2 step 3: largest change in units first, then name, then key; at most five."""
    trends.sort(key=lambda t: (-abs(t.change_units), t.category.name.casefold(), t.category.key))
    return trends[:LIST_SIZE]


def category_trends(db: sqlite3.Connection, periods: Periods) -> tuple[list[CategoryTrend], list[CategoryTrend]]:
    """The increasing and decreasing lists for the overview (BR101–BR103)."""
    rows = db.execute(
        _CATEGORY_SQL,
        (
            periods.start.isoformat(),
            periods.start.isoformat(),
            periods.previous_start.isoformat(),
            _day_after(periods.data_date),
        ),
    ).fetchall()
    increasing: list[CategoryTrend] = []
    decreasing: list[CategoryTrend] = []
    for stored, english, units, previous_units in rows:
        label = label_for(units, previous_units)
        if label is None:
            continue
        trend = CategoryTrend(
            category=category_ref(stored, english),
            units=units,
            previous_units=previous_units,
            change_units=units - previous_units,
            change_percent=change_percent(units, previous_units),
            label=label,
        )
        (increasing if label == "increasing" else decreasing).append(trend)
    return _ordered(increasing), _ordered(decreasing)


# --- Endpoints ---------------------------------------------------------------------------


def demand_trend(
    db: sqlite3.Connection, start_from: date | None = None, data_date: date = DATA_DATE
) -> DemandTrend:
    """The overview's demand section (spec §6.1, §7.1, §7.2)."""
    periods = Periods.ending_on(data_date)
    try:
        chart = chart_start(periods, start_from, first_order_day(db))
        start = chart.start
        counts = units_by_day(db, start, data_date)
        increasing, decreasing = category_trends(db, periods)
    # A table is missing or unreadable, or a purchase timestamp is not an ISO date
    # (spec §7.1 step 6; code review, plan T18).
    except (sqlite3.Error, ValueError) as exc:
        raise DemandDataUnavailable() from exc
    total = _sum(counts, periods.start, data_date)
    previous_total = _sum(counts, periods.previous_start, periods.previous_end)
    daily = daily_series(counts, start, data_date)
    return DemandTrend(
        data_date=data_date,
        period=periods.period,
        previous_period=periods.previous_period,
        chart=ChartRange(start=start, end=data_date, days=len(daily)),
        chart_follows_range=start < periods.previous_start,
        chart_start_limited=chart.limited,
        total=total,
        previous_total=previous_total,
        change_percent=change_percent(total, previous_total),
        daily=daily,
        increasing=increasing,
        decreasing=decreasing,
        label_rule=LabelRule(
            min_units=MIN_UNITS,
            min_change_percent=MIN_CHANGE_PERCENT,
            max_chance=1 / CHANCE_DENOMINATOR,
        ),
    )


def find_category(db: sqlite3.Connection, key: str) -> CategoryRef:
    """Spec §7.3 step 1: a stored category of any product, or "uncategorised" (§13 OQ-09)."""
    if key == UNCATEGORISED_KEY:
        row = db.execute(
            "SELECT 1 FROM olist_products WHERE product_category_name IS NULL LIMIT 1"
        ).fetchone()
        if row is None:
            raise CategoryNotFound()
        return category_ref(None, None)
    row = db.execute(
        "SELECT p.product_category_name, t.product_category_name_english"
        " FROM olist_products p"
        " LEFT JOIN olist_product_category_name_translation t"
        "   ON t.product_category_name = p.product_category_name"
        " WHERE p.product_category_name = ? LIMIT 1",
        (key,),
    ).fetchone()
    if row is None:
        raise CategoryNotFound()
    return category_ref(row[0], row[1])


def resolve_category_key(db: sqlite3.Connection, name: str) -> str:
    """The key of the category a person names: its stored name, its English name (spaces or
    underscores, any case) or "uncategorised". Raises CategoryNotFound; added for the chatbot,
    whose users name categories in English."""
    wanted = name.strip()
    if wanted.lower() in (UNCATEGORISED_KEY, UNCATEGORISED_NAME.lower()):
        return UNCATEGORISED_KEY
    row = db.execute(
        "SELECT p.product_category_name FROM olist_products p"
        " LEFT JOIN olist_product_category_name_translation t"
        "   ON t.product_category_name = p.product_category_name"
        " WHERE p.product_category_name = ?"
        "    OR LOWER(REPLACE(t.product_category_name_english, ' ', '_')) = ?"
        " LIMIT 1",
        (wanted, wanted.lower().replace(" ", "_")),
    ).fetchone()
    if row is None or row[0] is None:
        raise CategoryNotFound()
    return row[0]


def category_demand(db: sqlite3.Connection, key: str, data_date: date = DATA_DATE) -> CategoryDemand:
    """One category's demand page: always the 56 days ending on D (spec §7.3, §13 OQ-06)."""
    periods = Periods.ending_on(data_date)
    try:
        category = find_category(db, key)
        counts = units_by_day(db, periods.previous_start, data_date, category.key)
    except (sqlite3.Error, ValueError) as exc:  # as in demand_trend
        raise CategoryDemandUnavailable() from exc
    total = _sum(counts, periods.start, data_date)
    previous_total = _sum(counts, periods.previous_start, periods.previous_end)
    daily = daily_series(counts, periods.previous_start, data_date)
    return CategoryDemand(
        data_date=data_date,
        period=periods.period,
        previous_period=periods.previous_period,
        chart=ChartRange(start=periods.previous_start, end=data_date, days=len(daily)),
        category=category,
        total=total,
        previous_total=previous_total,
        change_percent=change_percent(total, previous_total),
        daily=daily,
    )
