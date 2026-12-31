"""At-risk orders as of a fixed data date (spec tasks/work/OV-04/OV-04/spec.md §7).

SQL fetches the facts recorded on or before the data date `D`; plain Python applies the
nine rules RK1–RK9 (intent BR25), then the level, score and ranking. Read-only: nothing
here writes to the database. Scoring is cached per database file and `D` (spec §7 step 7).
"""

import math
import os
import sqlite3
import threading
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date, timedelta

from app.modules.risks.schemas import (
    AtRiskOrder,
    AtRiskOrders,
    FilterOption,
    FilterOptions,
    LevelCount,
    RiskCount,
    RiskOption,
    RiskSummary,
    RuleResult,
    Seller,
)

# Intent BR21, §14 OQ-01 and OQ-20: one fixed data date. No request can change it.
# 30 June 2018 in the Kaggle source, moved with the data by app.db.date_shift (+8 years).
DATA_DATE = date(2026, 6, 30)
CANCELLED_STATUSES = ("canceled", "unavailable")  # OV-02 BR8 (v0.5)
PAGE_SIZE = 50  # spec §6.1, §13 OQ-04

SEVERITY = {"High": 3, "Medium": 2, "Low": 1}  # intent BR27
LEVEL_ORDER = ("High", "Medium", "Low")  # intent BR28

# Intent BR25 and spec §7.1: every threshold in one place.
ROUTE_MIN_DELIVERIES = 30  # RK1, RK3, RK7
STUCK_FACTOR = 1.5  # RK3
NEAR_DAYS = 3  # RK4: 0 to 3 days left
APPROVAL_DAYS = 2  # RK5: more than 2 days
SELLER_WINDOW_DAYS = 180  # RK6
SELLER_MIN_ORDERS = 20  # RK6
SELLER_LATE_SHARE = 0.20  # RK6: 20% or more
ROUTE_LATE_FACTOR = 1.5  # RK7
CATEGORY_MIN_ORDERS = 50  # RK8
CATEGORY_LATE_FACTOR = 1.5  # RK8
HEAVY_GRAMS = 10_000  # RK8: more than 10 kg
BUSY_RECENT_DAYS = 7  # RK9
BUSY_PRIOR_DAYS = 28  # RK9
BUSY_FACTOR = 1.5  # RK9

# Rule code → (name from intent BR25, severity).
RULES: dict[str, tuple[str, str]] = {
    "RK1": ("Not enough travel time", "High"),
    "RK2": ("Handover deadline missed", "High"),
    "RK3": ("Stuck in transit", "High"),
    "RK4": ("Promised date near", "Medium"),
    "RK5": ("Payment approved late", "Medium"),
    "RK6": ("Seller often ships late", "Medium"),
    "RK7": ("Long distance", "Medium"),
    "RK8": ("Slow category or heavy item", "Low"),
    "RK9": ("Busy period", "Low"),
}

# "Not available: <the missing information>" (intent §11), per spec §7.1.
NO_ITEMS = "no items on the order"
NO_DESTINATION = "no destination state"
FEW_ROUTE_DELIVERIES = "fewer than 30 past deliveries on this route"
FEW_SELLER_ORDERS = "fewer than 20 recent orders from this seller"
NO_CATEGORY = "no product category with enough past orders"
NO_PRIOR_ORDERS = "no orders in the 4 weeks before purchase"

REQUIRED_TABLES = (
    "olist_orders",
    "olist_order_items",
    "olist_customers",
    "olist_sellers",
    "olist_products",
    "olist_product_category_name_translation",
)


class RiskDataUnavailable(Exception):
    """The order data cannot be read (spec §8)."""

    code = "RISK_DATA_UNAVAILABLE"
    message = "At-risk orders are not available right now."  # intent §11

    def __init__(self) -> None:
        super().__init__(self.message)


# --- facts -------------------------------------------------------------------------------


@dataclass(frozen=True)
class Item:
    seller_id: str
    price: float
    limit_day: date | None
    product_id: str | None


@dataclass(frozen=True)
class Product:
    category: str | None  # the name as stored (English since the data was translated)
    display: str | None  # English where translated (intent §14 OQ-21), else the stored name
    weight_g: int | None


@dataclass(frozen=True)
class MainSeller:
    seller_id: str
    state: str | None
    other_sellers: int


@dataclass(frozen=True)
class OrderFacts:
    """An eligible order as recorded on `D` (spec §7 step 2). Dates after `D` are None."""

    order_id: str
    purchase_day: date
    approved_day: date | None
    carrier_day: date | None
    promised_day: date
    customer_state: str | None
    items: tuple[Item, ...]
    main_seller: MainSeller | None


