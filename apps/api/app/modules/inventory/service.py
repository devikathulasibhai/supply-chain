"""Stock levels from the inventory table (``retail_store_inventory``).

The table is generated from the real Olist data by ``app.db.inventory_generator``: one row
per seller ("store"), product and day, for the best-selling seller-product pairs and every
pair with a real stock-out signal. Units sold, prices and categories are the real ones; the
stock level and the units ordered are simulated with a fixed reorder rule, so this module
reports them as recorded; the statuses and suggestions below come from
``replenishment``, never from a judgement made here. IDs are the Olist seller
and product IDs.

Read only; every query is fixed and every value is bound.
"""

import os
import re
import sqlite3
import threading
from dataclasses import dataclass
from datetime import date, timedelta

from app.core.config import InventoryLimits, inventory_limits
from app.modules.inventory import replenishment as rp
from app.modules.outlook import forecast as fc
from app.modules.risks.service import DATA_DATE

RECENT_DAYS = 28  # the average daily units sold is taken over this many days
# Olist IDs: 32 lower-case hexadecimal characters, for products and sellers ("stores") alike.
PRODUCT_ID = re.compile(r"[0-9a-f]{32}")
STORE_ID = PRODUCT_ID

_LAST_DATE_SQL = "SELECT MIN(date), MAX(date) FROM retail_store_inventory WHERE date <= ?"
_IDS_SQL = {
    "stores": "SELECT DISTINCT store_id FROM retail_store_inventory ORDER BY store_id",
    "products": "SELECT DISTINCT product_id FROM retail_store_inventory ORDER BY product_id",
}
# Stock on the last recorded day, with the average units sold over the recent days ending
# on it. The two optional filters are bound twice each: (? IS NULL OR column = ?).
_STOCK_SQL = """
SELECT s.store_id, s.product_id, s.inventory_level, s.units_sold, s.units_ordered,
       AVG(r.units_sold) AS average_sold, COUNT(r.date) AS recent_days
  FROM retail_store_inventory s
  JOIN retail_store_inventory r
    ON r.store_id = s.store_id AND r.product_id = s.product_id
   AND r.date > ? AND r.date <= ?
 WHERE s.date = ?
   AND (? IS NULL OR s.product_id = ?)
   AND (? IS NULL OR s.store_id = ?)
 GROUP BY s.store_id, s.product_id
 ORDER BY s.store_id, s.product_id
"""


class InventoryUnavailable(Exception):
    """The inventory table is missing, empty or unreadable."""


class InventoryNotFound(Exception):
    """No such product or store in the sample."""


@dataclass(frozen=True)
class Sample:
    first_date: date
    last_date: date  # the last recorded day on or before the data date
    stores: list[str]
    products: list[str]


@dataclass(frozen=True)
class StockRow:
    store_id: str
    product_id: str
    inventory_level: int  # units recorded on the sample's last date
    units_sold: int  # that day
    units_ordered: int  # that day
    average_daily_sold: float  # over the RECENT_DAYS ending on that date
    recent_days: int

    @property
    def days_of_cover(self) -> float | None:
        """Stock divided by the average daily units sold; None when nothing was sold."""
        if self.average_daily_sold <= 0:
            return None
        return self.inventory_level / self.average_daily_sold


def sample(db: sqlite3.Connection, as_of: date = DATA_DATE) -> Sample:
    try:
        first, last = db.execute(_LAST_DATE_SQL, (as_of.isoformat(),)).fetchone()
        stores = [row[0] for row in db.execute(_IDS_SQL["stores"])]
        products = [row[0] for row in db.execute(_IDS_SQL["products"])]
    except sqlite3.Error as exc:
        raise InventoryUnavailable() from exc
    if first is None or last is None:
        raise InventoryUnavailable()
    return Sample(date.fromisoformat(first), date.fromisoformat(last), stores, products)


def stock_levels(db: sqlite3.Connection, product_id: str | None = None, store_id: str | None = None,
                 as_of: date = DATA_DATE) -> tuple[Sample, list[StockRow]]:
    """Stock on the sample's last recorded day, for one product, one store, or both.

    Raises InventoryNotFound for a product or store not in the sample.
    """
    found = sample(db, as_of)
    if product_id is not None and product_id not in found.products:
        raise InventoryNotFound()
    if store_id is not None and store_id not in found.stores:
        raise InventoryNotFound()
    last = found.last_date
    since = last - timedelta(days=RECENT_DAYS)
    try:
        rows = db.execute(
            _STOCK_SQL,
            (since.isoformat(), last.isoformat(), last.isoformat(),
             product_id, product_id, store_id, store_id),
        ).fetchall()
    except sqlite3.Error as exc:
        raise InventoryUnavailable() from exc
    return found, [
        StockRow(row[0], row[1], int(row[2]), int(row[3]), int(row[4]), float(row[5] or 0), int(row[6]))
        for row in rows
    ]


