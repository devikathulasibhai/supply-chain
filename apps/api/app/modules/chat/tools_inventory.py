"""The inventory agent's tools, over ``inventory.service`` (the separate inventory sample)."""

import sqlite3
from typing import Any

from app.modules.chat.figures import Figure, count_figure, date_figure, decimal_figure, text_figure
from app.modules.chat.tools import Tool, ToolDataError, ToolInputError, check_keys
from app.modules.inventory import service as inventory

MAX_LISTED = 5
NOTICE = ("Stock comes from a separate inventory sample that is not linked to the marketplace "
          "orders and ends before the data date.")
SAMPLE_NOTE = ("This is a separate sample dataset of stores and products, not linked to the "
               "marketplace orders; it ends before the data date, on its last recorded day. "
               "Always cite that day. Report stock as recorded; never call a level low, high or "
               "enough.")


def _sample_figures(found: inventory.Sample) -> list[Figure]:
    return [
        date_figure("first_recorded", "Inventory sample: first recorded day", found.first_date),
        date_figure("last_recorded", "Inventory sample: last recorded day", found.last_date),
    ]


def _id(value: Any, name: str, pattern, example: str) -> str:
    if not isinstance(value, str) or not pattern.fullmatch(value.strip().upper()):
        raise ToolInputError(f"{name} must be written like {example}.")
    return value.strip().upper()


def _overview(db: sqlite3.Connection, args: Any) -> list[Figure]:
    check_keys(args, set())
    try:
        found, rows = inventory.stock_levels(db)
    except inventory.InventoryUnavailable as exc:
        raise ToolDataError() from exc
    return [
        *_sample_figures(found),
        count_figure("stores", "Stores in the sample", len(found.stores)),
        text_figure("store_ids", "Store IDs", ", ".join(found.stores)),
        count_figure("products", "Products in the sample", len(found.products)),
        text_figure("first_product", "First product ID", found.products[0] if found.products else None),
        text_figure("last_product", "Last product ID", found.products[-1] if found.products else None),
        count_figure("stock", "Units in stock across all stores on the last recorded day",
                     sum(row.inventory_level for row in rows)),
    ]


def _row_figures(prefix: str, row: inventory.StockRow) -> list[Figure]:
    return [
        text_figure(f"{prefix}_store", "Store", row.store_id),
        text_figure(f"{prefix}_product", "Product", row.product_id),
        count_figure(f"{prefix}_stock", f"{row.product_id} at {row.store_id}: units in stock", row.inventory_level),
        count_figure(f"{prefix}_sold", f"{row.product_id} at {row.store_id}: units sold that day", row.units_sold),
        count_figure(f"{prefix}_ordered", f"{row.product_id} at {row.store_id}: units ordered that day",
                     row.units_ordered),
        decimal_figure(f"{prefix}_average_sold",
                       f"{row.product_id} at {row.store_id}: average units sold a day over the last "
                       f"{inventory.RECENT_DAYS} recorded days", row.average_daily_sold, "units"),
        decimal_figure(f"{prefix}_days_of_cover",
                       f"{row.product_id} at {row.store_id}: days the stock would last at that average",
                       row.days_of_cover, "days"),
    ]


def _stock(db: sqlite3.Connection, args: Any) -> list[Figure]:
    args = check_keys(args, {"product_id", "store_id"})
    product = _id(args["product_id"], "product_id", inventory.PRODUCT_ID, "P0001")
    store = None if args["store_id"] is None else _id(args["store_id"], "store_id", inventory.STORE_ID, "S001")
    try:
        found, rows = inventory.stock_levels(db, product_id=product, store_id=store)
    except inventory.InventoryNotFound as exc:
        raise ToolInputError("That product or store is not in the inventory sample. Use "
                             "get_inventory_overview to see the IDs.") from exc
    except inventory.InventoryUnavailable as exc:
        raise ToolDataError() from exc
    figures = [*_sample_figures(found), text_figure("product", "Product", product),
               count_figure("stock", f"{product}: units in stock across the stores listed",
                            sum(row.inventory_level for row in rows))]
    for n, row in enumerate(rows, start=1):
        figures += _row_figures(f"store_{n}", row)
    return figures


def _store(db: sqlite3.Connection, args: Any) -> list[Figure]:
    args = check_keys(args, {"store_id"})
    store = _id(args["store_id"], "store_id", inventory.STORE_ID, "S001")
    try:
        found, rows = inventory.stock_levels(db, store_id=store)
    except inventory.InventoryNotFound as exc:
        raise ToolInputError("That store is not in the inventory sample.") from exc
    except inventory.InventoryUnavailable as exc:
        raise ToolDataError() from exc
    # Fewest days of cover first; a product that sold nothing goes last.
    ranked = sorted(rows, key=lambda r: (r.days_of_cover is None, r.days_of_cover or 0.0, r.product_id))
    figures = [
        *_sample_figures(found),
        text_figure("store", "Store", store),
        count_figure("products", "Products recorded at the store", len(rows)),
        count_figure("stock", f"{store}: units in stock, all products", sum(r.inventory_level for r in rows)),
        count_figure("listed", "Products listed below (fewest days of cover first)", min(MAX_LISTED, len(rows))),
    ]
    for n, row in enumerate(ranked[:MAX_LISTED], start=1):
        figures += _row_figures(f"product_{n}", row)
    return figures


INVENTORY_TOOLS = (
    Tool("get_inventory_overview", "overview",
         "What the inventory sample holds: its stores, products, first and last recorded day, and "
         "total units in stock on the last day.",
         {}, _overview, note=SAMPLE_NOTE, notice=NOTICE),
    Tool("get_stock_level", "stock",
         "One product's units in stock on the sample's last recorded day, at one store, or at "
         "every store in one call when store_id is null, with units sold and ordered that day "
         "and days of cover.",
         {"product_id": {"type": "string", "description": "A product ID such as P0001."},
          "store_id": {"type": ["string", "null"], "description": "A store ID such as S001, or "
                                                                  "null for every store."}},
         _stock, note=SAMPLE_NOTE, notice=NOTICE),
    Tool("get_store_inventory", "store",
         "One store's total units in stock on the sample's last recorded day, and its products "
         "with the fewest days of cover.",
         {"store_id": {"type": "string", "description": "A store ID such as S001."}},
         _store, note=SAMPLE_NOTE, notice=NOTICE),
)