@dataclass(frozen=True)
class RouteStats:
    deliveries: int
    avg_transit_days: float
    late_share: float


@dataclass(frozen=True)
class History:
    """What the rules compare against, all recorded on or before `D` (spec §7 step 3)."""

    as_of: date
    routes: dict[tuple[str | None, str | None], RouteStats]
    overall_late_share: float | None
    categories: dict[str, tuple[int, float]]  # category → (delivered orders, late share)
    sellers: dict[str, tuple[int, int]]  # seller → (orders handed over, handed over late)
    daily: dict[date, int]  # orders placed per purchase day
    products: dict[str, Product]


def _day(value: str | None) -> date | None:
    return date.fromisoformat(value[:10]) if value else None


def _recorded(value: str | None, as_of: date) -> date | None:
    """A date counts as recorded on `D` only when its calendar day is on or before `D` (BR29)."""
    day = _day(value)
    return day if day is not None and day <= as_of else None


def _next_day(as_of: date) -> str:
    """Exclusive text bound for a timestamp on or before `as_of`; uses the purchase-time index."""
    return (as_of + timedelta(days=1)).isoformat()


def main_seller(items: Iterable[Item], seller_states: dict[str, str | None]) -> MainSeller | None:
    """Intent BR37: most items, then the higher item value, then the lower seller ID."""
    counts: Counter[str] = Counter()
    values: defaultdict[str, float] = defaultdict(float)
    for item in items:
        counts[item.seller_id] += 1
        values[item.seller_id] += item.price or 0.0
    if not counts:
        return None
    chosen = min(counts, key=lambda seller: (-counts[seller], -values[seller], seller))
    return MainSeller(chosen, seller_states.get(chosen), len(counts) - 1)


_ELIGIBLE_SQL = """
SELECT o.order_id,
       o.order_purchase_timestamp,
       o.order_approved_at,
       o.order_delivered_carrier_date,
       o.order_estimated_delivery_date,
       c.customer_state
  FROM olist_orders o
  LEFT JOIN olist_customers c ON c.customer_id = o.customer_id
 WHERE o.order_purchase_timestamp < ?
   AND o.order_status NOT IN (?, ?)
   AND (o.order_delivered_customer_date IS NULL
        OR substr(o.order_delivered_customer_date, 1, 10) > ?)
   AND substr(o.order_estimated_delivery_date, 1, 10) >= ?
"""

_ITEMS_SQL = """
SELECT i.order_id, i.seller_id, i.price, i.shipping_limit_date, i.product_id
  FROM olist_order_items i
  JOIN olist_orders o ON o.order_id = i.order_id
 WHERE o.order_purchase_timestamp < ?
"""

_PRODUCTS_SQL = """
SELECT p.product_id, p.product_category_name, t.product_category_name_english, p.product_weight_g
  FROM olist_products p
  LEFT JOIN olist_product_category_name_translation t
    ON t.product_category_name = p.product_category_name
"""

_SELLERS_SQL = "SELECT seller_id, seller_state FROM olist_sellers"

# Orders delivered on or before D (OV-03 BR13: not Cancelled, with a delivery date).
_DELIVERED_SQL = """
SELECT o.order_id,
       o.order_delivered_carrier_date,
       o.order_delivered_customer_date,
       o.order_estimated_delivery_date,
       c.customer_state
  FROM olist_orders o
  LEFT JOIN olist_customers c ON c.customer_id = o.customer_id
 WHERE o.order_purchase_timestamp < ?
   AND o.order_status NOT IN (?, ?)
   AND o.order_delivered_customer_date IS NOT NULL
   AND substr(o.order_delivered_customer_date, 1, 10) <= ?
"""

# Orders bought in the 180 days up to D and handed to the carrier by D (RK6).
_HANDOVER_SQL = """
SELECT o.order_id, o.order_delivered_carrier_date
  FROM olist_orders o
 WHERE o.order_purchase_timestamp >= ?
   AND o.order_purchase_timestamp < ?
   AND o.order_status NOT IN (?, ?)
   AND o.order_delivered_carrier_date IS NOT NULL
   AND substr(o.order_delivered_carrier_date, 1, 10) <= ?
"""

_DAILY_SQL = """
SELECT substr(order_purchase_timestamp, 1, 10) AS day, COUNT(*) AS orders
  FROM olist_orders
 WHERE order_purchase_timestamp < ?
 GROUP BY day
"""