# --- Stock positions, statuses and suggestions (feature 3.3) ----------------------------------
#
# One position per product and seller with a stock record on the last recorded day on or
# before the data date. Every number comes from ``replenishment.assess``; nothing here judges
# a level on its own. The page, the product details, the inventory agent and the chatbot all
# read ``stock_book``, so they show the same numbers.

UNCATEGORISED_KEY = "uncategorised"
UNCATEGORISED_NAME = "Uncategorised"
UNKNOWN_LOCATION = "Unknown"
SIMULATED_NOTE = ("Simulated data. Stock levels and stock on the way are simulated from the "
                  "marketplace's real orders; units sold are real.")

_WINDOW_SQL = """
SELECT store_id, product_id, date, inventory_level, units_sold, units_ordered, category, region
  FROM retail_store_inventory
 WHERE date > ? AND date <= ?
"""
_FIRST_SQL = "SELECT store_id, product_id, MIN(date) FROM retail_store_inventory GROUP BY store_id, product_id"
# Each order once per seller, as the stock simulation counts it, placed and handed over on or
# before the data date (nothing later is used).
_HANDOVER_SQL = """
SELECT i.seller_id,
       julianday(o.order_delivered_carrier_date) - julianday(o.order_purchase_timestamp)
  FROM olist_orders o
  JOIN (SELECT DISTINCT order_id, seller_id FROM olist_order_items
         WHERE seller_id IN (SELECT DISTINCT store_id FROM retail_store_inventory)) i
    ON i.order_id = o.order_id
 WHERE o.order_delivered_carrier_date IS NOT NULL
   AND o.order_purchase_timestamp < ? AND o.order_delivered_carrier_date < ?
"""


class InvalidFilter(Exception):
    """A filter value the stock list does not hold."""

    def __init__(self, name: str):
        super().__init__(name)
        self.name = name


@dataclass(frozen=True)
class Position:
    store_id: str
    product_id: str
    category_key: str
    category_name: str
    location: str  # the seller's state
    first_recorded: date
    units_sold_28: int  # recorded units sold in the 28 days ending on the stock date
    expected_28: int | None
    on_hand: int
    incoming: tuple[rp.Incoming, ...]
    assessment: rp.Assessment

    @property
    def key(self) -> tuple[str, str]:
        return (self.store_id, self.product_id)


@dataclass(frozen=True)
class StockBook:
    stock_date: date  # the day the stock describes (the last recorded day on or before D)
    limits: InventoryLimits
    positions: tuple[Position, ...]  # most urgent first

    def find(self, store_id: str, product_id: str) -> Position | None:
        return next((p for p in self.positions if p.key == (store_id, product_id)), None)

    @property
    def categories(self) -> list[tuple[str, str]]:
        """(key, name) pairs, by name."""
        return sorted({(p.category_key, p.category_name) for p in self.positions}, key=lambda c: c[1].lower())

    @property
    def locations(self) -> list[str]:
        return sorted({p.location for p in self.positions})


def category_name(key: str) -> str:
    if key == UNCATEGORISED_KEY:
        return UNCATEGORISED_NAME
    return key.replace("_", " ")


