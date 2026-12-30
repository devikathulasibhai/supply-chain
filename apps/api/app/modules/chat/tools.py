"""The sub-agents' tools. Each one calls an existing service with checked inputs and turns its
result into figures; none writes data and none runs SQL of its own.

A tool's inputs come from the AI, so each is checked here before the service sees it: dates
must be ISO dates on or before the data date, enums must be one of their values. A bad input
is answered with an error message to the AI, never passed on.
"""

import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

from app.modules.chat.figures import (
    Figure,
    count_figure,
    date_figure,
    percent_figure,
    text_figure,
)
from app.modules.orders import service as orders
from app.modules.risks import service as risks
from app.modules.risks.service import DATA_DATE

# The earliest date a question may ask about: the shifted Olist data starts in September 2024.
EARLIEST_DATE = date(2024, 1, 1)


class ToolInputError(Exception):
    """An input the AI sent is not allowed; the message goes back to the AI."""


class ToolDataError(Exception):
    """The service could not read the data."""


@dataclass(frozen=True)
class Tool:
    name: str
    short: str  # the figure-key prefix: short_1, short_2, ... per call
    description: str
    properties: dict[str, Any]  # JSON schema of the inputs; every one is required (strict)
    run: Callable[[sqlite3.Connection, dict[str, Any]], list[Figure]]
    note: str = ""  # fixed text sent with the result, to help the AI read it
    # A fixed sentence the server adds to the reply when it cites this tool's figures, so an
    # estimate or a sample is always labelled, whatever the AI wrote.
    notice: str = ""

    def schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {"type": "object", "properties": self.properties,
                               "required": list(self.properties), "additionalProperties": False},
                "strict": True,
            },
        }


# --- Input checks ----------------------------------------------------------------------------

DATE_PROPERTY = {"type": "string", "description": "An ISO date, YYYY-MM-DD."}
PERIOD_PROPERTIES = {
    "start": {**DATE_PROPERTY, "description": "First day of the period, YYYY-MM-DD."},
    "end": {**DATE_PROPERTY, "description": "Last day of the period, YYYY-MM-DD, on or before "
                                            "the data date."},
}


def check_keys(args: Any, expected: set[str]) -> dict[str, Any]:
    if not isinstance(args, dict) or set(args) != expected:
        raise ToolInputError("These inputs are not allowed.")
    return args


def to_date(value: Any, name: str) -> date:
    if not isinstance(value, str):
        raise ToolInputError(f"{name} must be a date written YYYY-MM-DD.")
    try:
        day = date.fromisoformat(value)
    except ValueError as exc:
        raise ToolInputError(f"{name} must be a date written YYYY-MM-DD.") from exc
    if not EARLIEST_DATE <= day <= DATA_DATE:
        raise ToolInputError(f"{name} must be between {EARLIEST_DATE} and the data date {DATA_DATE}.")
    return day


def to_period(args: Any) -> tuple[date, date]:
    args = check_keys(args, {"start", "end"})
    start, end = to_date(args["start"], "start"), to_date(args["end"], "end")
    if start > end:
        raise ToolInputError("start must be on or before end.")
    return start, end


def period_figures(period: Any) -> list[Figure]:
    return [
        date_figure("period_start", "First day of the period", period.start),
        date_figure("period_end", "Last day of the period", period.end),
        count_figure("period_days", "Days in the period", period.days),
    ]


# --- Orders & delivery (orders.service, risks.overdue_counts) --------------------------------

STAGE_LABELS = {
    "awaiting_approval": "Awaiting approval",
    "with_seller": "With seller",
    "with_carrier": "With carrier",
    "delivered": "Delivered",
    "cancelled": "Cancelled",
}


def _order_volume(db: sqlite3.Connection, args: Any) -> list[Figure]:
    start, end = to_period(args)
    try:
        volume = orders.order_volume(db, start, end)
    except orders.OrderVolumeError as exc:
        raise ToolDataError() from exc
    return [
        *period_figures(volume.period),
        count_figure("orders", "Orders placed in the period", volume.total),
        date_figure("previous_start", "First day of the previous period", volume.previous_period.start),
        date_figure("previous_end", "Last day of the previous period", volume.previous_period.end),
        count_figure("previous_orders", "Orders placed in the previous period", volume.previous_total),
        percent_figure("change_percent", "Change against the previous period", volume.change_percent),
    ]


def _fulfilment_stages(db: sqlite3.Connection, args: Any) -> list[Figure]:
    start, end = to_period(args)
    try:
        stages = orders.stage_counts(db, start, end)
    except orders.OrderVolumeError as exc:
        raise ToolDataError() from exc
    return [
        *period_figures(stages.period),
        count_figure("orders", "Orders placed in the period", stages.total),
        *(count_figure(row.stage, f"{STAGE_LABELS[row.stage]} orders", row.orders)
          for row in stages.stages),
        date_figure("status_as_of", "Stages as recorded on", stages.latest_order_date),
    ]


def _delivery_performance(db: sqlite3.Connection, args: Any) -> list[Figure]:
    start, end = to_period(args)
    try:
        performance = orders.delivery_performance(db, start, end)
    except orders.OrderVolumeError as exc:
        raise ToolDataError() from exc
    on_time, late = performance.delivered.on_time, performance.delivered.late
    return [
        *period_figures(performance.period),
        count_figure("delivered", "Orders placed in the period and delivered", on_time + late),
        count_figure("on_time", "Delivered on or before the promised day", on_time),
        count_figure("late", "Delivered after the promised day", late),
        percent_figure("on_time_rate", "Share delivered on time", performance.delivered.on_time_rate),
        date_figure("outcomes_as_of", "Deliveries as recorded on", performance.latest_order_date),
    ]


def _overdue_orders(db: sqlite3.Connection, args: Any) -> list[Figure]:
    check_keys(args, set())
    try:
        overdue, no_outcome = risks.overdue_counts(db, DATA_DATE)
    except risks.RiskDataUnavailable as exc:
        raise ToolDataError() from exc
    return [
        date_figure("as_of", "Measured on", DATA_DATE),
        count_figure("overdue", "Open orders past their promised day", overdue),
        count_figure("no_outcome", "Open orders far past their promised day, with no outcome "
                                   "recorded", no_outcome),
        count_figure("no_outcome_after_days", "Days past the promise after which an order has "
                                              "no outcome", risks.NO_OUTCOME_AFTER_DAYS),
    ]


DELIVERY_TOOLS = (
    Tool("get_order_volume", "volume",
         "Number of orders placed in a period, and in the previous period of the same length.",
         PERIOD_PROPERTIES, _order_volume),
    Tool("get_fulfilment_stages", "stages",
         "Orders placed in a period, by fulfilment stage: awaiting approval, with seller, with "
         "carrier, delivered, cancelled.",
         PERIOD_PROPERTIES, _fulfilment_stages,
         note="Stages are as recorded on status_as_of, the end of the data, which can be after "
              "the period."),
    Tool("get_delivery_performance", "delivery",
         "Orders placed in a period that have been delivered: how many on time and how many "
         "late against the promised day, and the on-time share.",
         PERIOD_PROPERTIES, _delivery_performance,
         note="Counts orders PLACED in the period that were delivered, not orders delivered "
              "during the period. Deliveries are as recorded on outcomes_as_of."),
    Tool("get_overdue_orders", "overdue",
         "Open orders already past their promised delivery day, measured on the data date.",
         {}, _overdue_orders),
)