def _check_tables(db: sqlite3.Connection) -> None:
    present = {
        row[0]
        for row in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
    }
    if any(name not in present for name in REQUIRED_TABLES):
        raise RiskDataUnavailable()
    if db.execute("SELECT 1 FROM olist_orders LIMIT 1").fetchone() is None:
        raise RiskDataUnavailable()


def load_facts(db: sqlite3.Connection, as_of: date) -> tuple[list[OrderFacts], History]:
    """Spec §7 steps 1–3: eligible orders and their history, as recorded on `as_of`."""
    _check_tables(db)
    next_day = _next_day(as_of)
    day = as_of.isoformat()

    products = {
        row[0]: Product(row[1], row[2] or row[1], row[3])
        for row in db.execute(_PRODUCTS_SQL).fetchall()
    }
    seller_states = {row[0]: row[1] for row in db.execute(_SELLERS_SQL).fetchall()}
    items_by_order: defaultdict[str, list[Item]] = defaultdict(list)
    for row in db.execute(_ITEMS_SQL, (next_day,)).fetchall():
        items_by_order[row[0]].append(Item(row[1], row[2] or 0.0, _day(row[3]), row[4]))

    # Step 2 (BR22, BR23): eligible on D.
    eligible: list[OrderFacts] = []
    for row in db.execute(_ELIGIBLE_SQL, (next_day, *CANCELLED_STATUSES, day, day)).fetchall():
        items = tuple(items_by_order.get(row[0], ()))
        eligible.append(
            OrderFacts(
                order_id=row[0],
                purchase_day=_day(row[1]),
                approved_day=_recorded(row[2], as_of),
                carrier_day=_recorded(row[3], as_of),
                promised_day=_day(row[4]),
                customer_state=row[5],
                items=items,
                main_seller=main_seller(items, seller_states),
            )
        )

    # Step 3: routes, overall and categories from deliveries recorded by D.
    route_rows: defaultdict[tuple[str | None, str | None], list[tuple[int, bool]]] = defaultdict(list)
    category_rows: defaultdict[str, list[bool]] = defaultdict(list)
    delivered = late = 0
    for row in db.execute(_DELIVERED_SQL, (next_day, *CANCELLED_STATUSES, day)).fetchall():
        delivered_day, promised_day = _day(row[2]), _day(row[3])
        is_late = promised_day is not None and delivered_day > promised_day  # OV-03 BR14 (v0.5)
        delivered += 1
        late += is_late
        items = items_by_order.get(row[0], ())
        seller = main_seller(items, seller_states)
        carrier_day = _recorded(row[1], as_of)
        if seller is not None and carrier_day is not None:
            route_rows[(seller.state, row[4])].append(((delivered_day - carrier_day).days, is_late))
        for category in {products[i.product_id].category for i in items if i.product_id in products}:
            if category:
                category_rows[category].append(is_late)

    routes = {
        route: RouteStats(
            deliveries=len(rows),
            avg_transit_days=sum(transit for transit, _ in rows) / len(rows),
            late_share=sum(is_late for _, is_late in rows) / len(rows),
        )
        for route, rows in route_rows.items()
    }
    categories = {name: (len(rows), sum(rows) / len(rows)) for name, rows in category_rows.items()}

    # RK6: handovers in the 180 days up to D, judged per seller with items in the order.
    window_start = (as_of - timedelta(days=SELLER_WINDOW_DAYS - 1)).isoformat()
    sellers: defaultdict[str, list[int]] = defaultdict(lambda: [0, 0])
    for row in db.execute(_HANDOVER_SQL, (window_start, next_day, *CANCELLED_STATUSES, day)).fetchall():
        carrier_day = _day(row[1])
        limits: defaultdict[str, list[date]] = defaultdict(list)
        for item in items_by_order.get(row[0], ()):
            if item.limit_day is not None:
                limits[item.seller_id].append(item.limit_day)
        for seller_id, seller_limits in limits.items():
            sellers[seller_id][0] += 1
            sellers[seller_id][1] += carrier_day > min(seller_limits)

    daily = {
        date.fromisoformat(row[0]): row[1] for row in db.execute(_DAILY_SQL, (next_day,)).fetchall()
    }

    history = History(
        as_of=as_of,
        routes=routes,
        overall_late_share=late / delivered if delivered else None,
        categories=categories,
        sellers={seller: (counts[0], counts[1]) for seller, counts in sellers.items()},
        daily=daily,
        products=products,
    )
    return eligible, history


# --- rules (spec §7.1) ---------------------------------------------------------------------


