"""Order volumes (spec OV-01 §7), fulfilment stages (spec OV-02 §7) and delivery performance
(spec OV-03 §7).

Every order counts once, on the date its purchase was recorded, whatever its
status or number of items (OV-01 intent §14 Q2, Q3, Q17). The fulfilment stages
count the same orders, so they add up to the order-volume total. Delivery performance
compares delivered and open orders with their promised day. Read-only: nothing here
writes to the database.
"""

import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta

from app.modules.orders.schemas import (
    DailyCount,
    DeliveredFigures,
    DeliveryPerformance,
    FulfilmentStages,
    OpenFigures,
    OrderVolume,
    Period,
    PreviousPeriod,
    StageCount,
)

DEFAULT_PERIOD_DAYS = 28


class OrderVolumeError(Exception):
    """A request the service cannot answer. ``code`` and ``message`` follow spec §8."""

    code = "ORDER_VOLUME_ERROR"
    message = ""

    def __init__(self) -> None:
        super().__init__(self.message)


class PeriodIncomplete(OrderVolumeError):
    code = "PERIOD_INCOMPLETE"
    # Not shown to users: the UI always sends both dates or neither (spec §8).
    message = "start and end must be given together."


class PeriodStartAfterEnd(OrderVolumeError):
    code = "PERIOD_START_AFTER_END"
    message = "The start date must be on or before the end date."  # intent §11


class OrderDataUnavailable(OrderVolumeError):
    code = "ORDER_DATA_UNAVAILABLE"
    message = "Order volumes are not available right now."  # intent §11


@dataclass(frozen=True)
class Periods:
    start: date
    end: date
    previous_start: date
    previous_end: date
    is_default: bool

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1


def validate_period(start: date | None, end: date | None) -> None:
    """Spec §7 step 1: both dates or neither, and the start on or before the end."""
    if (start is None) != (end is None):
        raise PeriodIncomplete()
    if start is not None and end is not None and start > end:
        raise PeriodStartAfterEnd()


def latest_order_date(db: sqlite3.Connection) -> date:
    """The purchase date of the latest order; the end of the default period (intent Q4)."""
    try:
        latest = db.execute("SELECT MAX(order_purchase_timestamp) FROM olist_orders").fetchone()[0]
    except sqlite3.OperationalError as exc:  # the table is not loaded
        raise OrderDataUnavailable() from exc
    if latest is None:
        raise OrderDataUnavailable()
    return date.fromisoformat(latest[:10])


def resolve_periods(start: date | None, end: date | None, latest: date) -> Periods:
    """Spec §7 steps 2–3: the default period when none is given, and the previous period."""
    is_default = start is None and end is None
    if is_default:
        end = latest
        start = latest - timedelta(days=DEFAULT_PERIOD_DAYS - 1)
    assert start is not None and end is not None  # validate_period ran first
    days = (end - start).days + 1
    # A period starting near 0001-01-01 has no full previous period; there can be no
    # orders before year 1, so clamping it changes no count (plan §18 row 1).
    previous_end = start - timedelta(days=1) if start > date.min else date.min
    previous_start = max(date.min, _minus_days(previous_end, days - 1))
    return Periods(start, end, previous_start, previous_end, is_default)


def _minus_days(day: date, days: int) -> date:
    gap = (day - date.min).days
    return day - timedelta(days=min(days, gap))


def _day_after(day: date) -> str:
    """The exclusive upper bound for a purchase timestamp on ``day``, as text."""
    if day == date.max:
        return "9999-12-31~"  # sorts after any '9999-12-31 HH:MM:SS' (plan §18 row 1)
    return (day + timedelta(days=1)).isoformat()


def count_by_day(db: sqlite3.Connection, start: date, end: date) -> dict[date, int]:
    """Spec §7 step 4: orders per purchase date in [start, end], every status counted.

    Counts rows of olist_orders, which holds one row per order, so an order with
    several items counts once (AC-5). The range is compared as text, which matches
    the stored 'YYYY-MM-DD HH:MM:SS' form and uses the purchase-time index.
    """
    try:
        rows = db.execute(
            "SELECT substr(order_purchase_timestamp, 1, 10) AS day, COUNT(*) AS orders"
            " FROM olist_orders"
            " WHERE order_purchase_timestamp >= ? AND order_purchase_timestamp < ?"
            " GROUP BY day",
            (start.isoformat(), _day_after(end)),
        ).fetchall()
    except sqlite3.OperationalError as exc:
        raise OrderDataUnavailable() from exc
    return {date.fromisoformat(row["day"]): row["orders"] for row in rows}


