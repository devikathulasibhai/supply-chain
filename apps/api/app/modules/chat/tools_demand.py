"""The demand agent's tools, over ``demand.service`` (recorded units) and ``outlook.service``
(the fixed 28-day forecast). ``get_expected_demand`` reads ``outlook.category_forecast``, the
numbers the overview's demand agent explains, so both give the same figures; the AI part of
that agent (its explanation) is never run here."""

import sqlite3
from typing import Any

from app.modules.chat.figures import (
    Figure,
    count_figure,
    date_figure,
    percent_figure,
    text_figure,
)
from app.modules.chat.tools import Tool, ToolDataError, ToolInputError, check_keys
from app.modules.demand import service as demand
from app.modules.outlook import service as outlook

MAX_LISTED = 5
BREAKDOWN_BY = ("category", "customer_state")


def _periods(trend: Any) -> list[Figure]:
    return [
        date_figure("period_start", "First day of the last 28 days", trend.period.start),
        date_figure("period_end", "Last day of the last 28 days (the data date)", trend.period.end),
        date_figure("previous_start", "First day of the 28 days before", trend.previous_period.start),
        date_figure("previous_end", "Last day of the 28 days before", trend.previous_period.end),
    ]


def _trend(db: sqlite3.Connection, args: Any) -> list[Figure]:
    check_keys(args, set())
    try:
        trend = demand.demand_trend(db)
    except demand.DemandError as exc:
        raise ToolDataError() from exc
    figures = [
        *_periods(trend),
        count_figure("units", "Units ordered in the last 28 days", trend.total),
        count_figure("previous_units", "Units ordered in the 28 days before", trend.previous_total),
        percent_figure("change_percent", "Change in units", trend.change_percent),
    ]
    for side, rows in (("increasing", trend.increasing), ("decreasing", trend.decreasing)):
        figures.append(count_figure(f"{side}_count", f"Categories with clearly {side} demand", len(rows)))
        for n, row in enumerate(rows[:MAX_LISTED], start=1):
            base = f"{side}_{n}"
            figures += [
                text_figure(f"{base}_name", f"Category {n} with {side} demand", row.category.name),
                count_figure(f"{base}_units", f"{row.category.name}: units in the last 28 days", row.units),
                count_figure(f"{base}_previous_units", f"{row.category.name}: units in the 28 days before",
                             row.previous_units),
                percent_figure(f"{base}_change_percent", f"{row.category.name}: change in units",
                               row.change_percent),
            ]
    return figures


def _category(db: sqlite3.Connection, args: Any) -> list[Figure]:
    args = check_keys(args, {"category"})
    if not isinstance(args["category"], str) or not args["category"].strip():
        raise ToolInputError("category must be a product category name.")
    try:
        key = demand.resolve_category_key(db, args["category"])
        found = demand.category_demand(db, key)
    except demand.CategoryNotFound as exc:
        raise ToolInputError("There is no such product category. Use an English name such as "
                             "bed_bath_table.") from exc
    except (demand.DemandError, sqlite3.Error) as exc:
        raise ToolDataError() from exc
    return [
        text_figure("category", "Category", found.category.name),
        *_periods(found),
        count_figure("units", f"{found.category.name}: units ordered in the last 28 days", found.total),
        count_figure("previous_units", f"{found.category.name}: units ordered in the 28 days before",
                     found.previous_total),
        percent_figure("change_percent", f"{found.category.name}: change in units", found.change_percent),
    ]


