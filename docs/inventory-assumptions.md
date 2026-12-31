# Inventory: data, formulas, limits and assumptions

This page lists what the Inventory page, the inventory agent and the chatbot's stock answers rest on: which data is real, which is generated, the formulas, the limits and what is missing. Every screen that shows stock says "Simulated data". The page shows a short version under "How these figures are worked out".

Code: `apps/api/app/modules/inventory/` (`replenishment.py` holds the rules, `service.py` reads the data), the limits in `apps/api/app/core/config.py: InventoryLimits`.

## 1. The data

The Olist dataset has orders but no stock, purchase orders or supplier records. The stock data is generated from the real orders by `apps/api/app/db/inventory_generator.py` (`npm run data:generate-inventory`, then `npm run data:import`).

| Item | Real or generated | How it is produced |
|---|---|---|
| Products, sellers, categories, sellers' states | Real | The Olist IDs and categories (English names). |
| Units sold per day | Real | The pair's order items on their purchase day; cancelled and unavailable orders left out. |
| Which pairs have stock records | Chosen | Every seller-product pair with an order reviewed as out of stock or with status `unavailable`, then the best sellers (at most 200) while the file stays within 100,000 rows: 228 pairs, 141 sellers, 226 products. |
| Stock on hand | **Simulated** | A fixed reorder rule with no randomness: real sales take stock down; when stock plus stock on order reaches the reorder point, enough is ordered to reach 14 more days of sales; it arrives one lead time later. A stock-out review sets that day's stock to 0. The same orders always give the same stock. |
| Units ordered (stock on the way) | **Simulated** | The orders the same rule places. |
| Reserved stock | Not recorded | Treated as 0. |
| Purchase orders, supplier records | Not recorded | The seller holds the stock and reorders it; there is no separate supplier. |
| Weather | Not recorded | "Not recorded" in the data. |

## 2. Positions and the date

- A **position** is one product at one seller. A **location** is the seller that holds the stock, shown with its state; the location filter is by the seller's state. Issue #19 proposed four regional hubs (D15); the data has none.
- Everything is worked out for the data date, **30 June 2026** (`DATA_DATE`), as the at-risk orders and the demand forecast are. Only data on or before that day is used. A pair is listed only if it has a stock record on that day (219 on the current data).
- Products and sellers with no stock record are not listed as "No record" rows; the page says how many products and locations are tracked.

## 3. Formulas

Every part is rounded to one decimal place before it is used, so the sums shown add up.

| Figure | Formula | Label |
|---|---|---|
| Available stock | stock on hand − reserved stock (not recorded, so the stock on hand) | Simulated |
| Expected demand (28 days) | The standard demand estimate, the same method as the overview's Expected demand section (the 56-day average with the weekday pattern), on the position's own units sold in the 56 days to the data date | Estimate |
| Expected daily demand | expected demand (28 days) ÷ 28 | Estimate |
| Days of stock left | available stock ÷ expected daily demand; "N/A" when the demand is 0 | Estimate |
| Lead time | The seller's median days from purchase to handover to the carrier, over its orders placed and handed over on or before the data date, rounded up, kept between 2 and 14 days | Estimate |
| Stock on the way | Units ordered on or before the data date that arrive after it; each arrives one lead time after its order day | Simulated |
| Safety stock | safety factor (1.65) × the spread (standard deviation) of the last 28 days' daily units sold × √lead time: about a 95% chance of not running out | Estimate |
| Reorder point | expected daily demand × lead time + safety stock | Estimate |
| Suggested quantity | expected daily demand × (lead time + 30 days) + safety stock − available stock − stock on the way, rounded up, at least 0 | Estimate |
| Order-by date | The first day the stock, falling by the expected daily demand and rising on each arrival, is at or below the reorder point; the data date when it already is | Estimate |
| Run-out date | The first day that stock reaches 0, counting arrivals | Estimate |

## 4. Status, in this order

