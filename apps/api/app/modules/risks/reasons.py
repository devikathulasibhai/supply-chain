"""DR-04 (#56): plain-language reasons for matched risk rules.

Spec tasks/work/OV-04/DR-04/spec.md §7. One fixed sentence per rule, filled with the order's
own facts as of D, built from the same inputs, helpers and thresholds as the rule in
`service.py`, so a reason cannot disagree with the rule that matched. No AI (intent BR43).
"""

import math
from collections.abc import Callable
from datetime import timedelta
from fractions import Fraction

from app.modules.risks import service
from app.modules.risks.schemas import Reason, RuleResult
from app.modules.risks.service import History, OrderFacts

Facts = dict[str, bool | int | float | str]


# --- numbers and plurals (spec §7.2) ---------------------------------------------------------


def half_up(value: float | Fraction | int) -> int:
    """Nearest whole number, halves up (2.5 → 3). Python's round() would round half to even."""
    return math.floor(Fraction(value) + Fraction(1, 2))


def kilograms(grams: int) -> float:
    """Grams to kilograms with one decimal place, halves up from whole grams (10,050 g → 10.1)."""
    return half_up(Fraction(grams, 100)) / 10


def days(n: int) -> str:
    """"1 day", "2 days" (intent BR41, AC-49)."""
    return f"{n} {'day' if n == 1 else 'days'}"


# --- sentences (spec §7.1) ---------------------------------------------------------------------


def _route_stats(order: OrderFacts, history: History) -> service.RouteStats:
    stats, missing = service._route(order, history)
    if stats is None:
        raise ValueError(f"matched rule without route stats: {missing}")
    return stats


def _in_transit(order: OrderFacts, history: History) -> int:
    return (history.as_of - order.carrier_day).days if order.carrier_day else 0


def rk1(order: OrderFacts, history: History) -> tuple[str, Facts]:
    stats = _route_stats(order, history)
    needed = math.ceil(stats.avg_transit_days - _in_transit(order, history))
    left = service.days_left(order, history)
    more = f"Needs about {needed} more {'day' if needed == 1 else 'days'}"
    if left == 0:
        text = f"{more}, but it is due today."
    elif left == 1:
        text = f"{more}, but only 1 is left."
    else:
        text = f"{more}, but only {left} are left."
    return text, {"days_needed": needed, "days_left": left}


def rk2(order: OrderFacts, history: History) -> tuple[str, Facts]:
    limits = [item.limit_day for item in order.items if item.limit_day is not None]
    past = (history.as_of - min(limits)).days
    return f"Seller is {days(past)} past the handover deadline.", {"days_past_deadline": past}


def rk3(order: OrderFacts, history: History) -> tuple[str, Facts]:
    stats = _route_stats(order, history)
    in_transit = _in_transit(order, history)
    usual = half_up(stats.avg_transit_days)
    return (
        f"In transit for {days(in_transit)}. This route usually takes {usual}.",
        {"days_in_transit": in_transit, "usual_transit_days": usual},
    )


def rk4(order: OrderFacts, history: History) -> tuple[str, Facts]:
    left = service.days_left(order, history)
    text = "Promised today." if left == 0 else f"Promised in {days(left)}."
    return text, {"days_left": left}


def rk5(order: OrderFacts, history: History) -> tuple[str, Facts]:
    waiting = order.approved_day is None
    end = history.as_of if waiting else order.approved_day
    n = (end - order.purchase_day).days
    if waiting:
        text = f"Payment has been waiting for approval for {days(n)}."
    else:
        text = f"Payment took {days(n)} to be approved."
    return text, {"approval_days": n, "waiting": waiting}


def rk6(order: OrderFacts, history: History) -> tuple[str, Facts]:
    handed_over, late = history.sellers[order.main_seller.seller_id]
    percent = half_up(Fraction(100 * late, handed_over))
    return (
        f"This seller handed over {percent}% of recent orders late.",
        {"late_handover_percent": percent},
    )


