"""The inventory agent's explanation of one position, for the Inventory page's product details.

It is the chatbot's Inventory sub-agent (``chat.agents.INVENTORY``), run on one task: explain
this product at this seller. It reads only, through its own lookups, within the sub-agent's
limits (6 lookups, 5 model calls, 20 seconds). The AI writes ``{key}`` placeholders; the server
fills in every number, and the explanation is shown only if

- the sub-agent answered and passed its own checks (no digit outside a placeholder), and
- it cites the position's suggested action, and its quantity when an order is suggested, and
- every figure it cites from a position lookup is for this product and seller.

Otherwise the page keeps every number and shows that the explanation is not available. A
position with missing data gets the fixed "Not enough data" sentence, without AI. Nothing is
saved, ordered or changed. Only the router's POST route imports this module.
"""

import logging
import sqlite3
import time
from collections.abc import Callable
from contextlib import AbstractContextManager

import openai

from app.modules.chat.agents import INVENTORY
from app.modules.chat.figures import cited, fill
from app.modules.chat.subagent import run_subagent
from app.modules.inventory import replenishment as rp
from app.modules.inventory import schemas
from app.modules.inventory.service import SIMULATED_NOTE, Position, StockBook
from app.modules.inventory.summary import summary
from app.modules.inventory.views import SUGGESTION_ONLY

logger = logging.getLogger(__name__)

DbFactory = Callable[[], AbstractContextManager[sqlite3.Connection]]
TIME_LIMIT_SECONDS = 20.0
ORDERING = (rp.Action.ORDER_NOW, rp.Action.ORDER_SOON)
# The sub-agent's own checks (chat.subagent.REPAIR): the AI answered, but not usably.
CHECK_FAILURES = ("digit", "unknown_key", "unit", "invalid_output")


def task_for(p: Position) -> str:
    return (
        f"Explain to the user, in one or two short sentences, the stock of product {p.product_id} "
        f"at seller {p.store_id}: the units left, the days of stock, the supplier lead time, and "
        "the suggested action with its quantity and order-by date when there is one. Call "
        "get_replenishment once with these two IDs, and cite its action figure and, when it has "
        "one, its quantity figure. Use only that lookup's figures. Do not give a cause."
    )


def outcome(status: str, text: str | None, ai: bool, p: Position) -> schemas.Explanation:
    a = p.assessment
    return schemas.Explanation(status=status, explanation=text, ai_generated=ai, action=a.action.value,
                               action_label=a.action_label, quantity=a.quantity, order_by=a.order_by,
                               simulated_note=SIMULATED_NOTE, suggestion_only=SUGGESTION_ONLY)


def check(findings: str, figures: dict, p: Position) -> str | None:
    """The first problem with an explanation, or None."""
    used = cited(findings, figures)
    if not used:
        return "no_figures"
    prefixes = {f.key.rsplit(".", 1)[0] for f in used}
    for prefix in prefixes:
        for name, want in (("product", p.product_id), ("store", p.store_id)):
            figure = figures.get(f"{prefix}.{name}")
            if figure is not None and figure.value != want:
                return "other_position"
    keys = {f.key.rsplit(".", 1)[1] for f in used if f.key.split(".", 1)[0].startswith("replenishment_")}
    if "action" not in keys and "summary" not in keys:
        return "no_action"
    if p.assessment.action in ORDERING and "quantity" not in keys and "summary" not in keys:
        return "no_quantity"
    return None


def explain(p: Position, book: StockBook, *, db_factory: DbFactory, client: openai.OpenAI | None,
            clock: Callable[[], float] = time.monotonic) -> schemas.Explanation:
    """Never raises: any failure gives ``unavailable`` or ``no_explanation`` with the numbers."""
    if p.assessment.action is rp.Action.NOT_ENOUGH_DATA:
        return outcome("not_enough_data", summary(p, book), False, p)
    if client is None:  # no OpenAI key
        logger.info("inventory_explanation status=unavailable reason=not_configured")
        return outcome("unavailable", None, False, p)
    started = clock()
    result = run_subagent(INVENTORY, task_for(p), db_factory=db_factory, client=client,
                          deadline=started + TIME_LIMIT_SECONDS, clock=clock)
    if result.status == "failed" and result.reason in CHECK_FAILURES:
        logger.info("inventory_explanation status=no_explanation reason=%s", result.reason)
        return outcome("no_explanation", None, False, p)
    if result.status == "failed":
        logger.info("inventory_explanation status=unavailable reason=%s", result.reason or "-")
        return outcome("unavailable", None, False, p)
    problem = "no_data" if result.status != "answered" else check(result.findings, result.figures, p)
    if problem:
        logger.info("inventory_explanation status=no_explanation reason=%s", problem)
        return outcome("no_explanation", None, False, p)
    logger.info("inventory_explanation status=ready lookups=%s", ",".join(result.lookups))
    return outcome("ready", fill(result.findings, result.figures), True, p)