def _at_least(value: float, threshold: float) -> bool:
    """value ≥ threshold, so that an exact edge such as 15% against 1.5 × 10% counts (BR25)."""
    return value >= threshold or math.isclose(value, threshold, rel_tol=1e-9)


def _matched() -> tuple[str, None]:
    return "matched", None


def _not_matched() -> tuple[str, None]:
    return "not_matched", None


def _not_available(missing: str) -> tuple[str, str]:
    return "not_available", missing


def days_left(order: OrderFacts, history: History) -> int:
    return (order.promised_day - history.as_of).days


def _route(order: OrderFacts, history: History) -> tuple[RouteStats | None, str | None]:
    """The order's route stats when assessable, else the missing information."""
    if order.main_seller is None:
        return None, NO_ITEMS
    if order.customer_state is None:
        return None, NO_DESTINATION
    stats = history.routes.get((order.main_seller.state, order.customer_state))
    if stats is None or stats.deliveries < ROUTE_MIN_DELIVERIES:
        return None, FEW_ROUTE_DELIVERIES
    return stats, None


def rk1(order: OrderFacts, history: History):
    """Not enough travel time: route average − days in transit > days left."""
    stats, missing = _route(order, history)
    if stats is None:
        return _not_available(missing)
    in_transit = (history.as_of - order.carrier_day).days if order.carrier_day else 0
    if stats.avg_transit_days - in_transit > days_left(order, history):
        return _matched()
    return _not_matched()


def rk2(order: OrderFacts, history: History):
    """Handover deadline missed: not handed over, and the earliest deadline is before D."""
    if not order.items:
        return _not_available(NO_ITEMS)
    if order.carrier_day is not None:
        return _not_matched()
    limits = [item.limit_day for item in order.items if item.limit_day is not None]
    if limits and min(limits) < history.as_of:
        return _matched()
    return _not_matched()


def rk3(order: OrderFacts, history: History):
    """Stuck in transit: handed over, and in transit over 1.5 × the route average."""
    if order.carrier_day is None:
        return _not_matched()
    stats, missing = _route(order, history)
    if stats is None:
        return _not_available(missing)
    if (history.as_of - order.carrier_day).days > STUCK_FACTOR * stats.avg_transit_days:
        return _matched()
    return _not_matched()


def rk4(order: OrderFacts, history: History):
    """Promised date near: 0 to 3 days left."""
    if 0 <= days_left(order, history) <= NEAR_DAYS:
        return _matched()
    return _not_matched()


def rk5(order: OrderFacts, history: History):
    """Payment approved late: not handed over, and approval took or has been pending > 2 days."""
    if order.carrier_day is not None:
        return _not_matched()
    end = order.approved_day if order.approved_day is not None else history.as_of
    if (end - order.purchase_day).days > APPROVAL_DAYS:
        return _matched()
    return _not_matched()


def rk6(order: OrderFacts, history: History):
    """Seller often ships late: the main seller's late-handover share is 20% or more."""
    if order.main_seller is None:
        return _not_available(NO_ITEMS)
    handed_over, late = history.sellers.get(order.main_seller.seller_id, (0, 0))
    if handed_over < SELLER_MIN_ORDERS:
        return _not_available(FEW_SELLER_ORDERS)
    if _at_least(late / handed_over, SELLER_LATE_SHARE):
        return _matched()
    return _not_matched()


def rk7(order: OrderFacts, history: History):
    """Long distance: different states, and the route's late share is 1.5 × the overall."""
    if order.main_seller is None:
        return _not_available(NO_ITEMS)
    if order.customer_state is None:
        return _not_available(NO_DESTINATION)
    if order.main_seller.state == order.customer_state:
        return _not_matched()
    stats, missing = _route(order, history)
    if stats is None or history.overall_late_share is None:
        return _not_available(missing or FEW_ROUTE_DELIVERIES)
    if _at_least(stats.late_share, ROUTE_LATE_FACTOR * history.overall_late_share):
        return _matched()
    return _not_matched()


def rk8(order: OrderFacts, history: History):
    """Slow category or heavy item: an item over 10 kg, or a category late 1.5 × the overall."""
    assessable = False
    for item in order.items:
        product = history.products.get(item.product_id)
        if product is None:
            continue
        if product.weight_g is not None and product.weight_g > HEAVY_GRAMS:
            return _matched()
        stats = history.categories.get(product.category) if product.category else None
        if stats is not None and stats[0] >= CATEGORY_MIN_ORDERS and history.overall_late_share is not None:
            assessable = True
            if _at_least(stats[1], CATEGORY_LATE_FACTOR * history.overall_late_share):
                return _matched()
    # Spec §7.1: with no heavy item, the rule needs at least one assessable category.
    if not assessable:
        return _not_available(NO_CATEGORY)
    return _not_matched()


