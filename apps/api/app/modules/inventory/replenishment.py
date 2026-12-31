"""Stock status and replenishment suggestions for one position (one product at one seller).

Pure arithmetic on figures already read from the data: nothing here reads the database,
calls the AI or knows about HTTP. The page, the product details, the inventory agent and the
chatbot all take their numbers from ``assess``, so they always agree.

Rules (docs/inventory-assumptions.md lists them with the data behind each):

- available stock = stock on hand - reserved stock (reserved stock is not recorded, so 0)
- expected daily demand = the standard demand estimate for the 28 days after the data date
  (OV-08's method on the position's own units sold), / 28
- days of stock left = available / expected daily demand; None ("N/A") when demand is 0
- safety stock = safety factor x spread of daily units sold x sqrt(lead time)
- reorder point = expected demand during the lead time + safety stock
- suggested quantity = demand for (lead time + cover days) + safety stock - available -
  stock on the way, rounded up, at least 0

Every part is rounded to one decimal place before it is used, so the sums shown add up.
"""

import math
import statistics
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

from app.core.config import InventoryLimits


class Status(StrEnum):
    OUT_OF_STOCK = "out_of_stock"
    NOT_ENOUGH_DATA = "not_enough_data"
    LOW_STOCK = "low_stock"
    FUTURE_RISK = "future_risk"
    OVERSTOCKED = "overstocked"
    HEALTHY = "healthy"


class Action(StrEnum):
    ORDER_NOW = "order_now"
    ORDER_SOON = "order_soon"
    WAIT_FOR_INCOMING = "wait_for_incoming"
    REDUCE_OR_PAUSE = "reduce_or_pause"
    NO_ACTION = "no_action"
    NOT_ENOUGH_DATA = "not_enough_data"


STATUS_LABELS: dict[Status, str] = {
    Status.OUT_OF_STOCK: "Out of stock",
    Status.NOT_ENOUGH_DATA: "Not enough data",
    Status.LOW_STOCK: "Low stock",
    Status.FUTURE_RISK: "Future risk",
    Status.OVERSTOCKED: "Overstocked",
    Status.HEALTHY: "Healthy",
}
ACTION_LABELS: dict[Action, str] = {
    Action.ORDER_NOW: "Order now",
    Action.ORDER_SOON: "Order soon",
    Action.WAIT_FOR_INCOMING: "Wait for incoming stock",
    Action.REDUCE_OR_PAUSE: "Reduce or pause ordering",
    Action.NO_ACTION: "No action needed",
    Action.NOT_ENOUGH_DATA: "Not enough data for a recommendation",
}
# Most urgent first. "Not enough data" comes before the positions that need no order.
URGENCY: tuple[Status, ...] = (
    Status.OUT_OF_STOCK, Status.LOW_STOCK, Status.FUTURE_RISK, Status.NOT_ENOUGH_DATA,
    Status.OVERSTOCKED, Status.HEALTHY,
)
MISSING_LEAD_TIME = "supplier lead time"
MISSING_HISTORY = "demand history"
HORIZON_DAYS = 365  # how far ahead the order-by and run-out dates are looked for


@dataclass(frozen=True)
class Incoming:
    ordered_on: date
    arrives_on: date
    units: int


@dataclass(frozen=True)
class Inputs:
    on_hand: int  # stock recorded on the data date (simulated)
    expected_28: int | None  # expected units in the 28 days after the data date; None: no history
    recent_sales: Sequence[int]  # units sold per day, the spread_days ending on the data date
    lead_time: int | None  # days; None: the seller has no handover recorded
    incoming: Sequence[Incoming]  # ordered on or before the data date, arriving after it
    reserved: int | None = None  # None: not recorded


@dataclass(frozen=True)
class Assessment:
    available: int
    daily_demand: float | None  # units a day
    days_left: float | None  # None: "N/A" (no demand) or not worked out
    lead_time: int | None
    lead_demand: float | None  # expected units during the lead time
    cover_demand: float | None  # expected units during the lead time + cover days
    spread: float | None
    safety_stock: float | None
    reorder_point: float | None
    incoming_units: int
    status: Status
    action: Action
    quantity: int | None  # None when it cannot be worked out
    quantity_before_rounding: float | None
    order_by: date | None
    runs_out_on: date | None  # with stock on the way counted; None: not within a year, or no demand
    missing: tuple[str, ...]

    @property
    def status_label(self) -> str:
        return STATUS_LABELS[self.status]

    @property
    def action_label(self) -> str:
        return ACTION_LABELS[self.action]


def one_decimal(value: float) -> float:
    """Round half up to one decimal place."""
    return math.floor(value * 10 + 0.5 + 1e-9) / 10


