"""Response models for the order-volume (spec OV-01 §6.1) and fulfilment-stage (spec OV-02 §6.1) endpoints."""

from datetime import date
from typing import Literal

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


# The five fulfilment stages, in display order (intent OV-02 BR6).
StageKey = Literal["awaiting_approval", "with_seller", "with_carrier", "delivered", "cancelled"]


class StageCount(BaseModel):
    stage: StageKey
    orders: int


class FulfilmentStages(BaseModel):
    """Orders placed in the period, by fulfilment stage at the end of the data (spec OV-02 §6.1)."""

    period: Period
    is_default_period: bool
    latest_order_date: date
    # Always the sum of stages[].orders, and equal to the order-volume total for the same request.
    total: int
    # Exactly five entries, in StageKey order.
    stages: list[StageCount]
