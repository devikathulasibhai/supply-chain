"""The inventory agent's tools, over ``inventory.service`` (stock generated from the real orders).

The same agent serves the chatbot and the explanation in the Inventory page's product details.
Its status, action and quantity lookups read ``inventory.service.stock_book``, the source of
the page, so the two always show the same numbers. Every tool only reads.
"""

import sqlite3
from typing import Any

from app.modules.chat.figures import (
    Figure,
    count_figure,
    date_figure,
    decimal_figure,
    text_figure,
    units_figure,
)
from app.modules.chat.tools import Tool, ToolDataError, ToolInputError, check_keys
from app.modules.inventory import replenishment as rp
from app.modules.inventory import service as inventory
from app.modules.inventory.summary import summary

MAX_LISTED = 5
NOTICE = ("Simulated data: stock levels and stock on the way are simulated from the marketplace's "
          "real orders (units sold, prices and sellers are real). Suggestions only: nothing is "
          "ordered and no stock is changed.")
SAMPLE_NOTE = ("Stock by seller and product, generated from the real marketplace orders: units "
               "sold are real, stock levels and units ordered are simulated. Figures are for its "
               "last recorded day on or before the data date; always cite that day. Report stock "
               "as recorded; never judge a level yourself: only the status, action and quantity "
               "figures of the status lookups say whether stock is low or enough.")
STATUS_NOTE = ("Each position (a product at a seller) has one status and one suggested action, "
               "worked out by fixed rules the Inventory page uses too. Give them as they are; "
               "never work out or change a status, action, quantity or date yourself. 'summary' "
               "is a ready sentence with the key numbers that you may cite as it is.")


def _sample_figures(found: inventory.Sample) -> list[Figure]:
    return [
        date_figure("first_recorded", "Inventory: first recorded day", found.first_date),
        date_figure("last_recorded", "Inventory: last recorded day used", found.last_date),
    ]


EXAMPLE_ID = "08574b074924071f4e201e151b152b4e"


def _id(value: Any, name: str, pattern, example: str = EXAMPLE_ID) -> str:
    """An Olist ID: 32 hexadecimal characters, compared in lower case."""
    if not isinstance(value, str) or not pattern.fullmatch(value.strip().lower()):
        raise ToolInputError(f"{name} must be a 32-character Olist ID such as {example}.")
    return value.strip().lower()


def _overview(db: sqlite3.Connection, args: Any) -> list[Figure]:
    check_keys(args, set())
    try:
        found, rows = inventory.stock_levels(db)
    except inventory.InventoryUnavailable as exc:
        raise ToolDataError() from exc
    return [
        *_sample_figures(found),
        count_figure("stores", "Sellers with stock records", len(found.stores)),
        count_figure("products", "Products with stock records", len(found.products)),
        count_figure("stock", "Units in stock across all sellers on the last recorded day",
                     sum(row.inventory_level for row in rows)),
    ]


