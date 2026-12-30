"""DR-07 lookups (spec tasks/work/OV-04/DR-07/spec.md §6.5, §7 step 2).

Four read-only lookups for one at-risk order as of `D`. Each returns figures with a fixed
key, label, value and display text. Every figure comes from the cached OV-04 facts
(`risks.service.order_facts`), so it agrees with the at-risk list, except the review counts,
which come from one parameterised query. Nothing here writes, and nothing here sends data
anywhere: the agent (agent.py) decides what leaves the server.
"""

import sqlite3
from dataclasses import dataclass
from datetime import date
from fractions import Fraction
from typing import Any, Callable

from app.modules.reviews.evidence import screen
from app.modules.risks.reasons import half_up
from app.modules.risks.schemas import AtRiskOrder
from app.modules.risks.service import (
    DATA_DATE,
    RULES,
    SELLER_MIN_ORDERS,
    ROUTE_MIN_DELIVERIES,
    History,
    OrderFacts,
    RiskDataUnavailable,
    order_facts,
    review_candidates,
    score_orders,
)

NOT_AVAILABLE = "Not available"  # intent §11, OV-04 BR30
NO_PAST_REVIEWS = "No past reviews"  # intent §11, AC-94

# OV-02 stage names (apps/web/src/features/orders/api.ts), judged on the dates recorded by D.
STAGE_LABELS = {
    "awaiting_approval": "Awaiting approval",
    "with_seller": "With seller",
    "with_carrier": "With carrier",
}


@dataclass(frozen=True)
class Figure:
    key: str
    label: str
    value: Any  # int, float, str, list of rules, or None
    display: str


@dataclass(frozen=True)
class Subject:
    """The order being investigated: as listed, with the facts and history it was scored on."""

    order: AtRiskOrder
    matched: frozenset[str]
    facts: OrderFacts
    history: History


def load_subject(db: sqlite3.Connection, order_id: str, as_of: date = DATA_DATE) -> Subject | None:
    """The at-risk order on `as_of`, or None when it is unknown or not at risk."""
    scored = next((s for s in score_orders(db, as_of).at_risk if s.order.order_id == order_id), None)
    if scored is None:
        return None
    facts, history = order_facts(db, order_id, as_of)
    if facts is None:
        return None
    return Subject(scored.order, scored.matched, facts, history)


# --- display rules (spec §6.1) -------------------------------------------------------------


def _whole(value: int | None) -> str:
    return NOT_AVAILABLE if value is None else str(value)


def _exact(value: float | Fraction) -> Fraction:
    """The ratio a float stands for (counts are far below a million), so that rounding
    agrees with the exact counts as in DR-04's reasons: 7 of 40 is 17.5%, which rounds to 18%,
    although the float 0.175 is slightly below it."""
    return value if isinstance(value, Fraction) else Fraction(value).limit_denominator(1_000_000)


def _share(value: float | None) -> str:
    return NOT_AVAILABLE if value is None else f"{half_up(_exact(value) * 100)}%"


def _one_decimal(value: float | Fraction | None) -> float | None:
    return None if value is None else half_up(_exact(value) * 10) / 10


def _average(value: float | None) -> str:
    return NOT_AVAILABLE if value is None else f"{value:.1f}"


def _text(value: str | None) -> str:
    return NOT_AVAILABLE if value is None else value


def _date(value: date | None) -> tuple[str | None, str]:
    return (None, NOT_AVAILABLE) if value is None else (value.isoformat(), value.isoformat())


# --- the four lookups (spec §6.5) ------------------------------------------------------------


def _stage(facts: OrderFacts) -> str:
    if facts.carrier_day is not None:
        return "with_carrier"
    if facts.approved_day is not None:
        return "with_seller"
    return "awaiting_approval"


