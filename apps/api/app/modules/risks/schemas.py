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