| Status | When |
|---|---|
| Out of stock | Available stock is 0 |
| Not enough data | No lead time, or fewer than 28 recorded days before the data date (no demand history). Added because such a position cannot honestly be judged Low, Future risk or Healthy. |
| Low stock | Available stock is at or below the reorder point |
| Future risk | Stock on the way arrives after the stock is expected to run out, or available stock + stock arriving within 30 days − 30 days of expected demand is below the reorder point |
| Overstocked | More than 90 days of stock left, or stock with no expected demand |
| Healthy | Everything else |

"Most urgent first" sorts by Out of stock, Low stock, Future risk, Not enough data, Overstocked, Healthy, then by fewest days of stock left.

## 5. Suggested action

| Action | When |
|---|---|
| Order now | Out of stock or Low stock with a quantity above 0; Future risk whose order-by date is the data date |
| Order soon | Future risk with a quantity above 0 and a later order-by date |
| Wait for incoming stock | Out of stock, Low stock or Future risk with a quantity of 0 and stock on the way |
| Reduce or pause ordering | Overstocked |
| No action needed | Healthy, or a quantity of 0 with nothing on the way |
| Not enough data for a recommendation | A lead time or the demand history is missing; the missing item is named and no quantity or date is shown |

"Reorder this week" (the chatbot) means Order now, or Order soon with an order-by date within 7 days.

## 6. Limits

All in `InventoryLimits` (`apps/api/app/core/config.py`). Each can be changed with an environment variable `INVENTORY_<NAME>`, for example `INVENTORY_OVERSTOCK_DAYS=120`; an invalid value is ignored.

| Limit | Default | Used for |
|---|---|---|
| `cover_days` | 30 | Days of demand after the lead time that the quantity covers |
| `lookahead_days` | 30 | Future risk look-ahead |
| `overstock_days` | 90 | Overstocked |
| `safety_factor` | 1.65 | Safety stock (about 95%) |
| `spread_days` | 28 | Days the sales spread is taken over |
| `min_history_days` | 28 | Fewer recorded days: no demand history |
| `min_lead_days`, `max_lead_days` | 2, 14 | Lead time range |
| `order_soon_days` | 7 | "This week" |
| `page_size` | 25 | Positions per page |

## 7. The inventory agent

- One agent: the chatbot's Inventory sub-agent. It serves the chatbot and the explanation in a product's details. It reads only, with fixed lookups: stock, the stock list by status, one position's replenishment figures, the product's demand forecast and the seller's lead time. All of them read the same calculations as the page.
- It writes only `{key}` placeholders; the server fills in every number and rejects a reply with any other digit. In the details, an explanation is shown only if it cites the position's action (and quantity when an order is suggested) and only figures of that position. It is labelled "AI-generated". The steps are always the same, so a fixed template could write the reason; an agent was asked for.
- Limits: 6 lookups, 5 model calls, 20 seconds. When the AI is not set up, fails or a check fails, the details still show every number with "The inventory explanation is not available right now." A position with missing data gets the fixed "Not enough data for a recommendation" sentence without AI.
- Sent to OpenAI: the position's figures (simulated stock, demand, lead time, stock on the way, reorder point, quantity, dates, status, action), the category name, the seller's state, and the product and seller IDs, as the chatbot already sends. No customer data, cities, review text, prices or secrets.
- It only suggests: it never places, approves or sends an order and never changes stock. Nothing is saved.

## 8. Known gaps

- Lead times are worked out from orders up to the data date; the stock simulation used each seller's orders over the whole data (and 14 days when there were none), so a simulated arrival date can differ from the one shown by a day or two.
- Five positions belong to sellers with no handover recorded up to the data date, and two have under 28 days of history: they read "Not enough data".
- On the current data no position is out of stock on 30 June 2026; the stock-outs from reviews fall on other days.
- Many positions sold nothing recently, so about half are Overstocked.