def get_order_risk(db: sqlite3.Connection, subject: Subject) -> list[Figure]:
    order, facts, as_of = subject.order, subject.facts, subject.history.as_of
    stage = _stage(facts)
    rules = [
        {"code": code, "name": name, "severity": severity}
        for code, (name, severity) in RULES.items()
        if code in subject.matched
    ]
    in_transit = (as_of - facts.carrier_day).days if facts.carrier_day is not None else None
    past_deadline = None
    if facts.carrier_day is None:
        limits = [item.limit_day for item in facts.items if item.limit_day is not None]
        if limits and min(limits) < as_of:
            past_deadline = (as_of - min(limits)).days
    approval_end = facts.approved_day if facts.approved_day is not None else as_of
    seller_state = facts.main_seller.state if facts.main_seller is not None else None
    purchase_value, purchase_display = _date(facts.purchase_day)
    promised_value, promised_display = _date(facts.promised_day)
    return [
        Figure("order.level", "Risk level", order.level, order.level),
        Figure("order.score", "Risk score", order.score, _whole(order.score)),
        Figure("order.stage", "Stage", stage, STAGE_LABELS[stage]),
        Figure(
            "order.matched_rules",
            "Matched rules",
            rules,
            ", ".join(f"{rule['name']} ({rule['severity']})" for rule in rules) or NOT_AVAILABLE,
        ),
        Figure("order.purchase_date", "Purchase date", purchase_value, purchase_display),
        Figure("order.promised_date", "Promised delivery date", promised_value, promised_display),
        Figure("order.days_left", "Days left", order.days_left, _whole(order.days_left)),
        Figure(
            "order.days_since_purchase",
            "Days since purchase",
            (as_of - facts.purchase_day).days,
            _whole((as_of - facts.purchase_day).days),
        ),
        Figure(
            "order.approval_days",
            "Days to payment approval",
            (approval_end - facts.purchase_day).days,
            _whole((approval_end - facts.purchase_day).days),
        ),
        Figure("order.days_in_transit", "Days in transit", in_transit, _whole(in_transit)),
        Figure(
            "order.days_past_handover_deadline",
            "Days past the handover deadline",
            past_deadline,
            _whole(past_deadline),
        ),
        Figure("order.customer_state", "Customer state", facts.customer_state, _text(facts.customer_state)),
        Figure("order.seller_state", "Seller state", seller_state, _text(seller_state)),
    ]


def get_seller_history(db: sqlite3.Connection, subject: Subject) -> list[Figure]:
    """RK6's counts: the 180 days up to D; the share only from 20 orders (OV-04 BR25)."""
    seller = subject.facts.main_seller
    if seller is None:
        handed_over = late = share = None
    else:
        handed_over, late = subject.history.sellers.get(seller.seller_id, (0, 0))
        exact = Fraction(late, handed_over) if handed_over >= SELLER_MIN_ORDERS else None
        share = float(exact) if exact is not None else None
    return [
        Figure("seller.recent_orders", "Seller's orders handed over (180 days)", handed_over, _whole(handed_over)),
        Figure("seller.late_handovers", "Seller's orders handed over late (180 days)", late, _whole(late)),
        Figure("seller.late_handover_share", "Seller's late handovers (180 days)", share, _share(share)),
    ]


def get_route_stats(db: sqlite3.Connection, subject: Subject) -> list[Figure]:
    """The route seller state → customer state; averages only from 30 deliveries (RK1, RK3, RK7)."""
    facts, history = subject.facts, subject.history
    deliveries = average = late_share = None
    if facts.main_seller is not None and facts.customer_state is not None:
        stats = history.routes.get((facts.main_seller.state, facts.customer_state))
        deliveries = stats.deliveries if stats is not None else 0
        if stats is not None and stats.deliveries >= ROUTE_MIN_DELIVERIES:
            average = _one_decimal(stats.avg_transit_days)
            late_share = stats.late_share
    overall = history.overall_late_share
    return [
        Figure("route.past_deliveries", "Past deliveries on this route", deliveries, _whole(deliveries)),
        Figure("route.average_transit_days", "Usual days in transit on this route", average, _average(average)),
        Figure("route.late_share", "Late deliveries on this route", late_share, _share(late_share)),
        Figure("route.overall_late_share", "Late deliveries overall", overall, _share(overall)),
    ]