def rk7(order: OrderFacts, history: History) -> tuple[str, Facts]:
    seller_state, customer_state = order.main_seller.state, order.customer_state
    return (
        f"Orders from {seller_state} to {customer_state} are often late.",
        {"seller_state": seller_state, "customer_state": customer_state},
    )


def rk8(order: OrderFacts, history: History) -> tuple[str, Facts]:
    # The rule stops at the first item that matches; the reason needs both tests (spec §7.1).
    weights: list[int] = []
    slow = False
    for item in order.items:
        product = history.products.get(item.product_id)
        if product is None:
            continue
        if product.weight_g is not None:
            weights.append(product.weight_g)
        stats = history.categories.get(product.category) if product.category else None
        if (
            stats is not None
            and stats[0] >= service.CATEGORY_MIN_ORDERS
            and history.overall_late_share is not None
            and service._at_least(stats[1], service.CATEGORY_LATE_FACTOR * history.overall_late_share)
        ):
            slow = True
    heavy = any(weight > service.HEAVY_GRAMS for weight in weights)
    facts: Facts = {"slow_category": slow}
    if heavy:
        kg = kilograms(max(weights))
        facts["heaviest_item_kg"] = kg
        weighs = f"an item in this order weighs {kg:.1f} kg."
    if slow and heavy:
        text = f"This product category is often delivered late, and {weighs}"
    elif slow:
        text = "This product category is often delivered late."
    elif heavy:
        text = weighs[0].upper() + weighs[1:]
    else:
        raise ValueError("RK8 matched without a slow category or a heavy item")
    return text, facts


def rk9(order: OrderFacts, history: History) -> tuple[str, Facts]:
    day = order.purchase_day
    recent = sum(history.daily.get(day - timedelta(days=i), 0) for i in range(service.BUSY_RECENT_DAYS))
    prior = sum(
        history.daily.get(day - timedelta(days=i), 0)
        for i in range(service.BUSY_RECENT_DAYS, service.BUSY_RECENT_DAYS + service.BUSY_PRIOR_DAYS)
    )
    ratio = Fraction(recent * service.BUSY_PRIOR_DAYS, prior * service.BUSY_RECENT_DAYS)
    percent = half_up(100 * (ratio - 1))
    return (
        f"Order volume was {percent}% higher than usual when this order was placed.",
        {"volume_increase_percent": percent},
    )


SENTENCES: dict[str, Callable[[OrderFacts, History], tuple[str, Facts]]] = {
    "RK1": rk1, "RK2": rk2, "RK3": rk3, "RK4": rk4, "RK5": rk5,
    "RK6": rk6, "RK7": rk7, "RK8": rk8, "RK9": rk9,
}


# --- reasons for one order (spec §7 steps 1–3) ---------------------------------------------------


def _order_key(reason: Reason) -> tuple[int, int]:
    """BR40: severity High first, then rule number, RK1 first."""
    return (-service.SEVERITY[reason.severity], int(reason.rule[2:]))


def build_reasons(order: OrderFacts, history: History, rules: list[RuleResult]) -> list[Reason]:
    """One reason per matched rule, none for any other (BR38, BR42), sorted by BR40.

    A matched rule whose figures cannot be computed is a programming error: it answers 503
    RISK_DATA_UNAVAILABLE and nothing is cached (spec §7, §8).
    """
    reasons = []
    try:
        for result in rules:
            if result.status != "matched":
                continue
            text, facts = SENTENCES[result.rule](order, history)
            severity = service.RULES[result.rule][1]
            reasons.append(Reason(rule=result.rule, severity=severity, text=text, facts=facts))
    except (ArithmeticError, AttributeError, KeyError, TypeError, ValueError) as exc:
        raise service.RiskDataUnavailable() from exc
    return sorted(reasons, key=_order_key)
