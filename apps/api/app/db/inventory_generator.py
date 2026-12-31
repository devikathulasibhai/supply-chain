"""Generate the inventory CSV from the real Olist orders, products, sellers and reviews.

Usage, from apps/api (after ``python -m app.db.importer``; import again afterwards):

    python -m app.db.inventory_generator [--db PATH] [--out CSV] [--pairs N] [--max-rows N]
                                         [--end YYYY-MM-DD]

It replaces the Kaggle inventory sample, which shared no IDs with the orders. One row per
seller, product and day, from each pair's first sale to ``--end`` (default 17 October 2026,
the last order day), for every seller-product pair with a real stock-out signal (below) and
then the pairs with the most units sold, best first, up to ``--pairs`` of them (default 200)
and as long as the next one keeps the file within ``--max-rows`` rows (default 100,000). The columns keep the sample's header, so the importer and the inventory module
read it as before; ``Store ID`` is now the seller and ``Region`` the seller's state.

What comes from the data and what is simulated:

- Units Sold: the real order items of the pair that day, cancelled and unavailable orders
  left out.
- Price: the real average item price that day; on a day without a sale, the last one.
- Discount: how far that price is below the pair's median price, in whole percent.
- Competitor Pricing: the median price other sellers charged for the same product over the
  30 days to that day, or else for the same category; empty when there is none.
- Category: the product's category name; ``uncategorised`` when it has none.
- Holiday/Promotion: 1 on Brazil's national holidays and Black Friday, else 0.
- Seasonality: the southern-hemisphere season of the date.
- Weather Condition: "Not recorded" (the data has no weather).
- Demand Forecast: the average daily units sold over the previous 28 days.
- Inventory Level and Units Ordered are SIMULATED with a fixed reorder rule (no randomness):
  the stock starts at the order-up-to level, real sales take it down, and when stock plus
  stock on order falls to the reorder point, enough is ordered to reach the order-up-to
  level again. The order arrives after the seller's lead time: the median days from purchase
  to handover to the carrier over the seller's real orders (2 to 14 days). Reorder point:
  the average daily sales over the lead time plus a safety margin; order-up-to: the reorder
  point plus 14 days of average sales.
- Stock-outs from reviews: on the purchase day of an order whose review says the item was
  out of stock (or whose status is ``unavailable``), the stock is set to 0.

The output is written to a temporary file and moved into place only when complete.
"""

from __future__ import annotations

import argparse
import csv
import math
import re
import sqlite3
import statistics
import sys
from bisect import bisect_left, bisect_right
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from app.core.config import database_path, olist_raw_dir
from app.db.olist import TABLES

DEFAULT_PAIRS = 200
DEFAULT_MAX_ROWS = 100_000
DEFAULT_END = date(2026, 10, 17)
HISTORY_DAYS = 28  # the window for the average daily sales
COMPETITOR_DAYS = 30
COVER_DAYS = 14  # order-up-to = reorder point + this many days of average sales
SAFETY_Z = 1.65  # about a 95% service level
MIN_LEAD, MAX_LEAD = 2, 14
WEATHER = "Not recorded"
UNCATEGORISED = "uncategorised"
OUT_OF_STOCK = re.compile(
    r"out of stock|not in stock|no stock|without stock|lack of stock|stock ?out|sold out|ran out"
    r"|(?:didn't|did not|don't|do not|wasn't|was not|weren't|isn't) (?:have )?(?:it |the product |them )?in stock",
    re.IGNORECASE,
)
_SOLD = "o.order_status NOT IN ('canceled', 'unavailable')"


def header() -> tuple[str, ...]:
    table = next(t for t in TABLES if t.name == "retail_store_inventory")
    return tuple(table.expected_header)


# --- calendar ----------------------------------------------------------------------------

def _easter(year: int) -> date:
    """Gregorian Easter Sunday (anonymous algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = (h + l - 7 * m + 114) % 31 + 1
    return date(year, month, day)


def holidays(year: int) -> set[date]:
    """Brazil's national holidays, Carnival, Corpus Christi and Black Friday."""
    easter = _easter(year)
    fixed = [(1, 1), (4, 21), (5, 1), (9, 7), (10, 12), (11, 2), (11, 15), (11, 20), (12, 25)]
    days = {date(year, m, d) for m, d in fixed}
    days |= {easter - timedelta(days=48), easter - timedelta(days=47),  # Carnival
             easter - timedelta(days=2), easter + timedelta(days=60)}  # Good Friday, Corpus Christi
    november = date(year, 11, 1)
    first_thursday = november + timedelta(days=(3 - november.weekday()) % 7)
    days.add(first_thursday + timedelta(weeks=3, days=1))  # Black Friday: after the 4th Thursday
    return days