def rk9(order: OrderFacts, history: History):
    """Busy period: orders per day over the 7 days up to the purchase day ≥ 1.5 × the 28 before."""
    day = order.purchase_day
    recent = sum(history.daily.get(day - timedelta(days=i), 0) for i in range(BUSY_RECENT_DAYS))
    prior = sum(
        history.daily.get(day - timedelta(days=i), 0)
        for i in range(BUSY_RECENT_DAYS, BUSY_RECENT_DAYS + BUSY_PRIOR_DAYS)
    )
    if prior == 0:
        return _not_available(NO_PRIOR_ORDERS)
    if _at_least(recent / BUSY_RECENT_DAYS, BUSY_FACTOR * (prior / BUSY_PRIOR_DAYS)):
        return _matched()
    return _not_matched()


RULE_FUNCTIONS: dict[str, Callable[[OrderFacts, History], tuple[str, str | None]]] = {
    "RK1": rk1, "RK2": rk2, "RK3": rk3, "RK4": rk4, "RK5": rk5,
    "RK6": rk6, "RK7": rk7, "RK8": rk8, "RK9": rk9,
}


def evaluate_rules(order: OrderFacts, history: History) -> list[RuleResult]:
    """Spec §7 step 4: all nine rules, in RK order. One rule's gap never stops the others (BR30)."""
    results = []
    for code, rule in RULE_FUNCTIONS.items():
        status, missing = rule(order, history)
        results.append(RuleResult(rule=code, status=status, missing=missing))
    return results


# --- scoring (spec §7 steps 5–6) -------------------------------------------------------------


@dataclass(frozen=True)
class Scored:
    order: AtRiskOrder
    matched: frozenset[str]


@dataclass(frozen=True)
class Scoring:
    as_of: date
    eligible_orders: int
    at_risk: tuple[Scored, ...]  # ranked (BR28)


def level_and_score(rules: Iterable[RuleResult]) -> tuple[str, int] | None:
    """BR24, BR26, BR27: None when nothing matched; else the highest severity and the sum."""
    severities = [RULES[rule.rule][1] for rule in rules if rule.status == "matched"]
    if not severities:
        return None
    level = max(severities, key=SEVERITY.__getitem__)
    return level, sum(SEVERITY[severity] for severity in severities)


def _rank_key(scored: Scored) -> tuple[int, int, int, str]:
    order = scored.order
    return (LEVEL_ORDER.index(order.level), -order.score, order.days_left, order.order_id)


def score(eligible: list[OrderFacts], history: History) -> Scoring:
    # DR-04: imported here because reasons.py imports this module (DR-04 plan §21 OQ-02).
    from app.modules.risks.reasons import build_reasons

    at_risk = []
    for facts in eligible:
        rules = evaluate_rules(facts, history)
        result = level_and_score(rules)
        if result is None:
            continue
        level, total = result
        seller = facts.main_seller
        categories = sorted(
            {
                history.products[item.product_id].display
                for item in facts.items
                if item.product_id in history.products and history.products[item.product_id].display
            }
        )
        at_risk.append(
            Scored(
                AtRiskOrder(
                    order_id=facts.order_id,
                    level=level,
                    score=total,
                    promised_date=facts.promised_day,
                    days_left=days_left(facts, history),
                    seller=Seller(seller_id=seller.seller_id, state=seller.state) if seller else None,
                    other_sellers=seller.other_sellers if seller else 0,
                    customer_state=facts.customer_state,
                    categories=categories,
                    rules=rules,
                    reasons=build_reasons(facts, history, rules),
                ),
                frozenset(rule.rule for rule in rules if rule.status == "matched"),
            )
        )
    at_risk.sort(key=_rank_key)
    return Scoring(history.as_of, len(eligible), tuple(at_risk))


def compute_scoring(db: sqlite3.Connection, as_of: date) -> Scoring:
    """Steps 1–6 without the cache: used by the evaluation command (spec §7.2)."""
    try:
        eligible, history = load_facts(db, as_of)
    except (sqlite3.Error, ValueError, TypeError) as exc:
        # sqlite3.Error: the data cannot be read. ValueError / TypeError: a value that is not
        # in the shape the importer writes, such as a malformed date. Either way: spec §8, 503.
        raise RiskDataUnavailable() from exc
    return score(eligible, history)


# --- cache (spec §7 step 7, §10) ---------------------------------------------------------------

_cache: dict[tuple, Scoring] = {}
_cache_lock = threading.Lock()


