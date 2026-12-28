"""Order volumes (spec OV-01 §7).

Every order counts once, on the date its purchase was recorded, whatever its
status or number of items (intent §14 Q2, Q3, Q17). Read-only: nothing here
writes to the database.
"""

import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta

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
    previous_end = start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=days - 1)
    return Periods(start, end, previous_start, previous_end, is_default)