def season(day: date) -> str:
    """Southern-hemisphere season by month."""
    return {12: "Summer", 1: "Summer", 2: "Summer", 3: "Autumn", 4: "Autumn", 5: "Autumn",
            6: "Winter", 7: "Winter", 8: "Winter"}.get(day.month, "Spring")


# --- reading the data --------------------------------------------------------------------

@dataclass(frozen=True)
class Pair:
    seller_id: str
    product_id: str
    category: str
    region: str
    first_day: date


def top_pairs(db: sqlite3.Connection, limit: int) -> list[Pair]:
    rows = db.execute(
        f"""
        SELECT i.seller_id, i.product_id, COUNT(*) AS units,
               MIN(substr(o.order_purchase_timestamp, 1, 10)),
               COALESCE(NULLIF(p.product_category_name, ''), ?), s.seller_state
          FROM olist_order_items i
          JOIN olist_orders o ON o.order_id = i.order_id
          LEFT JOIN olist_products p ON p.product_id = i.product_id
          LEFT JOIN olist_sellers s ON s.seller_id = i.seller_id
         WHERE {_SOLD}
         GROUP BY i.seller_id, i.product_id
         ORDER BY units DESC, i.seller_id, i.product_id
         LIMIT ?
        """,
        (UNCATEGORISED, limit),
    ).fetchall()
    return [Pair(r[0], r[1], r[4], r[5] or "", date.fromisoformat(r[3])) for r in rows]


def stockout_pairs(db: sqlite3.Connection) -> list[Pair]:
    """Every pair with an order reviewed as out of stock, or with status unavailable."""
    rows = db.execute(
        """
        SELECT i.seller_id, i.product_id, o.order_status,
               COALESCE(r.review_comment_title, '') || ' ' || COALESCE(r.review_comment_message, ''),
               substr(o.order_purchase_timestamp, 1, 10),
               COALESCE(NULLIF(p.product_category_name, ''), ?), s.seller_state
          FROM olist_order_items i
          JOIN olist_orders o ON o.order_id = i.order_id
          LEFT JOIN olist_order_reviews r ON r.order_id = o.order_id
          LEFT JOIN olist_products p ON p.product_id = i.product_id
          LEFT JOIN olist_sellers s ON s.seller_id = i.seller_id
        """,
        (UNCATEGORISED,),
    ).fetchall()
    found: dict[tuple[str, str], tuple[str, str]] = {}
    first: dict[tuple[str, str], str] = {}
    for seller, product, status, text, day, category, region in rows:
        key = (seller, product)
        first[key] = min(first.get(key, day), day)
        if status == "unavailable" or OUT_OF_STOCK.search(text):
            found[key] = (category, region or "")
    return [Pair(k[0], k[1], c, r, date.fromisoformat(first[k])) for k, (c, r) in sorted(found.items())]


def daily_sales(db: sqlite3.Connection, pair: Pair) -> dict[date, tuple[int, float]]:
    """Units sold and average price, by purchase day."""
    rows = db.execute(
        f"""
        SELECT substr(o.order_purchase_timestamp, 1, 10), COUNT(*), AVG(i.price)
          FROM olist_order_items i JOIN olist_orders o ON o.order_id = i.order_id
         WHERE i.seller_id = ? AND i.product_id = ? AND {_SOLD}
         GROUP BY 1
        """,
        (pair.seller_id, pair.product_id),
    ).fetchall()
    return {date.fromisoformat(r[0]): (int(r[1]), float(r[2])) for r in rows}


def lead_time(db: sqlite3.Connection, seller_id: str) -> int:
    """The seller's median days from purchase to carrier handover, rounded up, 2 to 14."""
    rows = db.execute(
        """
        SELECT DISTINCT o.order_id,
               julianday(o.order_delivered_carrier_date) - julianday(o.order_purchase_timestamp)
          FROM olist_orders o JOIN olist_order_items i ON i.order_id = o.order_id
         WHERE i.seller_id = ? AND o.order_delivered_carrier_date IS NOT NULL
        """,
        (seller_id,),
    ).fetchall()
    days = [r[1] for r in rows if r[1] is not None and r[1] >= 0]
    if not days:
        return MAX_LEAD
    return max(MIN_LEAD, min(MAX_LEAD, math.ceil(statistics.median(days))))