def clear_cache() -> None:
    with _cache_lock:
        _cache.clear()


def _cache_key(db: sqlite3.Connection, as_of: date) -> tuple | None:
    rows = db.execute("PRAGMA database_list").fetchall()
    path = next((row[2] for row in rows if row[1] == "main"), "")
    if not path:
        return None  # an in-memory database: never cached
    stat = os.stat(path)
    return (os.path.abspath(path), stat.st_size, stat.st_mtime_ns, as_of)


def score_orders(db: sqlite3.Connection, as_of: date = DATA_DATE) -> Scoring:
    """The ranked at-risk orders on `as_of`, computed once per database file state."""
    try:
        key = _cache_key(db, as_of)
    except (sqlite3.Error, OSError) as exc:
        raise RiskDataUnavailable() from exc
    if key is None:
        return compute_scoring(db, as_of)
    with _cache_lock:
        cached = _cache.get(key)
        if cached is None:
            cached = compute_scoring(db, as_of)  # failures raise and cache nothing
            _cache.clear()  # keep only the current database state
            _cache[key] = cached
    return cached


# --- DR-07: one order's facts (spec tasks/work/OV-04/DR-07/spec.md §4, §7 step 2) ------------


def _load_checked(db: sqlite3.Connection, as_of: date) -> tuple[list[OrderFacts], History]:
    try:
        return load_facts(db, as_of)
    except (sqlite3.Error, ValueError, TypeError) as exc:
        raise RiskDataUnavailable() from exc  # as compute_scoring (spec §8)


def order_facts(
    db: sqlite3.Connection, order_id: str, as_of: date = DATA_DATE
) -> tuple[OrderFacts | None, History]:
    """One eligible order's facts and the history, from the same load as `score_orders`.

    Kept beside the scoring under the same cache key, so every figure built from them agrees
    with the at-risk list. The order is None when it is not eligible on `as_of`. When the
    scoring is not cached yet, it is computed from this same load and cached too.
    """
    try:
        key = _cache_key(db, as_of)
    except (sqlite3.Error, OSError) as exc:
        raise RiskDataUnavailable() from exc
    if key is None:
        eligible, history = _load_checked(db, as_of)
        return next((f for f in eligible if f.order_id == order_id), None), history
    facts_key = (*key, "facts")
    with _cache_lock:
        cached = _cache.get(facts_key)
        if cached is None:
            eligible, history = _load_checked(db, as_of)  # failures raise and cache nothing
            if key not in _cache:
                scoring = score(eligible, history)
                _cache.clear()  # keep only the current database state
                _cache[key] = scoring
            cached = ({f.order_id: f for f in eligible}, history)
            _cache[facts_key] = cached
    by_id, history = cached
    return by_id.get(order_id), history


# --- filters and paging (spec §6.1, §7 step 8) -------------------------------------------------


@dataclass(frozen=True)
class Filters:
    level: str | None = None
    risk: str | None = None
    category: str | None = None
    seller: str | None = None
    seller_state: str | None = None
    customer_state: str | None = None


def _matches(scored: Scored, filters: Filters) -> bool:
    order = scored.order
    return (
        (filters.level is None or order.level == filters.level)
        and (filters.risk is None or filters.risk in scored.matched)
        and (filters.category is None or filters.category in order.categories)
        and (filters.seller is None or (order.seller is not None and order.seller.seller_id == filters.seller))
        and (filters.seller_state is None or (order.seller is not None and order.seller.state == filters.seller_state))
        and (filters.customer_state is None or order.customer_state == filters.customer_state)
    )


def _options(values: Iterable[str | None], always: Iterable[str] = ()) -> list[FilterOption]:
    counts = Counter(value for value in values if value)
    for value in always:
        counts.setdefault(value, 0)
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [FilterOption(value=value, orders=orders) for value, orders in ranked]


def filter_options(at_risk: tuple[Scored, ...]) -> FilterOptions:
    """Values found among all at-risk orders, whatever filters are set (spec §6.1)."""
    orders = [scored.order for scored in at_risk]
    risk_counts = Counter(rule for scored in at_risk for rule in scored.matched)
    risks = sorted(RULES, key=lambda code: (-risk_counts[code], code))
    return FilterOptions(
        levels=_options((order.level for order in orders), always=LEVEL_ORDER),
        risks=[
            RiskOption(value=code, orders=risk_counts[code], name=RULES[code][0], severity=RULES[code][1])
            for code in risks
        ],
        categories=_options(category for order in orders for category in order.categories),
        sellers=_options(order.seller.seller_id if order.seller else None for order in orders),
        seller_states=_options(order.seller.state if order.seller else None for order in orders),
        customer_states=_options(order.customer_state for order in orders),
    )