def _forecast(db: sqlite3.Connection, args: Any) -> list[Figure]:
    """The overview's "Expected demand" numbers: ``outlook.category_forecast``, which the
    overview's section and its demand agent show, so the chatbot gives the same figures."""
    args = check_keys(args, {"category", "customer_state"})
    category, state = args["category"], args["customer_state"]
    if not isinstance(category, str) or not isinstance(state, str):
        raise ToolInputError("category and customer_state must be text; use an empty text for all.")
    state = state.strip().upper()
    if state and not (len(state) == 2 and state.isalpha()):
        raise ToolInputError("customer_state must be a two-letter state such as SP, or empty for all.")
    try:
        key = demand.resolve_category_key(db, category) if category.strip() else None
        found = outlook.category_forecast(db, outlook.Scope(customer_state=state or None, category=key))
    except demand.CategoryNotFound as exc:
        raise ToolInputError("There is no such product category. Use an English name such as "
                             "bed_bath_table, or uncategorised.") from exc
    except (outlook.OutlookError, demand.DemandError, sqlite3.Error) as exc:
        raise ToolDataError() from exc
    figures = [
        date_figure("as_of", "Forecast made on (the data date)", found.data_date),
        date_figure("ordered_start", "Units ordered: first day", found.ordered_period.start),
        date_figure("ordered_end", "Units ordered: last day (the data date)", found.ordered_period.end),
        date_figure("period_start", "Forecast: first day", found.period.start),
        date_figure("period_end", "Forecast: last day", found.period.end),
        text_figure("method", "Forecast method", found.method_label),
        count_figure("last_28_units", "Units ordered in the 28 days up to the data date", found.units_ordered),
        count_figure("units", "Forecast: units expected in the 28 days (all categories)", found.expected),
        count_figure("categories", "Categories with units in the 56 days to the data date", len(found.categories)),
        count_figure("low_confidence", "Categories with low confidence (fewer than "
                                       f"{found.low_confidence_units} units in the 56 days)",
                     sum(row.confidence == "low" for row in found.categories)),
    ]
    if state:
        figures.append(text_figure("customer_state", "Customer state", state))
    for n, row in enumerate(found.categories[:MAX_LISTED], start=1):
        base = f"category_{n}"
        figures += [
            text_figure(f"{base}_name", f"Category {n} by expected demand", row.name),
            count_figure(f"{base}_units_ordered", f"{row.name}: units ordered in the 28 days", row.units_ordered),
            count_figure(f"{base}_expected", f"{row.name}: forecast units in the 28 days", row.expected),
            percent_figure(f"{base}_percent", f"{row.name}: share of the forecast", row.percent),
            text_figure(f"{base}_confidence", f"{row.name}: confidence", row.confidence),
        ]
    return figures


def _change(db: sqlite3.Connection, args: Any) -> list[Figure]:
    args = check_keys(args, {"by"})
    if args["by"] not in BREAKDOWN_BY:
        raise ToolInputError("by must be category or customer_state.")
    by = args["by"]
    try:
        found = outlook.change_breakdown(db, by)
    except (outlook.OutlookError, sqlite3.Error) as exc:
        raise ToolDataError() from exc
    what = "category" if by == "category" else "customer state"
    figures: list[Figure] = []
    for side, word, rows in (("rise", "Rise", found.rises), ("fall", "Fall", found.falls)):
        for n, row in enumerate(rows[:MAX_LISTED], start=1):
            base = f"{side}_{n}"
            figures += [
                text_figure(f"{base}_name", f"{word} {n} by {what}", row.name),
                count_figure(f"{base}_units", f"{row.name}: units in the last 28 days", row.units),
                count_figure(f"{base}_previous_units", f"{row.name}: units in the 28 days before",
                             row.previous_units),
                count_figure(f"{base}_change_units", f"{row.name}: change in units", row.change_units),
            ]
    return figures


DEMAND_TOOLS = (
    Tool("get_demand_trend", "trend",
         "Units ordered in the last 28 days up to the data date against the 28 days before, and "
         "the product categories whose demand is clearly increasing or decreasing.",
         {}, _trend,
         note="A unit is one order item, counted on its purchase day, cancelled orders included. "
              "A category is listed only when the change is at least twenty units, at least "
              "fifteen percent and unlikely to be chance."),
    Tool("get_category_demand", "category",
         "One product category's units ordered in the last 28 days against the 28 days before.",
         {"category": {"type": "string", "description": "English category name, such as "
                                                        "bed_bath_table, or uncategorised."}},
         _category),
    Tool("get_expected_demand", "forecast",
         "The FORECAST of units for the 28 days after the data date, in total and for the product "
         "categories with the highest expected demand, each with its units ordered, share and "
         "confidence: the same numbers as the overview's Expected demand section. A fixed "
         "method; this is an estimate, not recorded sales.",
         {"category": {"type": "string", "description": "English category name, such as "
                                                        "bed_bath_table, or uncategorised; empty "
                                                        "for all categories."},
          "customer_state": {"type": "string", "description": "Two-letter customer state such as "
                                                              "SP; empty for all states."}},
         _forecast,
         notice="Expected demand is a forecast from the recent average, not recorded sales.",
         note="Every figure labelled Forecast is an estimate: always call it a forecast. The "
              "forecast covers 28 days, not a calendar month. The total is the sum of the "
              "categories. Low confidence means a category had too little sales history."),
    Tool("get_demand_change", "change",
         "The largest rises and falls in units between the last 28 days and the 28 before, by "
         "product category or by customer state.",
         {"by": {"type": "string", "enum": list(BREAKDOWN_BY)}}, _change),
)
