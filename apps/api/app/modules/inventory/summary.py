"""Plain-language wording for one position, written by the server from its assessment (no AI).

The same sentences appear on the page, in the product details and in the chatbot's lookups,
and are the fallback when the inventory agent's explanation is not available.
"""

from datetime import date

from app.modules.inventory import replenishment as rp
from app.modules.inventory.service import Position, StockBook


def units(n: int | float) -> str:
    value = f"{n:,}" if isinstance(n, int) else f"{n:,.1f}"
    return f"{value} unit" if n == 1 else f"{value} units"


def days(n: int | float) -> str:
    return f"{n} day" if n == 1 else f"{n} days"


def long_date(day: date) -> str:
    return f"{day.day} {day:%B %Y}"


def cover(a: rp.Assessment) -> str:
    """'about 4 days of stock', or 'no expected demand'."""
    if a.days_left is None:
        return "no expected demand"
    if a.days_left < 1:
        return "less than a day of stock"
    whole = int(a.days_left + 0.5)
    return f"about {days(whole)} of stock"


def summary(position: Position, book: StockBook) -> str:
    """One or two sentences with the key numbers and the suggested action."""
    a = position.assessment
    if a.action is rp.Action.NOT_ENOUGH_DATA:
        return f"Not enough data for a recommendation. Missing: {', '.join(a.missing)}."
    left = f"{units(a.available)} left" if a.available else "No units in stock"
    lead = f"Supplier takes {days(a.lead_time)}." if a.lead_time is not None else ""
    if a.action in (rp.Action.ORDER_NOW, rp.Action.ORDER_SOON):
        when = "now" if a.action is rp.Action.ORDER_NOW else f"by {long_date(a.order_by)}"
        return f"{left}, {cover(a)}. {lead} Order {units(a.quantity)} {when}."
    if a.action is rp.Action.WAIT_FOR_INCOMING:
        last = max(item.arrives_on for item in position.incoming)
        text = (f"{left}, {cover(a)}. {units(a.incoming_units)} on the way, arriving by "
                f"{long_date(last)}, cover the need: wait for incoming stock.")
        if a.runs_out_on is not None and a.runs_out_on < last:
            text += " Stock may run out before it arrives."
        return text
    if a.action is rp.Action.REDUCE_OR_PAUSE:
        if a.days_left is None:
            return f"{units(a.available)} in stock and no expected demand. Reduce or pause ordering."
        return (f"{units(a.available)} in stock, {cover(a)}, more than "
                f"{days(book.limits.overstock_days)}. Reduce or pause ordering.")
    if a.status is rp.Status.HEALTHY:
        return (f"{left}, {cover(a)}. Stock stays above the reorder point of {units(a.reorder_point)} "
                f"for the next {days(book.limits.lookahead_days)}. No action needed.")
    if a.days_left is None:
        return f"{left} and no expected demand. No action needed."
    return f"{left}, {cover(a)}. No order is needed. No action needed."


def why_no_order(position: Position, book: StockBook) -> str | None:
    """For a position with no order suggested: why (IN-05 AC5). None when an order is suggested."""
    a = position.assessment
    if a.action in (rp.Action.ORDER_NOW, rp.Action.ORDER_SOON, rp.Action.NOT_ENOUGH_DATA):
        return None
    if a.status is rp.Status.OVERSTOCKED:
        if a.days_left is None:
            return "There is stock and no expected demand, so ordering more would only add to it."
        return (f"The stock lasts {a.days_left:.1f} days at the expected demand, more than "
                f"{days(book.limits.overstock_days)}.")
    if a.action is rp.Action.WAIT_FOR_INCOMING:
        return "The stock on the way already covers the lead time, the next "\
               f"{days(book.limits.cover_days)} and the safety stock."
    return (f"Available stock and stock on the way cover the lead time, the next "
            f"{days(book.limits.cover_days)} and the safety stock.")