def daily_series(counts: dict[date, int], start: date, end: date) -> list[DailyCount]:
    """One entry per day from start to end, 0 where there are no orders (AC-3)."""
    days = (end - start).days + 1
    return [
        DailyCount(date=day, orders=counts.get(day, 0))
        for day in (start + timedelta(days=offset) for offset in range(days))
    ]


def change_percent(total: int, previous_total: int) -> float | None:
    """Spec §7 step 5: percentage change from the previous period, or None if it had no orders (AC-6)."""
    if previous_total == 0:
        return None
    return round((total - previous_total) / previous_total * 100, 2)


def order_volume(db: sqlite3.Connection, start: date | None, end: date | None) -> OrderVolume:
    """Spec §7: the order-volume figures for a period, or for the default period."""
    validate_period(start, end)
    latest = latest_order_date(db)
    periods = resolve_periods(start, end, latest)

    daily = daily_series(count_by_day(db, periods.start, periods.end), periods.start, periods.end)
    total = sum(entry.orders for entry in daily)  # AC-4: the total is the sum of the series
    previous_total = sum(count_by_day(db, periods.previous_start, periods.previous_end).values())

    return OrderVolume(
        period=Period(start=periods.start, end=periods.end, days=periods.days),
        previous_period=PreviousPeriod(start=periods.previous_start, end=periods.previous_end),
        is_default_period=periods.is_default,
        latest_order_date=latest,
        total=total,
        previous_total=previous_total,
        change_percent=change_percent(total, previous_total),
        daily=daily,
    )


# --- Fulfilment stages (spec OV-02 §7) ---------------------------------------------------

# The five stages, in display order (intent OV-02 BR6).
STAGES = ("awaiting_approval", "with_seller", "with_carrier", "delivered", "cancelled")

# Statuses that put an order in Cancelled whatever its dates (intent OV-02 BR8).
CANCELLED_STATUSES = ("canceled", "unavailable")

# One stage per order, first match wins (spec OV-02 §7 step 4). Otherwise the furthest stage
# whose date is recorded decides (BR9): dates are only tested for presence, never compared in
# time or with the period's end (BR10), so the stage is the one at the end of the data. A NULL
# or an empty string is not a recorded date. Every value is bound; the SQL text is fixed.
_STAGE_COUNTS_SQL = """
SELECT
    CASE
        WHEN order_status IN (?, ?) THEN 'cancelled'
        WHEN COALESCE(order_delivered_customer_date, '') <> '' THEN 'delivered'
        WHEN COALESCE(order_delivered_carrier_date, '') <> '' THEN 'with_carrier'
        WHEN COALESCE(order_approved_at, '') <> '' THEN 'with_seller'
        ELSE 'awaiting_approval'
    END AS stage,
    COUNT(*) AS orders
FROM olist_orders
WHERE order_purchase_timestamp >= ? AND order_purchase_timestamp < ?
GROUP BY stage
"""


def stage_counts(db: sqlite3.Connection, start: date | None, end: date | None) -> FulfilmentStages:
    """Spec OV-02 §7: orders placed in a period (or the default period), by fulfilment stage.

    The period is resolved and bounded exactly as for order_volume, so the total always equals
    the order-volume total for the same request (intent OV-02 BR5).
    """
    validate_period(start, end)
    latest = latest_order_date(db)
    periods = resolve_periods(start, end, latest)

    try:
        rows = db.execute(
            _STAGE_COUNTS_SQL,
            (*CANCELLED_STATUSES, periods.start.isoformat(), _day_after(periods.end)),
        ).fetchall()
    except sqlite3.OperationalError as exc:
        raise OrderDataUnavailable() from exc
    found = {row["stage"]: row["orders"] for row in rows}

    stages = [StageCount(stage=stage, orders=found.get(stage, 0)) for stage in STAGES]
    return FulfilmentStages(
        period=Period(start=periods.start, end=periods.end, days=periods.days),
        is_default_period=periods.is_default,
        latest_order_date=latest,
        total=sum(entry.orders for entry in stages),
        stages=stages,
    )