def _row_figures(prefix: str, row: inventory.StockRow) -> list[Figure]:
    return [
        text_figure(f"{prefix}_store", "Seller", row.store_id),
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
    product = _id(args["product_id"], "product_id", inventory.PRODUCT_ID)
    store = None if args["store_id"] is None else _id(args["store_id"], "store_id", inventory.STORE_ID)
    try:
        found, rows = inventory.stock_levels(db, product_id=product, store_id=store)
    except inventory.InventoryNotFound as exc:
        raise ToolInputError("There is no stock record for that product or seller.") from exc
    except inventory.InventoryUnavailable as exc:
        raise ToolDataError() from exc
    figures = [*_sample_figures(found), text_figure("product", "Product", product),
               count_figure("stock", f"{product}: units in stock across the sellers listed",
                            sum(row.inventory_level for row in rows))]
    for n, row in enumerate(rows, start=1):
        figures += _row_figures(f"store_{n}", row)
    return figures


def _store(db: sqlite3.Connection, args: Any) -> list[Figure]:
    args = check_keys(args, {"store_id"})
    store = _id(args["store_id"], "store_id", inventory.STORE_ID)
    try:
        found, rows = inventory.stock_levels(db, store_id=store)
    except inventory.InventoryNotFound as exc:
        raise ToolInputError("There is no stock record for that seller.") from exc
    except inventory.InventoryUnavailable as exc:
        raise ToolDataError() from exc
    # Fewest days of cover first; a product that sold nothing goes last.
    ranked = sorted(rows, key=lambda r: (r.days_of_cover is None, r.days_of_cover or 0.0, r.product_id))
    figures = [
        *_sample_figures(found),
        text_figure("store", "Seller", store),
        count_figure("products", "Products recorded for the seller", len(rows)),
        count_figure("stock", f"{store}: units in stock, all products", sum(r.inventory_level for r in rows)),
        count_figure("listed", "Products listed below (fewest days of cover first)", min(MAX_LISTED, len(rows))),
    ]
    for n, row in enumerate(ranked[:MAX_LISTED], start=1):
        figures += _row_figures(f"product_{n}", row)
    return figures


def _book(db: sqlite3.Connection) -> inventory.StockBook:
    try:
        return inventory.stock_book(db)
    except inventory.InventoryUnavailable as exc:
        raise ToolDataError() from exc


def _position(db: sqlite3.Connection, args: dict[str, Any]) -> tuple[inventory.StockBook, inventory.Position]:
    product = _id(args["product_id"], "product_id", inventory.PRODUCT_ID)
    store = _id(args["store_id"], "store_id", inventory.STORE_ID)
    book = _book(db)
    found = book.find(store, product)
    if found is None:
        raise ToolInputError("That product has no stock record at that seller on the stock date.")
    return book, found


def _position_figures(prefix: str, p: inventory.Position, book: inventory.StockBook,
                      full: bool) -> list[Figure]:
    a = p.assessment
    key = f"{prefix}_" if prefix else ""
    figures = [
        text_figure(f"{key}product", "Product", p.product_id),
        text_figure(f"{key}store", "Seller (location)", p.store_id),
        text_figure(f"{key}location", "Seller's state", p.location),
        text_figure(f"{key}category", "Product category", p.category_name),
        text_figure(f"{key}status", "Stock status", a.status_label),
        text_figure(f"{key}action", "Suggested action", a.action_label),
        units_figure(f"{key}available", "Available stock (units)", a.available, "unit"),
        decimal_figure(f"{key}days_left", "Days of stock left at the expected demand", a.days_left, "days")
        if a.days_left is not None else text_figure(f"{key}days_left", "Days of stock left", "N/A"),
        text_figure(f"{key}summary", "Ready sentence with the key numbers and the action", summary(p, book)),
    ]
    if a.quantity is not None:
        figures.append(units_figure(f"{key}quantity", "Suggested order quantity (units)", a.quantity, "unit"))
    if a.order_by is not None:
        figures.append(date_figure(f"{key}order_by", "Order by", a.order_by))
    if a.missing:
        figures.append(text_figure(f"{key}missing", "Missing data", ", ".join(a.missing)))
    if not full:
        return figures
    figures += [
        date_figure("stock_date", "Day the stock describes", book.stock_date),
        units_figure("on_hand", "Stock on hand (units, simulated)", p.on_hand, "unit"),
        text_figure("reserved", "Reserved stock", "Not recorded"),
        units_figure("units_sold_28", "Units sold in the 28 days to the stock date (recorded)", p.units_sold_28, "unit"),
        units_figure("incoming", "Stock on the way (units, simulated)", a.incoming_units, "unit"),
    ]
    if a.daily_demand is not None:
        figures.append(decimal_figure("daily_demand", "Expected units a day (estimate)", a.daily_demand, "units"))
    if a.lead_time is not None:
        figures.append(units_figure("lead_time", "Supplier lead time in days (estimate)", a.lead_time, "day"))
    if a.reorder_point is not None:
        figures += [decimal_figure("reorder_point", "Reorder point (units)", a.reorder_point, "units"),
                    decimal_figure("safety_stock", "Safety stock (units)", a.safety_stock, "units")]
    if p.incoming:
        figures.append(date_figure("incoming_arrives", "Last stock on the way arrives on",
                                   max(i.arrives_on for i in p.incoming)))
    if a.runs_out_on is not None:
        figures.append(date_figure("runs_out", "Stock expected to run out on", a.runs_out_on))
    return figures


def _replenishment(db: sqlite3.Connection, args: Any) -> list[Figure]:
    args = check_keys(args, {"product_id", "store_id"})
    book, p = _position(db, args)
    return _position_figures("", p, book, full=True)


def _product_demand(db: sqlite3.Connection, args: Any) -> list[Figure]:
    args = check_keys(args, {"product_id", "store_id"})
    book, p = _position(db, args)
    a = p.assessment
    figures = [
        text_figure("product", "Product", p.product_id), text_figure("store", "Seller", p.store_id),
        date_figure("stock_date", "Day the estimate starts after", book.stock_date),
        units_figure("units_sold_28", "Units sold in the 28 days to that day (recorded)", p.units_sold_28, "unit"),
        text_figure("method", "Method", "Recent average with the weekday pattern, the same standard "
                                         "method as the Expected demand section"),
    ]
    if p.expected_28 is None:
        figures.append(text_figure("missing", "Missing data", rp.MISSING_HISTORY))
    else:
        figures += [units_figure("expected_28", "Expected units in the next 28 days (estimate)", p.expected_28, "unit"),
                    decimal_figure("daily_demand", "Expected units a day (estimate)", a.daily_demand, "units")]
    return figures


def _lead_time(db: sqlite3.Connection, args: Any) -> list[Figure]:
    args = check_keys(args, {"store_id"})
    store = _id(args["store_id"], "store_id", inventory.STORE_ID)
    book = _book(db)
    found = next((p for p in book.positions if p.store_id == store), None)
    if found is None:
        raise ToolInputError("There is no stock record for that seller.")
    lead = found.assessment.lead_time
    figures = [text_figure("store", "Seller", store)]
    if lead is None:
        return figures + [text_figure("missing", "Missing data", rp.MISSING_LEAD_TIME)]
    return figures + [units_figure("lead_time", "Supplier lead time: the seller's median days from "
                                                "purchase to handover, up to the data date", lead, "day")]


STATUSES = [s.value for s in rp.URGENCY]


def _category_key(value: str, book: inventory.StockBook) -> str | None:
    wanted = value.strip().lower().replace(" ", "_")
    if not wanted:
        return None
    for key, name in book.categories:
        if wanted in (key.lower(), name.lower().replace(" ", "_")):
            return key
    raise ToolInputError("There is no stock record for that product category.")


def _list(db: sqlite3.Connection, args: Any) -> list[Figure]:
    args = check_keys(args, {"status", "category", "location", "reorder_this_week"})
    status, category, location = args["status"], args["category"], args["location"]
    if not isinstance(status, str) or (status and status not in STATUSES):
        raise ToolInputError(f"status must be one of {', '.join(STATUSES)}, or empty text for all.")
    if not isinstance(category, str) or not isinstance(location, str) \
            or not isinstance(args["reorder_this_week"], bool):
        raise ToolInputError("These inputs are not allowed.")
    book = _book(db)
    location = location.strip().upper()
    if location and location not in book.locations:
        raise ToolInputError("location must be a seller's two-letter state that has stock records.")
    found = inventory.select(book, status=status or None, category=_category_key(category, book),
                             location=location or None, reorder_this_week=args["reorder_this_week"])
    figures = [
        date_figure("stock_date", "Day the stock describes", book.stock_date),
        count_figure("matching", "Positions matching the filters", len(found.positions)),
        count_figure("listed", "Positions listed below, most urgent first", min(MAX_LISTED, len(found.positions))),
    ]
    for s, n in found.counts.items():
        figures.append(count_figure(f"count_{s.value}", f"Positions with status {rp.STATUS_LABELS[s]} "
                                                        "(with the category and location filters)", n))
    for n, p in enumerate(found.positions[:MAX_LISTED], start=1):
        figures += _position_figures(f"position_{n}", p, book, full=False)
    return figures


INVENTORY_TOOLS = (
    Tool("get_inventory_overview", "overview",
         "What the inventory holds: how many sellers and products have stock records, the first "
         "and last recorded day, and total units in stock on that last day.",
         {}, _overview, note=SAMPLE_NOTE, notice=NOTICE),
    Tool("get_stock_level", "stock",
         "One product's units in stock on the last recorded day, at one seller, or at every "
         "seller in one call when store_id is null, with units sold and ordered that day and "
         "days of cover.",
         {"product_id": {"type": "string", "description": f"An Olist product ID such as {EXAMPLE_ID}."},
          "store_id": {"type": ["string", "null"], "description": "An Olist seller ID, or null for "
                                                                  "every seller."}},
         _stock, note=SAMPLE_NOTE, notice=NOTICE),
    Tool("get_store_inventory", "store",
         "One seller's total units in stock on the last recorded day, and its products with the "
         "fewest days of cover.",
         {"store_id": {"type": "string", "description": "An Olist seller ID."}},
         _store, note=SAMPLE_NOTE, notice=NOTICE),
    Tool("list_stock_positions", "positions",
         "Stock positions (a product at a seller) by status, as the Inventory page shows them, most "
         "urgent first: how many have each status, and the first few with their status, suggested "
         "action, quantity, order-by date and days of stock left. Use it for 'which products are "
         "out of stock / low / overstocked' and, with reorder_this_week true, for 'what should I "
         "reorder this week'.",
         {"status": {"type": "string", "enum": ["", *STATUSES],
                     "description": "One status, or empty text for all."},
          "category": {"type": "string", "description": "A product category name, or empty text for all."},
          "location": {"type": "string", "description": "A seller's two-letter state, or empty text for all."},
          "reorder_this_week": {"type": "boolean", "description": "Only positions to order now, or to "
                                                                 "order soon within the next seven days."}},
         _list, note=STATUS_NOTE, notice=NOTICE),
    Tool("get_replenishment", "replenishment",
         "One product at one seller: available stock, expected demand, days of stock left, supplier "
         "lead time, stock on the way, reorder point, safety stock, status, suggested action, "
         "quantity and order-by date, with a ready summary sentence.",
         {"product_id": {"type": "string", "description": f"An Olist product ID such as {EXAMPLE_ID}."},
          "store_id": {"type": "string", "description": "An Olist seller ID."}},
         _replenishment, note=STATUS_NOTE, notice=NOTICE),
    Tool("get_product_demand_forecast", "forecast",
         "The demand forecast for one product at one seller: expected units in the 28 days after "
         "the stock date and a day, by the standard method of the Expected demand section.",
         {"product_id": {"type": "string", "description": f"An Olist product ID such as {EXAMPLE_ID}."},
          "store_id": {"type": "string", "description": "An Olist seller ID."}},
         _product_demand, note=STATUS_NOTE, notice=NOTICE),
    Tool("get_supplier_lead_time", "lead",
         "One seller's lead time: its median days from purchase to handover, up to the data date.",
         {"store_id": {"type": "string", "description": "An Olist seller ID."}},
         _lead_time, note=STATUS_NOTE, notice=NOTICE),
)
