"""Response models for the demand-trend endpoints (spec OV-07 §6.1)."""

from datetime import date
from typing import Literal

from pydantic import BaseModel


class DateRange(BaseModel):
    """A run of whole days, both ends inclusive."""

    start: date
    end: date


class ChartRange(BaseModel):
    """The days the chart shows: always ending on the data date (intent BR104)."""

    start: date
    end: date
    days: int


class DailyUnits(BaseModel):
    date: date
    units: int


class CategoryRef(BaseModel):
    # The stored category name (English since the data was translated), or "uncategorised" (spec §13 OQ-04).
    key: str
    # The English name as stored, else the stored name, else "Uncategorised".
    name: str


class CategoryTrend(BaseModel):
    category: CategoryRef
    units: int  # the last 28 days
    previous_units: int  # the 28 days before
    change_units: int  # units - previous_units
    # Unrounded; None when previous_units is 0 ("New in this period").
    change_percent: float | None
    label: Literal["increasing", "decreasing"]


class LabelRule(BaseModel):
    """The limits behind the labels (intent BR101), for the page's explanation."""

    min_units: int
    min_change_percent: int
    max_chance: float


class DemandTrend(BaseModel):
    """The overview's demand section (spec §6.1)."""

    data_date: date
    period: DateRange
    previous_period: DateRange
    chart: ChartRange
    # True when the overview's date range moved the chart's start earlier.
    chart_follows_range: bool
    # True when the range started before the first recorded order day, so the chart
    # starts on that day instead (intent BR104; spec §7.1 step 2).
    chart_start_limited: bool
    total: int
    previous_total: int
    # Unrounded; None when previous_total is 0.
    change_percent: float | None
    daily: list[DailyUnits]
    increasing: list[CategoryTrend]
    decreasing: list[CategoryTrend]
    label_rule: LabelRule


class CategoryDemand(BaseModel):
    """One category's demand page (spec §6.1); the chart is always 56 days."""

    data_date: date
    period: DateRange
    previous_period: DateRange
    chart: ChartRange
    category: CategoryRef
    total: int
    previous_total: int
    change_percent: float | None
    daily: list[DailyUnits]
