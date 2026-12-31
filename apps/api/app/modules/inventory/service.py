"""Stock levels from the inventory table (``retail_store_inventory``).

The table is generated from the real Olist data by ``app.db.inventory_generator``: one row
per seller ("store"), product and day, for the best-selling seller-product pairs and every
pair with a real stock-out signal. Units sold, prices and categories are the real ones; the
stock level and the units ordered are simulated with a fixed reorder rule, so this module
reports them as recorded and never judges a level as low or high. IDs are the Olist seller
and product IDs.

Read only; every query is fixed and every value is bound.
"""

import re
import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta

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