def at_risk_orders(db: sqlite3.Connection, filters: Filters, page: int = 1) -> AtRiskOrders:
    """GET /api/risks/orders: one page of the ranked at-risk orders on D (spec §6.1)."""
    scoring = score_orders(db)
    matching = [scored for scored in scoring.at_risk if _matches(scored, filters)]
    start = (page - 1) * PAGE_SIZE
    return AtRiskOrders(
        data_date=scoring.as_of,
        eligible_orders=scoring.eligible_orders,
        at_risk_orders=len(scoring.at_risk),
        matching_orders=len(matching),
        page=page,
        page_size=PAGE_SIZE,
        pages=math.ceil(len(matching) / PAGE_SIZE),
        orders=[scored.order for scored in matching[start : start + PAGE_SIZE]],
        filters=filter_options(scoring.at_risk),
    )


# --- summary (OV-13 spec tasks/work/OV-04/OV-13/spec.md §7) ------------------------------------

NO_OUTCOME_AFTER_DAYS = 45  # OV-03 intent BR17 (v0.5): more than 45 days past → no outcome

# Open orders already past their promised date on D (OV-13 spec §7 step 4). Every value is bound.
# The unary + keeps SQLite off the purchase-time index: nearly every order is placed before D, so
# a plain scan is about 15 times faster than index lookups (37 ms against 520 ms on the full data).
_OVERDUE_SQL = """
SELECT
    COALESCE(SUM(CASE WHEN days_past <= ? THEN 1 ELSE 0 END), 0),
    COALESCE(SUM(CASE WHEN days_past > ? THEN 1 ELSE 0 END), 0)
  FROM (
    SELECT julianday(?) - julianday(substr(order_estimated_delivery_date, 1, 10)) AS days_past
      FROM olist_orders
     WHERE +order_purchase_timestamp < ?
       AND order_status NOT IN (?, ?)
       AND (order_delivered_customer_date IS NULL
            OR substr(order_delivered_customer_date, 1, 10) > ?)
       AND substr(order_estimated_delivery_date, 1, 10) < ?
  )
"""


def overdue_counts(db: sqlite3.Connection, as_of: date = DATA_DATE) -> tuple[int, int]:
    """(overdue, no outcome): open orders 1–45 and more than 45 days past their promised date."""
    day = as_of.isoformat()
    try:
        row = db.execute(
            _OVERDUE_SQL,
            (
                NO_OUTCOME_AFTER_DAYS,
                NO_OUTCOME_AFTER_DAYS,
                day,
                _next_day(as_of),
                *CANCELLED_STATUSES,
                day,
                day,
            ),
        ).fetchone()
    except sqlite3.Error as exc:
        raise RiskDataUnavailable() from exc
    return int(row[0]), int(row[1])


def risk_summary(db: sqlite3.Connection, as_of: date = DATA_DATE) -> RiskSummary:
    """GET /api/risks/summary: counts from the same cached scoring the list uses (BR58)."""
    scoring = score_orders(db, as_of)
    level_counts = Counter(scored.order.level for scored in scoring.at_risk)
    risk_counts = Counter(rule for scored in scoring.at_risk for rule in scored.matched)
    rules = sorted(RULES, key=lambda code: (-risk_counts[code], int(code[2:])))
    overdue, no_outcome = overdue_counts(db, as_of)
    return RiskSummary(
        data_date=scoring.as_of,
        at_risk_orders=len(scoring.at_risk),
        levels=[LevelCount(level=level, orders=level_counts[level]) for level in LEVEL_ORDER],
        risks=[
            RiskCount(rule=code, name=RULES[code][0], severity=RULES[code][1], orders=risk_counts[code])
            for code in rules
        ],
        overdue_orders=overdue,
        no_outcome_orders=no_outcome,
    )


# --- DR-06: candidate reviews (spec tasks/work/OV-04/DR-06/spec.md §7 step 2, §6.4) ----

# A review row is usable as evidence for one order when it has a comment, was answered
# on or before D, and no row with the same review_id belongs to the order itself
# (DR-06 intent BR60, BR62).
_USABLE = """
       TRIM(COALESCE(r.review_comment_message, '')) <> ''
   AND substr(r.review_answer_timestamp, 1, 10) <= ?
   AND r.review_id NOT IN (SELECT review_id FROM olist_order_reviews
                            WHERE order_id = ? AND review_id IS NOT NULL)
"""