def stockout_days(db: sqlite3.Connection, pair: Pair) -> set[date]:
    """Purchase days of the pair's orders reviewed as out of stock, or with status unavailable."""
    rows = db.execute(
        """
        SELECT DISTINCT substr(o.order_purchase_timestamp, 1, 10), o.order_status,
               COALESCE(r.review_comment_title, '') || ' ' || COALESCE(r.review_comment_message, '')
          FROM olist_order_items i
          JOIN olist_orders o ON o.order_id = i.order_id
          LEFT JOIN olist_order_reviews r ON r.order_id = o.order_id
         WHERE i.seller_id = ? AND i.product_id = ?
        """,
        (pair.seller_id, pair.product_id),
    ).fetchall()
    return {date.fromisoformat(r[0]) for r in rows if r[1] == "unavailable" or OUT_OF_STOCK.search(r[2])}


class CompetitorPrices:
    """Other sellers' item prices by product and by category, by purchase day."""

    def __init__(self, db: sqlite3.Connection):
        self.by_product: dict[str, list[tuple[date, str, float]]] = defaultdict(list)
        self.by_category: dict[str, list[tuple[date, str, float]]] = defaultdict(list)
        rows = db.execute(
            f"""
            SELECT substr(o.order_purchase_timestamp, 1, 10), i.seller_id, i.product_id,
                   COALESCE(NULLIF(p.product_category_name, ''), ?), i.price
              FROM olist_order_items i
              JOIN olist_orders o ON o.order_id = i.order_id
              LEFT JOIN olist_products p ON p.product_id = i.product_id
             WHERE {_SOLD}
            """,
            (UNCATEGORISED,),
        )
        for day, seller, product, category, price in rows:
            entry = (date.fromisoformat(day), seller, float(price))
            self.by_product[product].append(entry)
            self.by_category[category].append(entry)
        for lists in (self.by_product, self.by_category):
            for values in lists.values():
                values.sort()
        self._days = {key: [e[0] for e in values] for key, values in self.by_product.items()}
        self._cat_days = {key: [e[0] for e in values] for key, values in self.by_category.items()}

    def _median(self, entries, days, seller: str, day: date) -> float | None:
        lo = bisect_left(days, day - timedelta(days=COMPETITOR_DAYS - 1))
        hi = bisect_right(days, day)
        prices = [price for _, other, price in entries[lo:hi] if other != seller]
        return round(statistics.median(prices), 2) if prices else None

    def price(self, pair: Pair, day: date) -> float | None:
        if pair.product_id in self.by_product:
            found = self._median(self.by_product[pair.product_id], self._days[pair.product_id],
                                 pair.seller_id, day)
            if found is not None:
                return found
        if pair.category in self.by_category:
            return self._median(self.by_category[pair.category], self._cat_days[pair.category],
                                pair.seller_id, day)
        return None


# --- the simulation ----------------------------------------------------------------------

def _window(series: list[int], n: int) -> list[int]:
    """The HISTORY_DAYS before day n; before there are that many, the pair's first ones."""
    return series[n - HISTORY_DAYS:n] if n >= HISTORY_DAYS else series[:HISTORY_DAYS]


def _levels(history: list[int], lead: int) -> tuple[int, int]:
    """Reorder point and order-up-to level from the recent daily sales."""
    window = history[-HISTORY_DAYS:] or [0]
    average = sum(window) / len(window)
    spread = statistics.pstdev(window) if len(window) > 1 else 0.0
    reorder = max(1, math.ceil(average * lead + SAFETY_Z * spread * math.sqrt(lead)))
    up_to = max(reorder + 1, reorder + math.ceil(average * COVER_DAYS))
    return reorder, up_to


