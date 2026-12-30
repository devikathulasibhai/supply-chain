"""The delivery-risk agent's tools, over ``risks.service`` (scored as of the data date)."""

import re
import sqlite3
from typing import Any

from app.modules.chat.figures import Figure, count_figure, date_figure, text_figure
from app.modules.chat.tools import Tool, ToolDataError, ToolInputError, check_keys
from app.modules.risks import service as risks
from app.modules.risks.service import DATA_DATE, LEVEL_ORDER, RULES

MAX_LISTED = 5  # orders listed by one lookup; the count covers every matching order
MAX_REASONS = 5
_STATE = re.compile(r"[A-Z]{2}")
_ORDER_ID = re.compile(r"[0-9a-f]{32}")
NOTICE = "Risk levels are estimates from fixed rules, scored as of the data date."
RISK_CODES = "; ".join(f"{code} {name} ({level})" for code, (name, level) in RULES.items())


def _summary(db: sqlite3.Connection, args: Any) -> list[Figure]:
    check_keys(args, set())
    try:
        summary = risks.risk_summary(db)
    except risks.RiskDataUnavailable as exc:
        raise ToolDataError() from exc
    figures = [
        date_figure("as_of", "Scored as of", summary.data_date),
        count_figure("at_risk", "Open orders at risk of late delivery", summary.at_risk_orders),
        *(count_figure(f"level_{row.level}", f"{row.level}-risk orders", row.orders)
          for row in summary.levels),
    ]
    for row in summary.risks:
        figures += [text_figure(f"{row.rule}_name", f"Risk {row.rule}", f"{row.name} ({row.severity})"),
                    count_figure(f"{row.rule}_orders", f"Orders with risk {row.rule}: {row.name}", row.orders)]
    return figures


def _optional(args: dict, name: str, check) -> str | None:
    value = args[name]
    if value is None:
        return None
    if not isinstance(value, str):
        raise ToolInputError(f"{name} must be text or null.")
    return check(value.strip())


def _state(value: str) -> str:
    value = value.upper()
    if not _STATE.fullmatch(value):
        raise ToolInputError("A state must be a two-letter Brazilian state code, such as SP.")
    return value


def _list(db: sqlite3.Connection, args: Any) -> list[Figure]:
    args = check_keys(args, {"level", "risk", "customer_state", "seller_state", "category"})
    level = args["level"]
    if level is not None and level not in LEVEL_ORDER:
        raise ToolInputError("level must be High, Medium, Low or null.")
    risk = args["risk"]
    if risk is not None and risk not in RULES:
        raise ToolInputError(f"risk must be one of {', '.join(RULES)} or null.")
    filters = risks.Filters(
        level=level, risk=risk,
        customer_state=_optional(args, "customer_state", _state),
        seller_state=_optional(args, "seller_state", _state),
        category=_optional(args, "category", lambda v: v.lower().replace(" ", "_")),
    )
    try:
        found = risks.at_risk_orders(db, filters)
    except risks.RiskDataUnavailable as exc:
        raise ToolDataError() from exc
    if filters.category is not None and filters.category not in {o.value for o in found.filters.categories}:
        raise ToolInputError("No at-risk order has that product category. Categories are English "
                             "names such as bed_bath_table.")
    figures = [
        date_figure("as_of", "Scored as of", found.data_date),
        count_figure("matching", "At-risk orders matching the filters", found.matching_orders),
        count_figure("at_risk", "All at-risk orders", found.at_risk_orders),
        count_figure("listed", "Orders listed below (highest risk first)", min(MAX_LISTED, len(found.orders))),
    ]
    for n, order in enumerate(found.orders[:MAX_LISTED], start=1):
        figures += _order_figures(f"order_{n}", order, reasons=1)
    return figures


def _order_figures(prefix: str, order: Any, reasons: int) -> list[Figure]:
    figures = [
        text_figure(f"{prefix}_id", "Order ID", order.order_id),
        text_figure(f"{prefix}_level", "Risk level", order.level),
        date_figure(f"{prefix}_promised", "Promised delivery date", order.promised_date),
        count_figure(f"{prefix}_days_left", "Days left to the promised date", order.days_left),
        text_figure(f"{prefix}_customer_state", "Destination state", order.customer_state),
        text_figure(f"{prefix}_seller_state", "Seller's state", order.seller.state if order.seller else None),
        text_figure(f"{prefix}_categories", "Product categories", ", ".join(order.categories) or None),
    ]
    for k, reason in enumerate(order.reasons[:reasons], start=1):
        figures.append(text_figure(f"{prefix}_reason_{k}", f"Reason {k} ({reason.severity})", reason.text))
    return figures


def _explain(db: sqlite3.Connection, args: Any) -> list[Figure]:
    args = check_keys(args, {"order_id"})
    order_id = args["order_id"]
    if not isinstance(order_id, str) or not _ORDER_ID.fullmatch(order_id.strip().lower()):
        raise ToolInputError("order_id must be a 32-character order ID.")
    order_id = order_id.strip().lower()
    try:
        scoring = risks.score_orders(db)
        scored = next((s for s in scoring.at_risk if s.order.order_id == order_id), None)
        facts = None if scored else risks.order_facts(db, order_id)[0]
    except risks.RiskDataUnavailable as exc:
        raise ToolDataError() from exc
    figures = [date_figure("as_of", "Scored as of", DATA_DATE), text_figure("order_id", "Order ID", order_id)]
    if scored is None:
        status = "open, not at risk" if facts is not None else "not an open order on the data date"
        return [*figures, text_figure("status", "Risk status", status)]
    return [*figures, text_figure("status", "Risk status", "at risk"),
            *_order_figures("order", scored.order, reasons=MAX_REASONS)]


NULLABLE = {"type": ["string", "null"]}

RISK_TOOLS = (
    Tool("get_risk_summary", "summary",
         "How many open orders are at risk of late delivery on the data date, by level (High, "
         "Medium, Low) and by risk.",
         {}, _summary, notice=NOTICE,
         note="At-risk levels are estimates from fixed rules, not facts. Each order can match "
              "several risks, so the risk counts add up to more than the orders at risk."),
    Tool("list_at_risk_orders", "list",
         "The at-risk orders matching optional filters, highest risk first: their count and the "
         f"first {MAX_LISTED} orders with their main reason.",
         {"level": {"type": ["string", "null"], "enum": [*LEVEL_ORDER, None]},
          "risk": {"type": ["string", "null"], "enum": [*RULES, None],
                   "description": f"A risk code: {RISK_CODES}."},
          "customer_state": {**NULLABLE, "description": "Destination state code, such as SP."},
          "seller_state": {**NULLABLE, "description": "Seller's state code, such as SP."},
          "category": {**NULLABLE, "description": "English product category, such as bed_bath_table."}},
         _list, notice=NOTICE),
    Tool("explain_order", "explain",
         "One order's risk on the data date: whether it is at risk, its level, promised date, "
         "and the reasons, in plain language.",
         {"order_id": {"type": "string", "description": "The 32-character order ID."}},
         _explain, notice=NOTICE),
)