def _project(available: int, daily: float, incoming: Sequence[Incoming], as_of: date,
             reorder_point: float) -> tuple[date | None, date | None, bool]:
    """Walk the days after ``as_of``: stock falls by the daily demand and rises on each arrival.

    Returns the first day the stock is at or below the reorder point (never before ``as_of``),
    the first day it reaches 0, and whether stock on the way was still to arrive when it did.
    """
    arrivals: dict[date, int] = {}
    for item in incoming:
        arrivals[item.arrives_on] = arrivals.get(item.arrives_on, 0) + item.units
    last_arrival = max(arrivals, default=as_of)
    level = float(available)
    order_by = as_of if level <= reorder_point else None
    runs_out = as_of if level <= 0 else None
    for n in range(1, HORIZON_DAYS + 1):
        day = as_of + timedelta(days=n)
        level = level - daily + arrivals.get(day, 0)
        if order_by is None and level <= reorder_point + 1e-9:
            order_by = day
        if runs_out is None and level <= 1e-9:
            runs_out = day
        if order_by is not None and runs_out is not None:
            break
    late = runs_out is not None and last_arrival > runs_out
    return order_by, runs_out, late


def assess(inputs: Inputs, as_of: date, limits: InventoryLimits) -> Assessment:
    available = max(0, inputs.on_hand - (inputs.reserved or 0))
    incoming_units = sum(item.units for item in inputs.incoming)
    missing = tuple(name for name, absent in ((MISSING_LEAD_TIME, inputs.lead_time is None),
                                               (MISSING_HISTORY, inputs.expected_28 is None)) if absent)
    daily = None if inputs.expected_28 is None else inputs.expected_28 / 28
    days_left = None if not daily else one_decimal(available / daily)

    if missing:
        status = Status.OUT_OF_STOCK if available == 0 else Status.NOT_ENOUGH_DATA
        return Assessment(available, daily, days_left, inputs.lead_time, None, None, None, None, None,
                          incoming_units, status, Action.NOT_ENOUGH_DATA, None, None, None, None, missing)

    lead = inputs.lead_time
    assert daily is not None and lead is not None
    sales = list(inputs.recent_sales)
    spread = statistics.pstdev(sales) if len(sales) > 1 else 0.0
    safety = one_decimal(limits.safety_factor * spread * math.sqrt(lead))
    lead_demand = one_decimal(daily * lead)
    cover_demand = one_decimal(daily * (lead + limits.cover_days))
    reorder_point = one_decimal(lead_demand + safety)
    raw = one_decimal(cover_demand + safety - available - incoming_units)
    quantity = max(0, math.ceil(raw - 1e-9))
    order_by, runs_out, late = _project(available, daily, inputs.incoming, as_of, reorder_point)
    if not daily:
        runs_out = None if available > 0 else as_of

    # Stock in 'lookahead' days: available, plus what arrives by then, minus that many days' demand.
    horizon = as_of + timedelta(days=limits.lookahead_days)
    arriving = sum(item.units for item in inputs.incoming if item.arrives_on <= horizon)
    projected = available + arriving - daily * limits.lookahead_days

    if available == 0:
        status = Status.OUT_OF_STOCK
    elif available <= reorder_point:
        status = Status.LOW_STOCK
    elif (inputs.incoming and late) or projected < reorder_point - 1e-9:
        status = Status.FUTURE_RISK
    elif not daily or (days_left is not None and days_left > limits.overstock_days):
        status = Status.OVERSTOCKED
    else:
        status = Status.HEALTHY

    if status is Status.OVERSTOCKED:
        action = Action.REDUCE_OR_PAUSE
    elif status is Status.HEALTHY:
        action = Action.NO_ACTION
    elif quantity > 0:
        if status is Status.FUTURE_RISK and order_by is not None and order_by > as_of:
            action = Action.ORDER_SOON
        else:
            action = Action.ORDER_NOW
    elif incoming_units > 0:
        action = Action.WAIT_FOR_INCOMING
    else:
        action = Action.NO_ACTION

    if action is Action.ORDER_NOW:
        order_by = as_of
    elif action is not Action.ORDER_SOON:
        order_by = None
    return Assessment(available, daily, days_left, lead, lead_demand, cover_demand, spread, safety,
                      reorder_point, incoming_units, status, action, quantity, raw, order_by,
                      runs_out, ())


def lead_time(handover_days: Sequence[float], limits: InventoryLimits) -> int | None:
    """The seller's median days from purchase to handover, rounded up, within the limits."""
    days = [d for d in handover_days if d is not None and d >= 0]
    if not days:
        return None
    return max(limits.min_lead_days, min(limits.max_lead_days, math.ceil(statistics.median(days))))


def urgency_key(status: Status, days_left: float | None) -> tuple[int, bool, float]:
    return (URGENCY.index(status), days_left is None, days_left or 0.0)
