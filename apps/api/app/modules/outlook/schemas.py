"""Response models for expected demand (spec OV-08 §6.1)."""

from datetime import date
from typing import Literal

from pydantic import BaseModel

# One day's units and a run of days, exactly as OV-07 returns them (spec OV-07 §6.1).
from app.modules.demand.schemas import DailyUnits, DateRange


class Accuracy(BaseModel):
    """How the method did on the reporting test dates (spec §7.4)."""

    average_error_percent: float  # one decimal
    ranges_held: int
    tests: int


class Estimate(BaseModel):
    method: str
    method_label: str
    total: int
    low: int
    high: int
    # None with fewer than 4 test dates; low = high = total then (spec §7.3).
    accuracy: Accuracy | None
    uncertain: bool  # average_error_percent >= 20 (intent OQ-06)


class Outlook(BaseModel):
    data_date: date
    period: DateRange  # D+1 … D+28
    enough_sales: bool
    last_28_total: int  # the 28 days ending on D (intent BR118)
    recorded: list[DailyUnits]  # the 56 days ending on D
    expected: list[DailyUnits]  # D+1 … D+28, summing to estimate.total; empty with too few sales
    estimate: Estimate | None  # None with too few sales (BR113)


# --- The demand agent (spec §6.1 `DemandAgentResult`; T9) ---------------------------------


class AgentFigure(BaseModel):
    """One figure the explanation rests on, computed by the server (BR124)."""

    key: str
    label: str
    value: int | float | str
    display: str


class StandardChoice(BaseModel):
    """The standard method and its error on the choosing test dates (spec §7.3)."""

    method: str
    choosing_error_percent: float | None  # None with fewer than 4 test dates (plan §21 OQ-10)


class DemandAgentResult(BaseModel):
    """``POST /api/demand/outlook/agent`` (spec §6.1).

    ``ready``: every field is filled. ``no_better_estimate``: ``standard`` and ``checks``
    only. ``no_estimate``: every field but ``status`` is null or empty.
    """

    status: Literal["ready", "no_better_estimate", "no_estimate"]
    standard: StandardChoice | None
    estimate: Estimate | None  # the chosen method, worked out by forecast.py (plan §18 #10)
    explanation: str | None  # the AI's text, with {key} placeholders
    explanation_text: str | None  # each {key} replaced by its figure's display, by the server
    figures: list[AgentFigure] | None
    checks: list[str]  # the lookups made, in words, built by the server (BR125)