def pair_rows(pair: Pair, sales: dict[date, tuple[int, float]], lead: int, stockouts: set[date],
              competitors: CompetitorPrices, end: date) -> list[list[object]]:
    days = [pair.first_day + timedelta(days=n) for n in range((end - pair.first_day).days + 1)]
    sold_series = [sales.get(day, (0, 0.0))[0] for day in days]
    prices = [price for _, price in sales.values()]
    median_price = statistics.median(prices) if prices else 0.0
    holiday_days = {d for year in range(days[0].year, end.year + 1) for d in holidays(year)}

    _, stock = _levels(sold_series[:HISTORY_DAYS], lead)  # opening stock: the first month's level
    arrivals: dict[date, int] = defaultdict(int)
    on_order = 0
    price = sales[min(sales)][1] if sales else 0.0
    out: list[list[object]] = []
    for n, day in enumerate(days):
        received = arrivals.pop(day, 0)
        stock += received
        on_order -= received
        sold, day_price = sales.get(day, (0, 0.0))
        if sold:
            price = day_price
        stock = max(0, stock - sold)
        if day in stockouts:
            stock = 0
        history = _window(sold_series, n)
        reorder, up_to = _levels(history, lead)
        ordered = 0
        if stock + on_order <= reorder:
            ordered = up_to - stock - on_order
            arrivals[day + timedelta(days=lead)] += ordered
            on_order += ordered
        forecast = round(sum(history) / len(history), 2)
        discount = max(0, round((median_price - price) / median_price * 100)) if median_price else 0
        competitor = competitors.price(pair, day)
        out.append([
            day.isoformat(), pair.seller_id, pair.product_id, pair.category, pair.region,
            stock, sold, ordered, f"{forecast:.2f}", f"{price:.2f}", discount, WEATHER,
            1 if day in holiday_days else 0, "" if competitor is None else f"{competitor:.2f}",
            season(day),
        ])
    return out


def _days(pair: Pair, end: date) -> int:
    return max(0, (end - pair.first_day).days + 1)


def choose_pairs(db: sqlite3.Connection, pairs: int, end: date, max_rows: int) -> list[Pair]:
    """Every pair with a real stock-out signal, then the best sellers while the rows fit."""
    chosen = [p for p in stockout_pairs(db) if _days(p, end)]
    known = {(p.seller_id, p.product_id) for p in chosen}
    rows = sum(_days(p, end) for p in chosen)
    if rows > max_rows:
        raise RuntimeError(f"The stock-out pairs alone need {rows:,} rows, over --max-rows.")
    for pair in top_pairs(db, pairs):
        if (pair.seller_id, pair.product_id) in known or not _days(pair, end):
            continue
        if rows + _days(pair, end) > max_rows:
            break
        chosen.append(pair)
        rows += _days(pair, end)
    return chosen


def generate(db: sqlite3.Connection, out_path: Path, pairs: int = DEFAULT_PAIRS,
             end: date = DEFAULT_END, max_rows: int = DEFAULT_MAX_ROWS) -> tuple[int, int, int]:
    """Write the CSV; returns (pairs, rows, stock-out days from the data).

    The pairs are every pair with a real stock-out signal, then up to ``pairs`` best sellers
    while the file stays within ``max_rows`` rows.
    """
    chosen = choose_pairs(db, pairs, end, max_rows)
    if not chosen:
        raise RuntimeError("No sold order items found: import the Olist data first.")
    competitors = CompetitorPrices(db)
    leads: dict[str, int] = {}
    rows = stockout_total = 0
    tmp = out_path.with_name(out_path.name + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header())
        for pair in sorted(chosen, key=lambda p: (p.seller_id, p.product_id)):
            if pair.seller_id not in leads:
                leads[pair.seller_id] = lead_time(db, pair.seller_id)
            stockouts = {d for d in stockout_days(db, pair) if pair.first_day <= d <= end}
            stockout_total += len(stockouts)
            block = pair_rows(pair, daily_sales(db, pair), leads[pair.seller_id], stockouts,
                              competitors, end)
            writer.writerows(block)
            rows += len(block)
    tmp.replace(out_path)
    return len(chosen), rows, stockout_total


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--pairs", type=int, default=DEFAULT_PAIRS)
    parser.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS)
    parser.add_argument("--end", type=date.fromisoformat, default=DEFAULT_END)
    args = parser.parse_args(argv)
    db_path = args.db or database_path()
    out = args.out or (olist_raw_dir() / "retail_store_inventory.csv")
    db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        pairs, rows, stockouts = generate(db, out, args.pairs, args.end, args.max_rows)
    finally:
        db.close()
    print(f"inventory written to {out}: {pairs} seller-product pairs, {rows:,} rows, "
          f"{stockouts} stock-out days from reviews and unavailable orders")
    return 0


if __name__ == "__main__":
    sys.exit(main())
