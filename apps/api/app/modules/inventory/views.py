"""Positions as API responses. Every value is copied from ``replenishment.assess``."""

import math

from app.modules.inventory import replenishment as rp
from app.modules.inventory import schemas
from app.modules.inventory.service import SIMULATED_NOTE, Position, Selection, StockBook
from app.modules.inventory.summary import days, summary, units, why_no_order
from app.modules.risks.service import DATA_DATE

NOT_RECORDED = "Not recorded"
SUGGESTION_ONLY = "Suggestion only. Nothing is ordered and no stock is changed."


def status_count(status: rp.Status, count: int) -> schemas.StatusCount:
    return schemas.StatusCount(status=status.value, label=rp.STATUS_LABELS[status], count=count)


def limits(book: StockBook) -> schemas.Limits:
    lim = book.limits
    return schemas.Limits(cover_days=lim.cover_days, lookahead_days=lim.lookahead_days,
                          overstock_days=lim.overstock_days, safety_factor=lim.safety_factor,
                          order_soon_days=lim.order_soon_days)


def _row_fields(p: Position, book: StockBook) -> dict:
    a = p.assessment
    return dict(
        store_id=p.store_id, product_id=p.product_id,
        category=schemas.Category(key=p.category_key, name=p.category_name), location=p.location,
        available=a.available, expected_28=p.expected_28,
        daily_demand=None if a.daily_demand is None else round(a.daily_demand, 2),
        days_left=a.days_left, status=a.status.value, status_label=a.status_label,
        action=a.action.value, action_label=a.action_label, quantity=a.quantity,
        order_by=a.order_by, missing=list(a.missing), summary=summary(p, book),
    )


def row(p: Position, book: StockBook) -> schemas.PositionRow:
    return schemas.PositionRow(**_row_fields(p, book))


def inventory_list(book: StockBook, selection: Selection, page: int) -> schemas.InventoryList:
    size = book.limits.page_size
    pages = max(1, math.ceil(len(selection.positions) / size))
    page = min(max(1, page), pages)
    shown = selection.positions[(page - 1) * size: page * size]
    all_counts = {s: 0 for s in rp.URGENCY}
    for p in book.positions:
        all_counts[p.assessment.status] += 1
    return schemas.InventoryList(
        data_date=DATA_DATE, stock_date=book.stock_date, simulated_note=SIMULATED_NOTE,
        coverage=schemas.Coverage(products=len({p.product_id for p in book.positions}),
                                  locations=len({p.store_id for p in book.positions}),
                                  positions=len(book.positions)),
        counts=[status_count(s, n) for s, n in selection.counts.items()],
        matching=len(selection.positions), page=page, page_size=size, pages=pages,
        filters=schemas.FilterOptions(
            statuses=[status_count(s, n) for s, n in all_counts.items()],
            categories=[schemas.Category(key=k, name=n) for k, n in book.categories],
            locations=book.locations),
        limits=limits(book),
        positions=[row(p, book) for p in shown],
    )


def detail(p: Position, book: StockBook) -> schemas.PositionDetail:
    a = p.assessment
    lim = book.limits
    inputs = [
        schemas.Input(name="Stock on hand", value=units(p.on_hand), source="Simulated"),
        schemas.Input(name="Reserved stock", value=NOT_RECORDED, source="Recorded"),
        schemas.Input(name="Units sold, last 28 days", value=units(p.units_sold_28), source="Recorded"),
        schemas.Input(name="Expected demand, next 28 days",
                      value=NOT_RECORDED if p.expected_28 is None else units(p.expected_28),
                      source="Estimate"),
        schemas.Input(name="Supplier lead time",
                      value=NOT_RECORDED if a.lead_time is None else days(a.lead_time), source="Estimate"),
        schemas.Input(name="Stock on the way", value=units(a.incoming_units), source="Simulated"),
    ]
    parts: list[schemas.QuantityPart] = []
    if a.quantity is not None:
        parts = [
            schemas.QuantityPart(label=f"Expected demand for {days(a.lead_time + lim.cover_days)} "
                                       f"({days(a.lead_time)} lead time + {days(lim.cover_days)})",
                                 units=a.cover_demand),
            schemas.QuantityPart(label="Safety stock", units=a.safety_stock),
            schemas.QuantityPart(label="Available stock", units=-a.available),
            schemas.QuantityPart(label="Stock on the way", units=-a.incoming_units),
        ]
    return schemas.PositionDetail(
        **_row_fields(p, book), stock_date=book.stock_date, simulated_note=SIMULATED_NOTE,
        on_hand=p.on_hand, reserved=None, units_sold_28=p.units_sold_28, lead_time=a.lead_time,
        lead_demand=a.lead_demand, cover_demand=a.cover_demand, safety_stock=a.safety_stock,
        reorder_point=a.reorder_point,
        incoming=[schemas.IncomingStock(ordered_on=i.ordered_on, arrives_on=i.arrives_on, units=i.units)
                  for i in p.incoming],
        incoming_units=a.incoming_units, runs_out_on=a.runs_out_on, inputs=inputs,
        quantity_parts=parts, quantity_before_rounding=a.quantity_before_rounding,
        why_no_order=why_no_order(p, book), limits=limits(book),
    )
