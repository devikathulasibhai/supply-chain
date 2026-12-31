"""Response models for the inventory page, a product's details and its explanation."""

from datetime import date
from typing import Literal

from pydantic import BaseModel

Source = Literal["Recorded", "Estimate", "Simulated"]


class Category(BaseModel):
    key: str
    name: str


class StatusCount(BaseModel):
    status: str
    label: str
    count: int


class PositionRow(BaseModel):
    store_id: str  # the seller holding the stock
    product_id: str
    category: Category
    location: str  # the seller's state
    available: int
    expected_28: int | None  # expected units in the 28 days after the stock date
    daily_demand: float | None  # units a day, two decimals
    days_left: float | None  # None: "N/A" (no demand) or not worked out
    status: str
    status_label: str
    action: str
    action_label: str
    quantity: int | None
    order_by: date | None
    missing: list[str]
    summary: str  # written by the server, no AI


class Coverage(BaseModel):
    products: int
    locations: int  # sellers
    positions: int


class FilterOptions(BaseModel):
    statuses: list[StatusCount]
    categories: list[Category]
    locations: list[str]


class Limits(BaseModel):
    cover_days: int
    lookahead_days: int
    overstock_days: int
    safety_factor: float
    order_soon_days: int


class InventoryList(BaseModel):
    data_date: date
    stock_date: date
    simulated_note: str
    coverage: Coverage
    counts: list[StatusCount]  # every status, most urgent first; follows search, category, location
    matching: int  # positions after every filter
    page: int
    page_size: int
    pages: int
    filters: FilterOptions
    limits: Limits
    positions: list[PositionRow]


class IncomingStock(BaseModel):
    ordered_on: date
    arrives_on: date
    units: int


class Input(BaseModel):
    name: str
    value: str
    source: Source


class QuantityPart(BaseModel):
    label: str
    units: float  # negative for what is taken away


class PositionDetail(PositionRow):
    stock_date: date
    simulated_note: str
    on_hand: int
    reserved: int | None  # None: not recorded
    units_sold_28: int
    lead_time: int | None
    lead_demand: float | None
    cover_demand: float | None
    safety_stock: float | None
    reorder_point: float | None
    incoming: list[IncomingStock]
    incoming_units: int
    runs_out_on: date | None
    inputs: list[Input]
    quantity_parts: list[QuantityPart]  # empty when no quantity can be worked out
    quantity_before_rounding: float | None
    why_no_order: str | None
    limits: Limits


class Explanation(BaseModel):
    status: Literal["ready", "not_enough_data", "no_explanation", "unavailable"]
    explanation: str | None  # AI-generated when ai_generated, else the server's fixed text
    ai_generated: bool
    action: str
    action_label: str
    quantity: int | None
    order_by: date | None
    simulated_note: str
    suggestion_only: str
