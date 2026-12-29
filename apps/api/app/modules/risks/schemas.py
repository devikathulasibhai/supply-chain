"""Response models for GET /api/risks/orders (spec tasks/work/OV-04/OV-04/spec.md §6.1)."""

from datetime import date
from typing import Literal

from pydantic import BaseModel

Level = Literal["High", "Medium", "Low"]
RuleCode = Literal["RK1", "RK2", "RK3", "RK4", "RK5", "RK6", "RK7", "RK8", "RK9"]
RuleStatus = Literal["matched", "not_matched", "not_available"]


class RuleResult(BaseModel):
    rule: RuleCode
    status: RuleStatus
    # Set only when status is "not_available": the missing information (intent BR30, §11).
    missing: str | None = None


class Seller(BaseModel):
    """The order's main seller (intent BR37)."""

    seller_id: str
    state: str | None


class Reason(BaseModel):
    """A plain-language reason for one matched rule (DR-04 spec tasks/work/OV-04/DR-04/spec.md §6.1)."""

    rule: RuleCode
    severity: Level
    text: str
    # The figures as they appear in `text`, after rounding (DR-04 spec §6.1, §13 OQ-06).
    facts: dict[str, bool | int | float | str]


class AtRiskOrder(BaseModel):
    order_id: str
    level: Level
    score: int
    promised_date: date
    days_left: int
    seller: Seller | None
    other_sellers: int
    customer_state: str | None
    categories: list[str]
    rules: list[RuleResult]
    # DR-04: one reason per matched rule, most severe first (DR-04 intent BR38, BR40).
    reasons: list[Reason] = []


class FilterOption(BaseModel):
    value: str
    orders: int


class RiskOption(FilterOption):
    name: str
    severity: Level


class FilterOptions(BaseModel):
    levels: list[FilterOption]
    risks: list[RiskOption]
    categories: list[FilterOption]
    sellers: list[FilterOption]
    seller_states: list[FilterOption]
    customer_states: list[FilterOption]


class AtRiskOrders(BaseModel):
    data_date: date
    eligible_orders: int
    at_risk_orders: int
    matching_orders: int
    page: int
    page_size: int
    pages: int
    orders: list[AtRiskOrder]
    filters: FilterOptions


# --- OV-13: GET /api/risks/summary (spec tasks/work/OV-04/OV-13/spec.md §6.1) ----------------


class LevelCount(BaseModel):
    level: Level
    orders: int


class RiskCount(BaseModel):
    rule: RuleCode
    name: str
    severity: Level
    orders: int


class RiskSummary(BaseModel):
    """Counts only: no order, seller or customer (OV-13 spec §6.1, §9)."""

    data_date: date
    at_risk_orders: int
    levels: list[LevelCount]  # always High, Medium, Low
    risks: list[RiskCount]  # always nine, by orders descending, then rule number
    overdue_orders: int
    no_outcome_orders: int


# --- DR-06: GET /api/risks/orders/{order_id}/review-evidence (spec tasks/work/OV-04/DR-06/spec.md §6.1)


class ReviewSource(BaseModel):
    """One past review shown as evidence; ID, date and score come from the data (BR65)."""

    review_id: str
    answered_on: date
    score: int
    match: Literal["seller", "region"]
    region_state: str | None  # the destination state for a region match, else None
    original_text: str  # the screened comment (personal details replaced)
    translation: str | None  # AI-generated; None when it is missing


class SummarySentence(BaseModel):
    text: str  # AI-generated
    source_ids: list[str]  # review IDs, all among the sources (BR67)


class ReviewEvidence(BaseModel):
    order_id: str
    data_date: date
    status: Literal["ready", "sources_only", "not_enough_reviews"]
    seller_used: bool
    relevant_reviews: int
    summary: list[SummarySentence] | None
    summary_note: Literal["unchecked"] | None
    sources: list[ReviewSource]
