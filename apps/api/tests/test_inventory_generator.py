"""The inventory generator: real sales and prices, a simulated stock, stock-outs from reviews."""

import csv
import sqlite3
from datetime import date

from app.db import inventory_generator as gen

SELLER = "5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a"
OTHER = "6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b"
PRODUCT = "a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1"
RARE = "b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2"


def build(path):
    db = sqlite3.connect(path)
    db.executescript(
        """
        CREATE TABLE olist_orders (order_id TEXT, order_status TEXT, order_purchase_timestamp TEXT,
                                   order_delivered_carrier_date TEXT);
        CREATE TABLE olist_order_items (order_id TEXT, product_id TEXT, seller_id TEXT, price REAL);
        CREATE TABLE olist_products (product_id TEXT, product_category_name TEXT);
        CREATE TABLE olist_sellers (seller_id TEXT, seller_state TEXT);
        CREATE TABLE olist_order_reviews (order_id TEXT, review_comment_title TEXT,
                                          review_comment_message TEXT);
        """
    )
    db.executemany("INSERT INTO olist_products VALUES (?, ?)", [(PRODUCT, "toys"), (RARE, None)])
    db.executemany("INSERT INTO olist_sellers VALUES (?, ?)", [(SELLER, "SP"), (OTHER, "RJ")])
    orders = [
        # Two units on 1 June, handed over 3 days later; one on 3 June; a cancelled one on 2 June.
        ("o1", "delivered", "2026-06-01 10:00:00", "2026-06-04 10:00:00", PRODUCT, SELLER, 10.0, 2),
        ("o2", "delivered", "2026-06-03 09:00:00", "2026-06-06 09:00:00", PRODUCT, SELLER, 8.0, 1),
        ("o3", "canceled", "2026-06-02 09:00:00", None, PRODUCT, SELLER, 10.0, 1),
        # Another seller's price for the same product.
        ("o4", "delivered", "2026-06-02 12:00:00", "2026-06-03 12:00:00", PRODUCT, OTHER, 12.0, 1),
        # A rarely sold product whose review says it was out of stock.
        ("o5", "delivered", "2026-06-02 12:00:00", "2026-06-05 12:00:00", RARE, SELLER, 30.0, 1),
    ]
    for order_id, status, bought, handed, product, seller, price, units in orders:
        db.execute("INSERT INTO olist_orders VALUES (?, ?, ?, ?)", (order_id, status, bought, handed))
        db.executemany("INSERT INTO olist_order_items VALUES (?, ?, ?, ?)",
                       [(order_id, product, seller, price)] * units)
    db.execute("INSERT INTO olist_order_reviews VALUES ('o5', NULL, 'They told me it was out of stock.')")
    db.commit()
    return db


def test_brazilian_holidays_and_seasons():
    days = gen.holidays(2026)
    assert date(2026, 9, 7) in days and date(2026, 11, 20) in days
    assert date(2026, 2, 16) in days and date(2026, 2, 17) in days  # Carnival
    assert date(2026, 4, 3) in days  # Good Friday
    assert date(2026, 11, 27) in days  # Black Friday: the day after the 4th Thursday
    assert date(2024, 11, 29) in gen.holidays(2024) and date(2024, 11, 22) not in gen.holidays(2024)
    assert [gen.season(date(2026, m, 1)) for m in (1, 4, 7, 10)] == ["Summer", "Autumn", "Winter", "Spring"]


def test_the_csv_keeps_the_header_and_follows_the_real_sales(tmp_path):
    db = build(tmp_path / "olist.db")
    out = tmp_path / "inventory.csv"
    pairs, rows, stockouts = gen.generate(db, out, pairs=1, end=date(2026, 6, 10))
    with out.open(encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        assert tuple(next(reader)) == gen.header()
        found = list(reader)
    # The best seller, plus the rarely sold product with a stock-out review.
    assert (pairs, stockouts) == (2, 1)
    assert rows == len(found) == 10 + 9  # 1-10 June and 2-10 June
    best = [r for r in found if r[2] == PRODUCT]
    assert [int(r[6]) for r in best[:4]] == [2, 0, 1, 0]  # real units; the cancelled one left out
    assert [r[9] for r in best[:4]] == ["10.00", "10.00", "8.00", "8.00"]  # last known price
    assert best[0][3:5] == ["toys", "SP"] and best[0][11] == gen.WEATHER and best[0][14] == "Winter"
    assert best[1][13] == "12.00"  # the other seller's price for the same product
    assert all(int(r[5]) >= 0 for r in found)


def test_a_review_saying_out_of_stock_empties_the_stock_that_day(tmp_path):
    db = build(tmp_path / "olist.db")
    out = tmp_path / "inventory.csv"
    gen.generate(db, out, pairs=1, end=date(2026, 6, 10))
    with out.open(encoding="utf-8", newline="") as f:
        rare = [r for r in csv.DictReader(f) if r["Product ID"] == RARE]
    assert rare[0]["Date"] == "2026-06-02" and rare[0]["Inventory Level"] == "0"
    assert rare[0]["Category"] == gen.UNCATEGORISED
    assert int(rare[0]["Units Ordered"]) > 0  # an empty stock is reordered at once


def test_the_lead_time_is_the_sellers_median_handover_within_limits(tmp_path):
    db = build(tmp_path / "olist.db")
    assert gen.lead_time(db, SELLER) == 3
    assert gen.lead_time(db, OTHER) == gen.MIN_LEAD  # 1 day, raised to the minimum
    assert gen.lead_time(db, "0" * 32) == gen.MAX_LEAD  # no handovers recorded


def test_stock_falls_with_sales_and_is_reordered_at_the_reorder_point():
    pair = gen.Pair(SELLER, PRODUCT, "toys", "SP", date(2026, 6, 1))
    sales = {date(2026, 6, d): (3, 10.0) for d in range(1, 29)}

    class NoCompetitors:
        def price(self, pair, day):
            return None

    rows = gen.pair_rows(pair, sales, 4, set(), NoCompetitors(), date(2026, 6, 28))
    reorder, up_to = gen._levels([3] * gen.HISTORY_DAYS, 4)
    assert (reorder, up_to) == (12, 54)  # 3 a day over 4 days; plus 14 days of sales
    stock = [r[5] for r in rows]
    ordered = [r[7] for r in rows]
    assert stock[0] == up_to - 3
    first = next(i for i, q in enumerate(ordered) if q)
    assert stock[first] <= reorder and stock[first - 1] > reorder
    assert stock[first + 4] > stock[first + 3]  # the order arrives after the lead time


def test_the_row_cap_keeps_the_stock_out_pairs_and_drops_best_sellers_that_do_not_fit(tmp_path):
    db = build(tmp_path / "olist.db")
    out = tmp_path / "inventory.csv"
    # The stock-out pair needs 9 rows (2-10 June); the best seller's 10 would go over 15.
    pairs, rows, _ = gen.generate(db, out, pairs=5, end=date(2026, 6, 10), max_rows=15)
    with out.open(encoding="utf-8", newline="") as f:
        found = list(csv.DictReader(f))
    assert (pairs, rows) == (1, 9) and {r["Product ID"] for r in found} == {RARE}
    assert gen.generate(db, out, pairs=5, end=date(2026, 6, 10), max_rows=19)[:2] == (2, 19)
