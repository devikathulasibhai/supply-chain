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


# --- Expected demand by category (the merged overview section) ----------------------------

Confidence = Literal["normal", "low"]


class CategoryExpected(BaseModel):
    """One category's units ordered and expected demand, worked out by the server."""

    key: str  # the stored category name, or "uncategorised"
    name: str  # the English name when there is one, else the stored name, else "Uncategorised"
    units_ordered: int  # the 28 days ending on D
    expected: int  # D+1 … D+28, by the standard method on this category's own 56 days
    percent: float  # expected / the total expected × 100, one decimal (0 when the total is 0)
    confidence: Confidence  # "low" with fewer than 20 units in the 56 days ending on D
    history_units: int  # the 56 days ending on D


class CategoryOption(BaseModel):
    key: str
    name: str


class CategoryForecast(BaseModel):
    """``GET /api/demand/outlook/categories``: what the page, the agent and the chatbot show."""

    data_date: date
    ordered_period: DateRange  # D−27 … D: the units ordered
    period: DateRange  # D+1 … D+28: the expected demand
    method: str
    method_label: str
    customer_state: str | None  # the filters applied; None is all
    category: str | None
    units_ordered: int  # the sum of the categories' units ordered
    expected: int  # the sum of the categories' expected demand
    low_confidence_units: int  # the rule: fewer than this many units in the 56 days
    categories: list[CategoryExpected]  # highest expected demand first
    # The filter choices: every customer state and category with units in the 56 days.
    customer_states: list[str]
    category_options: list[CategoryOption]


# --- The demand agent (spec §6.1 `DemandAgentResult`; T9) ---------------------------------


class AgentFigure(BaseModel):
    """One figure the explanation rests on, computed by the server (BR124)."""

    key: str
    label: str
    value: int | float | str
    display: str


class DemandAgentResult(BaseModel):
    """``POST /api/demand/outlook/agent``: the numbers and the agent's explanation of them.

    ``forecast`` is always given: the same ``CategoryForecast`` as the GET, worked out by the
    server, never by the AI. ``ready``: the explanation passed every check. ``no_explanation``:
    it failed a check or a limit was reached. ``unavailable``: the AI could not be reached or
    gave no usable answer. ``too_few_sales``: fewer than 20 units in the 56 days for these
    filters, so the AI was not asked. Only ``ready`` has an explanation.
    """

    status: Literal["ready", "no_explanation", "unavailable", "too_few_sales"]
    forecast: CategoryForecast
    explanation: str | None  # the AI's text, with {key} placeholders
    explanation_text: str | None  # each {key} replaced by its figure's display, by the server
    figures: list[AgentFigure] | None
    checks: list[str]  # the lookups made, in words, built by the server (BR125)
