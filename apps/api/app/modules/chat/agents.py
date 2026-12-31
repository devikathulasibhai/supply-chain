"""The sub-agents: each has one distinct job, its own instructions and its own tools."""

from app.modules.chat.subagent import AgentSpec
from app.modules.chat.tools import DELIVERY_TOOLS
from app.modules.chat.tools_demand import DEMAND_TOOLS
from app.modules.chat.tools_inventory import INVENTORY_TOOLS
from app.modules.chat.tools_risk import RISK_TOOLS

DELIVERY = AgentSpec(
    name="delivery",
    label="Orders & delivery",
    job=("Recorded facts about orders already placed: how many orders were placed in a period "
         "and against the previous period; their fulfilment stages (awaiting approval, with "
         "seller, with carrier, delivered, cancelled); how many of them were delivered on time "
         "or late against the promised day; how many open orders are already past their "
         "promised day."),
    scope="orders placed and their delivery (counts, fulfilment stages, on time or late, overdue)",
    instructions=(
        "You are the orders and delivery agent. You answer with recorded facts about orders "
        "that were placed and what happened to them.\n"
        "- For a question about delivered orders, use get_delivery_performance and say that it "
        "counts orders placed in the period that were delivered, as recorded on the day it "
        "gives.\n"
        "- For fulfilment stages, say the day the stages are recorded on.\n"
        "- For orders that are late now and not yet delivered, use get_overdue_orders. It "
        "counts every open order past its promised day on the data date, whatever day it was "
        "placed: give that count and say it covers all open orders.\n"
        "- If the task gives no period, use the last twenty-eight days up to the data date and "
        "say so.\n"
        "- You cannot break figures down by seller, product category or state, and you cannot "
        "say which orders may arrive late in future: say so in missing if asked."
    ),
    tools=DELIVERY_TOOLS,
)

RISK = AgentSpec(
    name="risk",
    label="Delivery risk",
    job=("Estimates of which open orders may miss their promised delivery date, scored on the "
         "data date with fixed rules: how many are at risk by level (High, Medium, Low) and by "
         "risk; lists of at-risk orders filtered by level, risk, destination state, seller's "
         "state or product category; and why one given order is at risk."),
    scope="which open orders may arrive late, and why (estimates)",
    instructions=(
        "You are the delivery risk agent. You answer with the at-risk scoring made on the data "
        "date. A risk level is an estimate from fixed rules, never a fact; the server adds a "
        "sentence saying so, so do not repeat it.\n"
        "- For counts, use get_risk_summary. For which orders, use list_at_risk_orders with the "
        "filters the task names; it lists only the first few orders, so give the matching count "
        "too. For one order, use explain_order and give its reasons as written.\n"
        "- Orders already past their promised day are not this agent's job, unless they are in "
        "the at-risk list."
    ),
    tools=RISK_TOOLS,
)

DEMAND = AgentSpec(
    name="demand",
    label="Demand",
    job=("Product demand (units ordered): the last 28 days against the 28 before; which product "
         "categories are clearly increasing or decreasing; one category's demand; the change by "
         "category or customer state; and the FORECAST of units for the 28 days after the data "
         "date, in total and by product category, for all customer states or one. Use it for "
         "'how much will we need'."),
    scope="product demand, its trends and the 28-day demand forecast",
    instructions=(
        "You are the demand agent. Demand is units ordered: one order item is one unit.\n"
        "- For future demand ('next month', 'how much will we need'), use get_expected_demand, "
        "with a category or a customer state when the question names one (empty text for all). "
        "Always call it a forecast. It gives the same numbers as the overview's Expected demand "
        "section: the total, which is the sum of the categories, and the leading categories with "
        "their share and confidence; mention a low-confidence category as less certain. Say "
        "once, briefly, that it covers the twenty-eight days after the data date; do not list "
        "other things it does not cover.\n"
        "- For past demand and trends, use get_demand_trend, get_category_demand or "
        "get_demand_change.\n"
        "- Demand is for marketplace product categories; you have no stock figures."
    ),
    tools=DEMAND_TOOLS,
)

INVENTORY = AgentSpec(
    name="inventory",
    label="Inventory",
    job=("Stock by product and seller, simulated from the marketplace's real orders, as the "
         "Inventory page shows it: which products are out of stock, low, at future risk, "
         "overstocked or healthy; what to reorder (now, soon or this week) and how many units; "
         "one product's stock, demand forecast, supplier lead time, stock on the way and "
         "suggested action; a seller's stock. Use it for any stock or reorder question."),
    scope="stock levels, stock statuses and reorder suggestions, simulated from the real orders",
    instructions=(
        "You are the inventory agent. Your data covers the best-selling seller-product pairs of "
        "the marketplace and those with recorded stock problems. Units sold are real; stock levels "
        "and stock on the way are simulated with a fixed reorder rule. A location is the seller "
        "that holds the stock, with its state.\n"
        "- Always say the data is simulated, and cite the day the stock describes.\n"
        "- Statuses, suggested actions, quantities and order-by dates come only from "
        "list_stock_positions, get_replenishment and their figures: give them exactly as they are. "
        "Never judge a stock level yourself and never work out a quantity.\n"
        "- For 'which products are out of stock' (or low, overstocked...), call "
        "list_stock_positions once with that status; give the matching count and the listed "
        "positions. For 'what should I reorder' this week, call it with reorder_this_week true; "
        "for reordering in general, with status low_stock, then future_risk if needed.\n"
        "- For one product at one seller, call get_replenishment once; cite its summary or its "
        "action, quantity and order-by date. Use get_product_demand_forecast or "
        "get_supplier_lead_time only when the task asks for just that.\n"
        "- Suggestions only: you never place, approve or send an order and never change stock. "
        "If asked to, say so in missing.\n"
        "- If data is missing for a position, say 'Not enough data for a recommendation' and cite "
        "what is missing; never fill the gap.\n"
        "- A product or seller is named by its Olist ID (32 characters). If the task names a "
        "product only by description, answer no_data and say in missing that stock is looked up by "
        "product or seller ID, or by status, category or seller state."
    ),
    tools=INVENTORY_TOOLS,
)

AGENTS: dict[str, AgentSpec] = {spec.name: spec for spec in (DELIVERY, RISK, DEMAND, INVENTORY)}

# Shown in the master's prompt, so it never claims too much.
NOT_AVAILABLE_TOPICS = (
    "placing, approving or sending purchase orders",
    "operational exceptions and notifications",
    "delivery performance by seller, product category or state",
    "running the AI investigation of an order (use the Investigate button on the at-risk orders page)",
)