# Parameters, in order: the seller or state, then D and the order ID for the members,
# then D and the order ID again for the rows picked.
# Members first, from the cheap side (the seller's items, or the state's customers);
# then one row per review_id: its earliest usable answer, with that row's score and text.
_REVIEWS_SQL = """
WITH members AS ({members})
SELECT review_id, substr(review_answer_timestamp, 1, 10), review_score, review_comment_message
  FROM (SELECT r.review_id, r.review_answer_timestamp, r.review_score, r.review_comment_message,
               ROW_NUMBER() OVER (PARTITION BY r.review_id
                                  ORDER BY r.review_answer_timestamp, r.order_id) AS n
          FROM olist_order_reviews r
         WHERE r.review_id IN (SELECT review_id FROM members) AND {usable})
 WHERE n = 1
"""

_SELLER_MEMBERS = """
SELECT r.review_id
  FROM olist_order_items i
  JOIN olist_order_reviews r ON r.order_id = i.order_id
 WHERE i.seller_id = ? AND {usable}
"""

_REGION_MEMBERS = """
SELECT r.review_id
  FROM olist_customers c
  JOIN olist_orders o ON o.customer_id = c.customer_id
  JOIN olist_order_reviews r ON r.order_id = o.order_id
 WHERE c.customer_state = ? AND {usable}
"""

_SELLER_REVIEWS_SQL = _REVIEWS_SQL.format(members=_SELLER_MEMBERS.format(usable=_USABLE), usable=_USABLE)
_REGION_REVIEWS_SQL = _REVIEWS_SQL.format(members=_REGION_MEMBERS.format(usable=_USABLE), usable=_USABLE)


@dataclass(frozen=True)
class ReviewRow:
    """One past review as stored; the text is not yet screened."""

    review_id: str
    answered_on: date
    score: int
    text: str


def review_candidates(
    db: sqlite3.Connection,
    order_id: str,
    seller_id: str | None,
    state: str | None,
    as_of: date = DATA_DATE,
) -> tuple[list[ReviewRow], list[ReviewRow]]:
    """The seller's and the region's usable reviews for one order (DR-06 BR62, BR63, BR68).

    The region list leaves out every review already in the seller list. With no main
    seller the seller list is empty; with no destination state the region list is.
    """
    day = as_of.isoformat()
    try:
        seller = (
            _review_rows(db.execute(_SELLER_REVIEWS_SQL, (seller_id, day, order_id, day, order_id)))
            if seller_id is not None
            else []
        )
        region = (
            _review_rows(db.execute(_REGION_REVIEWS_SQL, (state, day, order_id, day, order_id)))
            if state is not None
            else []
        )
    except sqlite3.Error as exc:
        raise RiskDataUnavailable() from exc
    in_seller = {row.review_id for row in seller}
    return seller, [row for row in region if row.review_id not in in_seller]


def _review_rows(cursor: sqlite3.Cursor) -> list[ReviewRow]:
    rows = []
    for review_id, answered, score, text in cursor:
        try:
            answered_on = _day(answered)
        except ValueError:
            continue  # a malformed answer date cannot be shown as "answered on"
        if answered_on is None or score is None:
            continue
        try:
            score = int(score)
        except (TypeError, ValueError):
            continue  # a score that is not a number cannot be shown as "{score} of 5"
        rows.append(ReviewRow(review_id, answered_on, score, text))
    rows.sort(key=lambda row: row.review_id)
    return rows


# Every usable review for the DR-06 index: a comment, answered on or before D, one row
# per review_id (its earliest answer). Order exclusions are applied per request instead.
_INDEX_REVIEWS_SQL = """
SELECT review_id, substr(review_answer_timestamp, 1, 10), review_score, review_comment_message
  FROM (SELECT r.review_id, r.review_answer_timestamp, r.review_score, r.review_comment_message,
               ROW_NUMBER() OVER (PARTITION BY r.review_id
                                  ORDER BY r.review_answer_timestamp, r.order_id) AS n
          FROM olist_order_reviews r
         WHERE TRIM(COALESCE(r.review_comment_message, '')) <> ''
           AND substr(r.review_answer_timestamp, 1, 10) <= ?)
 WHERE n = 1
"""


def index_reviews(db: sqlite3.Connection, as_of: date = DATA_DATE) -> list[ReviewRow]:
    """All reviews the DR-06 index may hold, before screening."""
    try:
        return _review_rows(db.execute(_INDEX_REVIEWS_SQL, (as_of.isoformat(),)))
    except sqlite3.Error as exc:
        raise RiskDataUnavailable() from exc
