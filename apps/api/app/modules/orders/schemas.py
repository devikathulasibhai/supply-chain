"""Response models for the order-volume endpoint (spec OV-01 §6.1)."""

from datetime import date

from pydantic import BaseModel


class Period(BaseModel):
    """The period the figures cover, both ends inclusive."""

    start: date
    end: date
    days: int


class PreviousPeriod(BaseModel):
    """The same number of days, ending the day before the period starts."""

    start: date
    end: date


class DailyCount(BaseModel):
    date: date
    orders: int


class OrderVolume(BaseModel):
    period: Period
    previous_period: PreviousPeriod
    is_default_period: bool
    latest_order_date: date
    total: int
    previous_total: int
    # None when the previous period has no orders: there is nothing to compare with.
    change_percent: float | None
    daily: list[DailyCount]