# Distinct reviews of orders holding the seller's items, answered on or before D, never a
# review of the order itself (DR-06 BR62, v0.5); each counted once, with the score of its
# earliest answer. Parameters: seller ID, D, order ID, D.
_REVIEW_SCORES_SQL = """
WITH members AS (
  SELECT DISTINCT r.review_id
    FROM olist_order_items i
    JOIN olist_order_reviews r ON r.order_id = i.order_id
   WHERE i.seller_id = ?
     AND r.review_id IS NOT NULL
     AND substr(r.review_answer_timestamp, 1, 10) <= ?
     AND r.review_id NOT IN (SELECT review_id FROM olist_order_reviews
                              WHERE order_id = ? AND review_id IS NOT NULL))
SELECT review_score
  FROM (SELECT r.review_score,
               ROW_NUMBER() OVER (PARTITION BY r.review_id
                                  ORDER BY r.review_answer_timestamp, r.order_id) AS n
          FROM olist_order_reviews r
         WHERE r.review_id IN (SELECT review_id FROM members)
           AND substr(r.review_answer_timestamp, 1, 10) <= ?)
 WHERE n = 1
"""


def review_scores(
    db: sqlite3.Connection, order_id: str, seller_id: str, as_of: date = DATA_DATE
) -> list[int]:
    """The scores of the seller's past reviews; a review without a numeric score is not counted."""
    day = as_of.isoformat()
    try:
        rows = db.execute(_REVIEW_SCORES_SQL, (seller_id, day, order_id, day)).fetchall()
    except sqlite3.Error as exc:
        raise RiskDataUnavailable() from exc
    scores = []
    for (value,) in rows:
        try:
            scores.append(int(value))
        except (TypeError, ValueError):
            continue
    return scores


def get_review_scores(db: sqlite3.Connection, subject: Subject) -> list[Figure]:
    seller = subject.facts.main_seller
    if seller is None:
        count = average = None
        count_display = NOT_AVAILABLE
    else:
        scores = review_scores(db, subject.order.order_id, seller.seller_id, subject.history.as_of)
        count = len(scores)
        average = _one_decimal(Fraction(sum(scores), count)) if scores else None
        count_display = NO_PAST_REVIEWS if count == 0 else str(count)
    return [
        Figure("reviews.past_reviews", "Past reviews of this seller", count, count_display),
        Figure("reviews.average_score", "Average review score of this seller", average, _average(average)),
    ]


LOOKUPS: dict[str, Callable[[sqlite3.Connection, Subject], list[Figure]]] = {
    "get_order_risk": get_order_risk,
    "get_seller_history": get_seller_history,
    "get_route_stats": get_route_stats,
    "get_review_scores": get_review_scores,
}


# --- v0.10: the complaint lookup's candidates and figure (spec §6.4, §6.5, §7 step 3a) ------------

COMPLAINT_LOOKUP = "get_delivery_complaints"  # the fifth lookup; its search is in complaints.py
COMPLAINT_SCORES = frozenset({1, 2, 3})  # spec §13 OQ-23: only low scores are candidates


@dataclass(frozen=True)
class ComplaintCandidate:
    """One of the seller's past low-score reviews, with its comment as it may be used."""

    review_id: str
    score: int
    answered_on: date
    comment: str  # screened with DR-06's screen() (BR73)


def complaint_candidates(db: sqlite3.Connection, subject: Subject) -> list[ComplaintCandidate] | None:
    """The seller's past reviews scored 1–3 whose comment screening keeps (BR93).

    The seller list of DR-06's `review_candidates`: answered on or before `D`, never a review
    of this order, each review once with its earliest answer. None when the order has no main
    seller, so the figure reads "Not available" rather than "No past reviews".
    """
    seller = subject.facts.main_seller
    if seller is None:
        return None
    rows, _ = review_candidates(
        db, subject.order.order_id, seller.seller_id, None, subject.history.as_of
    )
    kept = []
    for row in rows:
        if row.score not in COMPLAINT_SCORES:
            continue
        comment = screen(row.text)
        if comment is not None:
            kept.append(ComplaintCandidate(row.review_id, row.score, row.answered_on, comment))
    return kept


def complaints_figure(found: int | None, *, candidates: int) -> Figure:
    """`complaints.found`: None reads "Not available"; 0 with no candidates "No past reviews" (BR96)."""
    if found is None:
        display = NOT_AVAILABLE
    elif found == 0 and candidates == 0:
        display = NO_PAST_REVIEWS
    else:
        display = str(found)
    return Figure("complaints.found", "Past reviews about delivery problems", found, display)