# --- Delivery performance (spec OV-03 §7) ------------------------------------------------

# An open order more than this many days past its promised day has no outcome recorded,
# rather than being overdue (intent OV-03 BR17).
NO_OUTCOME_AFTER_DAYS = 45

# Orders placed in the period and delivered (spec OV-03 §7 steps 3-4): not Cancelled (OV-02
# BR8), a recorded delivery date and a recorded promised date (spec OQ-S2). Calendar days are
# compared as text, so the time of day is ignored (intent BR14). Every value is bound.
_DELIVERED_SQL = """
SELECT
    COALESCE(SUM(substr(order_delivered_customer_date, 1, 10)
                 <= substr(order_estimated_delivery_date, 1, 10)), 0) AS on_time,
    COALESCE(SUM(substr(order_delivered_customer_date, 1, 10)
                 > substr(order_estimated_delivery_date, 1, 10)), 0) AS late
FROM olist_orders
WHERE order_purchase_timestamp >= ? AND order_purchase_timestamp < ?
  AND order_status NOT IN (?, ?)
  AND COALESCE(order_delivered_customer_date, '') <> ''
  AND COALESCE(order_estimated_delivery_date, '') <> ''
"""

# Open orders, whatever the period (spec OV-03 §7 step 5, intent BR18): not Cancelled, no
# recorded delivery date, a recorded promised date. Days past = reference day - promised day:
# 1 to the limit → overdue; more → no outcome; 0 or less → in no figure (intent BR20).
_OPEN_SQL = """
WITH open_orders AS (
    SELECT julianday(?) - julianday(substr(order_estimated_delivery_date, 1, 10)) AS days_past
    FROM olist_orders
    WHERE order_status NOT IN (?, ?)
      AND COALESCE(order_delivered_customer_date, '') = ''
      AND COALESCE(order_estimated_delivery_date, '') <> ''
)
SELECT
    COALESCE(SUM(days_past >= 1 AND days_past <= ?), 0) AS overdue,
    COALESCE(SUM(days_past > ?), 0) AS no_outcome
FROM open_orders
"""


def delivery_performance(db: sqlite3.Connection, start: date | None, end: date | None) -> DeliveryPerformance:
    """Spec OV-03 §7: delivered figures for a period (or the default period), and open figures.

    The period is resolved and bounded exactly as for order_volume (intent OV-03 BR19). The open
    figures ignore the period and are measured on the latest order date (BR15, BR18).
    """
    validate_period(start, end)
    latest = latest_order_date(db)
    periods = resolve_periods(start, end, latest)

    try:
        delivered = db.execute(
            _DELIVERED_SQL,
            (periods.start.isoformat(), _day_after(periods.end), *CANCELLED_STATUSES),
        ).fetchone()
        still_open = db.execute(
            _OPEN_SQL,
            (latest.isoformat(), *CANCELLED_STATUSES, NO_OUTCOME_AFTER_DAYS, NO_OUTCOME_AFTER_DAYS),
        ).fetchone()
    except sqlite3.OperationalError as exc:
        raise OrderDataUnavailable() from exc

    on_time, late = delivered["on_time"], delivered["late"]
    return DeliveryPerformance(
        period=Period(start=periods.start, end=periods.end, days=periods.days),
        is_default_period=periods.is_default,
        latest_order_date=latest,
        delivered=DeliveredFigures(
            on_time=on_time,
            late=late,
            # Unrounded; the UI rounds once (intent BR16). None, never 0%, without deliveries (AC-26).
            on_time_rate=on_time / (on_time + late) * 100 if on_time + late else None,
        ),
        open=OpenFigures(
            reference_date=latest,
            overdue=still_open["overdue"],
            no_outcome=still_open["no_outcome"],
            no_outcome_after_days=NO_OUTCOME_AFTER_DAYS,
        ),
    )