def _assess_all(db: sqlite3.Connection, as_of: date, limits: InventoryLimits) -> StockBook:
    found = sample(db, as_of)
    stock_date = found.last_date
    start = stock_date - timedelta(days=fc.HISTORY_DAYS)
    next_day = (stock_date + timedelta(days=1)).isoformat()
    try:
        window = db.execute(_WINDOW_SQL, (start.isoformat(), stock_date.isoformat())).fetchall()
        firsts = {(r[0], r[1]): date.fromisoformat(r[2]) for r in db.execute(_FIRST_SQL)}
        handovers: dict[str, list[float]] = {}
        for seller, days in db.execute(_HANDOVER_SQL, (next_day, next_day)):
            handovers.setdefault(seller, []).append(days)
    except sqlite3.Error as exc:
        raise InventoryUnavailable() from exc

    by_pair: dict[tuple[str, str], dict[date, tuple]] = {}
    for store, product, day, level, sold, ordered, category, region in window:
        by_pair.setdefault((store, product), {})[date.fromisoformat(day)] = (
            int(level), int(sold), int(ordered), category, region)

    positions = []
    for (store, product), days in by_pair.items():
        today = days.get(stock_date)
        if today is None:  # no record on the stock date: not a position
            continue
        on_hand, _, _, category, region = today
        lead = rp.lead_time(handovers.get(store, []), limits)
        sales = {day: row[1] for day, row in days.items()}
        first = firsts.get((store, product), stock_date)
        has_history = (stock_date - first).days + 1 >= limits.min_history_days
        expected = (fc.total_of(fc.daily_estimate(fc.STANDARD_METHOD, sales, stock_date))
                    if has_history else None)
        recent = [sales.get(stock_date - timedelta(days=k), 0)
                  for k in range(limits.spread_days) if stock_date - timedelta(days=k) >= first]
        incoming: list[rp.Incoming] = []
        if lead is not None:
            for day, row in sorted(days.items()):
                arrives = day + timedelta(days=lead)
                if row[2] > 0 and arrives > stock_date:
                    incoming.append(rp.Incoming(day, arrives, row[2]))
        inputs = rp.Inputs(on_hand=on_hand, expected_28=expected, recent_sales=recent,
                           lead_time=lead, incoming=incoming)
        units_28 = sum(v for d, v in sales.items() if d >= stock_date - timedelta(days=27))
        key = (category or "").strip() or UNCATEGORISED_KEY
        positions.append(Position(
            store_id=store, product_id=product, category_key=key, category_name=category_name(key),
            location=(region or "").strip() or UNKNOWN_LOCATION, first_recorded=first,
            units_sold_28=units_28, expected_28=expected, on_hand=on_hand, incoming=tuple(incoming),
            assessment=rp.assess(inputs, stock_date, limits),
        ))
    positions.sort(key=lambda p: (*rp.urgency_key(p.assessment.status, p.assessment.days_left),
                                  p.product_id, p.store_id))
    return StockBook(stock_date, limits, tuple(positions))


def _file_key(db: sqlite3.Connection) -> tuple | None:
    rows = db.execute("PRAGMA database_list").fetchall()
    path = next((row[2] for row in rows if row[1] == "main"), "")
    if not path:
        return None
    stat = os.stat(path)
    return (os.path.abspath(path), stat.st_size, stat.st_mtime_ns)


_books: dict[tuple, StockBook] = {}
_books_lock = threading.Lock()


def clear_cache() -> None:
    with _books_lock:
        _books.clear()


def stock_book(db: sqlite3.Connection, as_of: date = DATA_DATE) -> StockBook:
    """Every position, assessed once per database file state, data date and limits."""
    limits = inventory_limits()
    try:
        file_key = _file_key(db)
    except (sqlite3.Error, OSError) as exc:
        raise InventoryUnavailable() from exc
    if file_key is None:
        return _assess_all(db, as_of, limits)
    key = (*file_key, as_of, limits)
    with _books_lock:
        cached = _books.get(key)
    if cached is None:
        cached = _assess_all(db, as_of, limits)
        with _books_lock:
            _books.clear()  # keep only the current state
            _books[key] = cached
    return cached


def this_week(position: Position, book: StockBook) -> bool:
    """To reorder this week: Order now, or Order soon by an order-by date within the limit."""
    a = position.assessment
    if a.action is rp.Action.ORDER_NOW:
        return True
    return (a.action is rp.Action.ORDER_SOON and a.order_by is not None
            and (a.order_by - book.stock_date).days <= book.limits.order_soon_days)


@dataclass(frozen=True)
class Selection:
    counts: dict[rp.Status, int]  # after search, category and location; before status
    positions: list[Position]  # after every filter, most urgent first


def select(book: StockBook, *, status: str | None = None, category: str | None = None,
           location: str | None = None, search: str | None = None,
           reorder_this_week: bool = False) -> Selection:
    """The positions matching the filters. An unknown filter value raises InvalidFilter."""
    wanted_status = None
    if status:
        try:
            wanted_status = rp.Status(status)
        except ValueError as exc:
            raise InvalidFilter("status") from exc
    if category and category not in {key for key, _ in book.categories}:
        raise InvalidFilter("category")
    if location and location not in book.locations:
        raise InvalidFilter("location")
    text = (search or "").strip().lower()

    def matches(p: Position) -> bool:
        if category and p.category_key != category:
            return False
        if location and p.location != location:
            return False
        if reorder_this_week and not this_week(p, book):
            return False
        if text and not any(text in value.lower() for value in
                            (p.product_id, p.store_id, p.category_name, p.category_key, p.location)):
            return False
        return True

    base = [p for p in book.positions if matches(p)]
    counts = {s: 0 for s in rp.URGENCY}
    for p in base:
        counts[p.assessment.status] += 1
    chosen = [p for p in base if wanted_status is None or p.assessment.status is wanted_status]
    return Selection(counts, chosen)
