---
intent_id: IN-01
title: Inventory visibility and replenishment support
status: intent-review
version: 0.1
owner:
created: 2026-12-31
last_updated: 2026-12-31
spec: null
issue: 20
parent: null
depends_on: []
related_docs:
  - constitution.md
  - CLAUDE.md
  - docs/architecture.md
  - docs/domain.md
  - https://github.com/devikathulasibhai/supply-chain/issues/19  # Inventory visibility and replenishment (section 3.3 of the brief): the scope of this story, decisions D15–D18
  - https://github.com/devikathulasibhai/supply-chain/issues/20  # IN-01 View stock by product and location: the ID and issue of this story
  - https://github.com/devikathulasibhai/supply-chain/issues/21  # IN-02 Statuses: folded into this story (§14 OQ-01)
  - https://github.com/devikathulasibhai/supply-chain/issues/22  # IN-03 Run-out timing: folded into this story
  - https://github.com/devikathulasibhai/supply-chain/issues/23  # IN-04 Suggested replenishment: folded into this story
  - https://github.com/devikathulasibhai/supply-chain/issues/24  # IN-05 Reasons: folded into this story
  - https://github.com/devikathulasibhai/supply-chain/issues/25  # IN-06 Assumptions: folded into this story
  - https://github.com/devikathulasibhai/supply-chain/issues/12  # Supply chain overview: decisions D5 (stock source) and D6 (low and high limits)
  - tasks/work/OV-04/OV-04/intent.md                              # BR21 (v0.6, done): the data date D
  - tasks/work/OV-08/intent.md                                    # BR112 (v0.7): the standard demand estimate this story reuses
  - tasks/work/OV-04/DR-07/intent.md                              # BR84, BR85, BR90 (v0.11): agent limits, untrusted text, AI fallback
---

# Inventory visibility and replenishment support — Intent

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. -->

| Intent status | What the agent may do |
|---|---|
| `draft` / `intent-review` | Help write and refine this intent. Do not create a spec. Do not write code. |
| `intent-approved` | Create `docs/specs/<id>_spec.md`, link it in `spec:`, set status `in-delivery`. Do not edit §§1–13. |
| `in-delivery` | Read-only, except §14 (Open questions and decisions) and §16 (Change log). |
| `done` / `rejected` / `on-hold` | No changes. |

1. Never approve Gate 1. Never set `intent-approved` or `done`. Never fill in an approver, a decision or an `owner`.
2. Write what and why only. No implementation detail: no design, technology, data structures or code.
3. Any change to scope, a business rule or an acceptance criterion comes back to this intent: record it in §14, then set status `intent-review`.
4. Never invent requirements. Where this intent is silent, apply §9; if that is not enough, raise a question in §14 with your best matching assumption, and mark the assumption wherever it is used.
5. **Assume visibly, never silently** (constitution.md §5). If anything is unclear, missing or conflicting, raise an open question with your best matching assumption (status `assumed`) and carry on. Stop only for the cases in constitution.md §5.3, which stay `open`.

(Paths: this story's spec goes in `tasks/work/IN-01/spec.md`, per constitution.md §4.1, not `docs/specs/`.)

## 1. Summary

| Field | Value |
|---|---|
| Problem | An operations user cannot see stock at all. The stock data exists (simulated from the real orders), but only the chatbot can read it, one product or seller at a time, and it is told never to say whether a level is low or high. Nobody can see which products are out of stock, which will run out, or how much to reorder (issue #19, Goal). |
| Outcome | An Inventory page lists every product at every location with its available stock, expected demand, days of stock left, one status, a suggested action and a suggested quantity, worked out by fixed rules, with counts by status, search, filters and the most urgent first. Opening a product shows how its numbers were reached and, only then, a short explanation written by an inventory agent and labelled "AI-generated". The chatbot answers stock questions with the same numbers. Every screen says the stock is simulated. Nothing is ordered and no data changes. |
| Priority | P1 (§14 OQ-16). |
| Size | L (§14 OQ-16). |

## 2. Primary objective

An operations user can tell, in one place, which products need stock and how much to order (issue #19, Goal; IN-04 User story). Baseline: no screen shows any stock status or suggestion (§4). Target: for the data date `D` (30 June 2026), the Inventory page gives every recorded product and location exactly one status and a suggested action and quantity, or "Not enough data for a recommendation" with what is missing; and the page, the product's explanation and the chatbot give the same numbers for the same product (BR140, BR151).

## 3. Target persona

| Type | Actor | Role | Goal | What they already know |
|---|---|---|---|---|
| Primary | Operations user | Watches stock and decides what to reorder | See which products are out of stock, low or at risk, and get a reasonable quantity to order that they can check | The overview, the at-risk orders page and the chatbot; what a reorder point and a lead time are, roughly |
| Secondary | Reviewer of the solution | Checks what is real and what is assumed | Find every assumption and every simulated figure in one list | The brief's rule that added data and assumptions are clearly identified (IN-06) |

## 4. Context and current state

Checked against the repository, the GitHub issues and `data/olist.db` (read-only) on 2026-12-31. `D` = 30 June 2026 (OV-04 BR21, v0.6).

| Aspect | Current state | Source |
|---|---|---|
| Stock data | One record per seller, product and day, generated from the real orders: 228 seller-product pairs, 141 sellers, 226 products, 32 categories, 4 October 2024 to 17 October 2026, 99,654 records. Units sold, prices, categories and the seller's state are real. Stock levels and units ordered are **simulated** by a fixed reorder rule with no randomness. On `D`, 219 pairs have a record, with 1,479 units in stock in all. | CLAUDE.md; `app/db/inventory_generator.py`; `data/olist.db` |
| Locations | A "location" in the data is the seller (the "store"), with the seller's state as its region (12 states; 157 of the 219 pairs are in SP). Issue #19 proposed four regional hubs (D15); no hub exists in the data (§14 OQ-03). | `data/olist.db`; issue #19 |
| Reserved stock | Not recorded anywhere. | verified absent |
| Lead time | Not stored. The simulation uses the seller's median days from purchase to handover to the carrier, 2 to 14 days. Up to `D`, 5 of the 219 pairs belong to sellers with no handover recorded, so they have no lead time. | `inventory_generator.py: lead_time`; `data/olist.db` |
| Stock on the way | Not stored as purchase orders. The simulation records the units ordered each day; each order arrives one lead time later. On `D`, 8 pairs have units ordered that have not yet arrived. | `inventory_generator.py: pair_rows`; `data/olist.db` |
| Suppliers | There is no supplier record. In this data the seller is the one who holds the stock and reorders it; the `suppliers` and `products` code areas are empty. | `app/modules/suppliers/` (empty); domain.md §4.3 |
| Demand estimate | The "Expected demand" section (OV-08) estimates units for the 28 days after `D` by the standard method (OV-08 BR112, v0.7: a recent average with a weekday pattern), by product category, without AI. The demand agent then only explains it. No estimate exists per product and seller. | CLAUDE.md; OV-08 intent v0.7 |
| Chatbot | The ORBI chatbot has an Inventory sub-agent that reads stock by product ID or seller ID and days of cover at the last 28 days' average sales. It is told never to call a level low, high or enough, and gives no status, suggestion or list by status. | `app/modules/chat/agents.py: INVENTORY`, `tools_inventory.py` |
| Inventory page | The menu shows "Inventory" dimmed; it opens nothing. | `apps/web/src/components/AppLayout.tsx` |
| What the requested rules give today (agent's check, not a rule) | Applying §8's rules to the 219 pairs on `D`: Out of stock 0, Low stock 4, Future risk 77, Overstocked 105 (most of them sold nothing recently), Healthy 28; the 5 pairs without a lead time cannot be fully judged (§14 OQ-06). | `data/olist.db`, 2026-12-31 |
| AI in the application | Used only by the review evidence (DR-06), the investigation agent (DR-07), the demand agent (OV-08) and the chatbot, each with limits on lookups and time, data treated as data, and a fallback message when AI is unavailable (DR-07 BR84, BR85, BR90). | CLAUDE.md |
| Identity | One optional sign-in account; when it is on, every page needs it. There are no roles. | CLAUDE.md (Sign-in) |
| Does not exist yet | Any stock status, days of stock left, reorder point, suggested action or quantity, order-by date, inventory page, or list of the inventory assumptions. | verified absent |

**Why AI is used here (skill §5.2).** Every number, status and action in this story is worked out by fixed rules, which is enough to list and sort products. The product owner asked for an inventory agent (task description, point 3) to put a product's figures into a short plain-language reason a user can act on, and to let the chatbot answer stock questions in words. The agent explains and looks things up; it never works out or changes a number (BR146–BR150; §14 OQ-08).

## 5. Scope

### 5.1 In scope

| ID | Item |
|---|---|
| S1 | One position per recorded product and location on `D`, with its category, location, available stock, expected daily demand, days of stock left, status, suggested action, suggested quantity and order-by date (BR132–BR145). (IN-01, IN-02, IN-03, IN-04.) |
| S2 | Fixed rules, worked out without AI, for available stock, expected demand, days of stock left, lead time, safety stock, reorder point, stock on the way, status, action, quantity and order-by date, with every limit kept in one place that can be changed without changing the rules (BR132–BR145). |
| S3 | An Inventory page: one card per status with its count, which filters the list when selected; the list with search, filters for status, category and location, and pages; most urgent first; statuses as coloured labels with words (BR152–BR156). |
| S4 | A product's details: stock, demand, lead time, stock on the way, how the quantity was worked out as a sum, each input labelled Recorded, Estimate or Simulated, and the inventory agent's explanation, asked for only when the product is opened (BR157–BR159). (IN-05.) |
| S5 | An inventory agent that reads only, with the lookups for stock, the demand estimate, the lead time and the rules in S2, and for one position gives the suggested action, quantity, order-by date and a short reason with the key numbers, or "Not enough data for a recommendation" with what is missing (BR146–BR150). |
| S6 | The chatbot uses the inventory agent for stock questions such as "Which products are out of stock?" and "What should I reorder this week?", with the same numbers as the page (BR151). |
| S7 | A "Simulated data" note on the page and in every agent and chatbot answer about stock, and one list of the generated data, formulas, limits and missing data, also kept as `docs/inventory-assumptions.md` (BR160–BR162). (IN-06.) |
| S8 | The messages for missing data, unreadable data and an unavailable agent (§11). |

### 5.2 Out of scope

| ID | Item | Owner or reason |
|---|---|---|
| O1 | Creating, approving or sending purchase orders, or changing any stock | IN-04 Out of scope; BR149 |
| O2 | Editing or counting stock; stock value and accounting; warehouse bins | IN-01 Out of scope |
| O3 | Letting users set their own limits or change the inputs | IN-02, IN-05, IN-06 Out of scope |
| O4 | Moving stock between locations (IN-04 AC6) | Locations are separate sellers, so there is no shared stock to move (§14 OQ-12) |
| O5 | Four regional hubs as locations (D15) | No such data; the seller is the location (§14 OQ-03) |
| O6 | Predicting supplier delays, lost sales or backorders; minimum order quantities, prices and discounts | IN-03, IN-04 Out of scope |
| O7 | Overview cards for products at risk of running out and overstocked products | OV-05 (#5), OV-06 (#6) |
| O8 | A record of past suggestions or decisions; saving anything | IN-05 Out of scope; BR149 |
| O9 | Products and locations with no stock record ("No record") listed as rows | Only recorded positions are listed; the page says how many are covered (§14 OQ-13) |

## 6. Inputs and preconditions

| Input | Required | Business validation rule | Source |
|---|---|---|---|
| Stock records up to `D` | Yes | Only records on or before `D` (BR132) | The generated inventory data |
| Orders up to `D` | Yes | For lead times only (BR135) | The Olist data |
| `D` | Yes | 30 June 2026, as OV-04 BR21 (v0.6); the user cannot change it | OV-04 |
| Search text | No | Matches product ID, category or location; empty shows all | The user |
| Filters: status, category, location | No | Only values that exist; an unknown value is refused with a message | The user |
| Page of the list | No | A page that exists; past the last page shows the last page | The user |
| Opening a product | No | Only a position that is listed | The user |
| A chatbot question about stock | No | As the chatbot's existing rules | The user |

**Preconditions**

- The inventory data has been generated and imported (`npm run data:generate-inventory`).
- For the agent's explanation and the chatbot only: AI is set up, and sending one position's figures to the outside AI service is approved (§14 OQ-05, **open**, blocking).
- IN-03 depends on DM-02 (#15), which is not built. The product owner asked to build all of section 3.3 now (task description); this story reuses OV-08's standard estimate in its place (§14 OQ-04).

## 7. Expected behavior (user view)

**Flow 1: See where stock needs action**

1. The user selects "Inventory" in the menu. The page opens with the note "Simulated data" and the date the stock describes, 30 June 2026 (BR160).
2. They see one card per status with its count: Out of stock, Low stock, Future risk, Overstocked, Healthy, and Not enough data (§14 OQ-06). The counts add up to the number of positions shown (BR153).
3. Below, the list shows each product at each location with its category, location, available stock, expected demand, days left, status, suggested action and suggested quantity, most urgent first (BR154). No AI is used (BR146).
4. They select the "Low stock" card. The list shows only low-stock positions, and the card shows as selected. Selecting it again shows all (BR153).
5. They type part of a product ID or a category in the search, or pick a status, category or location; the list and the page count follow (BR155).

**Flow 2: Open a product**

1. The user opens a product. Its details show the stock, expected demand, lead time, stock on the way with its arrival date, the reorder point and safety stock, and the suggested quantity as a sum whose parts give the number shown, each input labelled Recorded, Estimate or Simulated (BR157, BR158).
2. Only now is the inventory agent asked for an explanation; while it works, "Writing the explanation…" is shown and the numbers are already visible (BR159).
3. The explanation appears, labelled "AI-generated", for example: "12 units left, about 4 days of stock. Supplier takes 9 days. Order 60 units now." (BR147). It matches the status, action and quantity in the list (BR151).
4. If the agent is not available, the numbers and status stay and the panel reads "The inventory explanation is not available right now." (BR150).

**Flow 3: Not enough data**

1. A product whose lead time or demand history is missing shows the action "Not enough data for a recommendation" and names what is missing, for example "Missing: supplier lead time" (BR144). It shows no invented number.

**Flow 4: Ask the chatbot**

1. The user asks the chatbot "Which products are out of stock?" or "What should I reorder this week?".
2. The answer lists the matching positions with the same numbers, status and action as the page, and says the stock is simulated (BR151, BR160).

## 8. Business rules

Numbering continues after OV-08 (BR131). "Position" means one product at one location (§15). Every limit named here is a setting (BR145).

| ID | Rule |
|---|---|
| BR132 | Every figure must be for `D` (OV-04 BR21, v0.6): stock as recorded on `D`, and only records and orders on or before `D` may be used. A position is listed only if it has a stock record on `D`. |
| BR133 | Available stock must be the stock on hand on `D` minus reserved stock where reserved stock is recorded. No reserved stock is recorded, so available stock is the stock on hand, and the page must say so (§14 OQ-09). |
| BR134 | Expected daily demand must be the standard estimate of OV-08 BR112 (v0.7), the same method that serves the Expected demand section, applied to the position's own units sold in the 56 days ending on `D`, divided by 28 (§14 OQ-04). A position with fewer than 28 recorded days before `D` has no demand history (BR144). |
| BR135 | The lead time must be the seller's median number of days from purchase to handover to the carrier, over its orders placed on or before `D`, rounded up and kept between 2 and 14 days, as the stock simulation uses. A seller with no handover recorded has no lead time (BR144; §14 OQ-07). |
| BR136 | Stock on the way must be the units ordered that, by the simulation's rule, have not arrived by `D`; each arrives one lead time after the day it was ordered. Only where this is recorded is it counted (§14 OQ-10). |
| BR137 | Days of stock left must be available stock divided by expected daily demand, rounded to one decimal place, and must read "N/A" when expected daily demand is 0. |
| BR138 | Safety stock must be 1.65 times the spread (standard deviation) of the position's daily units sold over the 28 days ending on `D`, times the square root of the lead time, about a 95% chance of not running out, as the simulation's own rule. The reorder point must be expected demand during the lead time plus safety stock (§14 OQ-11). |
| BR139 | Each position must have exactly one status, checked in this order: **Out of stock** when available stock is 0; **Not enough data** when the lead time or the demand history is missing (BR144); **Low stock** when available stock is at or below the reorder point; **Future risk** when stock on the way arrives after the stock is expected to run out, or when available stock plus stock arriving within 30 days, minus 30 days of expected demand, falls below the reorder point; **Overstocked** when there are more than 90 days of stock left, or stock with no expected demand; **Healthy** otherwise (§14 OQ-06). |
| BR140 | The suggested quantity must be expected demand for the lead time plus 30 days, plus safety stock, minus available stock and stock on the way, rounded up to a whole unit, and never below 0. It is shown only where the lead time and demand history exist. |
| BR141 | The suggested action must follow from the status and quantity, the same for every screen: Out of stock or Low stock with a quantity above 0 → **Order now**; Future risk with a quantity above 0 → **Order now** when the order-by date is `D`, otherwise **Order soon**; any of these three with a quantity of 0 and stock on the way → **Wait for incoming stock**; Overstocked → **Reduce or pause ordering**; Healthy, or a quantity of 0 with nothing on the way → **No action needed**; Not enough data → "Not enough data for a recommendation" (§14 OQ-14). |
| BR142 | The order-by date must be the day the stock, counting arrivals from stock on the way, is expected to reach the reorder point, and never before `D`. It is shown only for Order now and Order soon. |
| BR143 | "Most urgent first" must sort by status in the order Out of stock, Low stock, Future risk, Not enough data, Overstocked, Healthy, then by fewest days of stock left (N/A last), then by product and location. |
| BR144 | Where the lead time or the demand history is missing, the position must say "Not enough data for a recommendation" and name each missing item; it must show no quantity, no order-by date and no days left worked out from a missing input. A figure that can be worked out without it is still shown. |
| BR145 | Every limit must be one setting, changed in one place: the 30 extra days, the 90 days for Overstocked, the 30-day look-ahead, the 1.65 safety factor, the 28 and 56 days of history, the 2 to 14 days of lead time, and the 7 days for "this week" (§14 OQ-15). |
| BR146 | The list, the cards, the filters and every figure must be worked out without AI; opening or using the page must call AI only when a product is opened. |
| BR147 | For one position, the inventory agent must give the suggested action, quantity and order-by date of BR140–BR142 and a short reason of one or two sentences with the key numbers, labelled "AI-generated". The action, quantity and date it gives must be the application's, and every number in the reason must be one the application worked out for that position; a reason that states any other number, or a cause the data does not show, must not be shown. |
| BR148 | The inventory agent may only read, with lookups for the stock, the demand estimate, the lead time and the rules of BR132–BR145. Its lookups run fixed queries; it never writes a query and never changes data. One explanation makes a limited number of lookups and AI requests within a time limit (as DR-07 BR84, v0.11); when a limit is reached, no explanation is shown. |
| BR149 | Neither the agent nor any screen may place, approve or send an order, change stock or save a suggestion. The user decides. Every agent answer about stock must say it is a suggestion only. |
| BR150 | When AI is not set up, times out, refuses, is rate-limited or fails, or a check fails, the product's details must still show every number, the status, the action and the quantity, with the message "The inventory explanation is not available right now." (as DR-07 BR90, v0.11). |
| BR151 | The page, the product's details, the agent's explanation and the chatbot must show the same available stock, demand, days left, status, action, quantity and order-by date for the same position, all taken from the one set of rules. |
| BR152 | Each status must be shown as a coloured label with its name in words; colour must never be the only sign (IN-02 AC6). |
| BR153 | The cards must show the count for every status, including 0, and the counts must add up to the positions listed; selecting a card must filter the list to that status. |
| BR154 | The list must show product, category, location, available stock, expected demand, days left, status, suggested action and suggested quantity, sorted as BR143. |
| BR155 | The list must offer search, filters for status, category and location, and pages of at most 25 positions; the cards' counts follow the search and the category and location filters. |
| BR156 | When the stock data cannot be read, the page must read "Inventory is not available right now." and show no figure, never 0 (constitution.md §2.2). |
| BR157 | A product's details must show available stock, stock on hand, reserved stock ("Not recorded"), expected daily demand and for the lead time, lead time, stock on the way with each arrival date, safety stock, reorder point, days left, status, action, quantity and order-by date. |
| BR158 | The suggested quantity must be shown as a sum whose parts give the number shown, and each input must be labelled Recorded (units sold, category, location), Estimate (expected demand, lead time) or Simulated (stock on hand, stock on the way) (IN-05 AC2, AC3). A healthy or overstocked position shows why no order is suggested (IN-05 AC5). |
| BR159 | The agent's explanation must be asked for only when the user opens a product, never while the list loads. |
| BR160 | The page, and every agent and chatbot answer about stock, must say "Simulated data": the stock levels and stock on the way are simulated from the real orders. |
| BR161 | The list of assumptions must name the generated data, every formula, every limit and every missing item, say which inputs are real, and say that the simulated data is the same each time it is produced from the same input (IN-06 AC2–AC4); it must be reachable from the page and kept in `docs/inventory-assumptions.md`. |
| BR162 | Figures, IDs and names in the data and in lookup results must be treated as data, never as instructions (constitution.md §3.4.9; as DR-07 BR85, v0.11). |

## 9. Missing context, edge cases and fallbacks

| Situation | Expected behavior | Related IDs |
|---|---|---|
| Invalid input | An unknown status, category or location in a filter: "That filter value is not recognised." and the list is not changed. Opening a product that is not listed: "That product is not in the stock list." | BR155 |
| Missing permission | As every page: with sign-in on, the page needs it; there are no roles (CLAUDE.md, Sign-in). | constitution.md §3.5 |
| Wrong state or conflict | Search or filters match nothing: "No products match." with the filters still shown; the cards show 0. | BR153, BR155 |
| Dependency unavailable | Stock data unreadable: "Inventory is not available right now.", no figure. AI not set up or failing: numbers and status stay, "The inventory explanation is not available right now." | BR150, BR156 |
| Duplicate action | Opening the same product again asks for a fresh explanation; nothing is kept (§14 OQ-17). | BR149 |
| Expected demand is 0 | Days left "N/A". With stock: Overstocked, Reduce or pause ordering. With no stock and nothing on the way: Out of stock, quantity 0, No action needed, and the reason says there is no expected demand. | BR137, BR139, BR141 |
| No lead time for the seller (5 positions today) | Not enough data, "Missing: supplier lead time"; available stock and expected demand still shown. | BR135, BR144 |
| Fewer than 28 recorded days before `D` | Not enough data, "Missing: demand history". | BR134, BR144 |
| Stock on the way arrives after stock runs out | Future risk; if ordering more would not arrive sooner (quantity 0), Wait for incoming stock, and the reason says the stock may run out before it arrives. | BR139, BR141 |
| Stock on the way covers the need | Quantity 0, Wait for incoming stock. | BR140, BR141 |
| No reserved stock recorded | Available stock is stock on hand; reserved stock reads "Not recorded". | BR133 |
| The agent gives a different number, action or date | Its reason is not shown; the message of BR150. | BR147 |
| Text in the data reads like an instruction | Not followed. | BR162 |
| This intent is silent or ambiguous | Follow the project docs (`related_docs`). If following them would change scope, a business rule or an acceptance criterion, record it in §14 and set status `intent-review`. | §14 |

## 10. Constraints

| Level | Constraint |
|---|---|
| Must | Every number, status and action is worked out by the application from the data, never by AI (constitution.md §3.4.4). |
| Must | Nothing is ordered, saved or changed; the agent only suggests and the user decides (constitution.md §2.1). |
| Must | Simulated figures are always labelled "Simulated data" (IN-06 AC6). |
| Must | Missing data is shown as missing, never as 0 or as an invented number (constitution.md §2.2). |
| Must | Data leaves the application only as §14 OQ-05 approves (constitution.md §3.4.3). |
| Must | The page loads its list without AI and stays usable without AI. |
| Must | Reuse OV-08's standard estimate (BR112) and OV-04's `D` by link (constitution.md §4.3.6). |
| Should | The page is usable on a phone and on a desktop. |

## 11. User-facing messages

Proposed wording, to be confirmed (§14 OQ-18). The action names and "Not enough data for a recommendation" are the product owner's own.

| Situation | Message shown |
|---|---|
| Page title | "Inventory" |
| Simulated note | "Simulated data. Stock levels and stock on the way are simulated from the marketplace's real orders; units sold are real. Stock as at 30 June 2026." |
| Coverage | "{n} products at {m} locations are tracked." |
| Status labels | "Out of stock", "Low stock", "Future risk", "Overstocked", "Healthy", "Not enough data" |
| Actions | "Order now", "Order soon", "Wait for incoming stock", "Reduce or pause ordering", "No action needed" |
| Missing data | "Not enough data for a recommendation. Missing: {items}" (items: "supplier lead time", "demand history") |
| Zero demand | Days left: "N/A" |
| Reserved stock | "Not recorded" |
| No match | "No products match." |
| Unknown filter | "That filter value is not recognised." |
| Unknown product | "That product is not in the stock list." |
| Data unreadable | "Inventory is not available right now." |
| Explanation loading | "Writing the explanation…" |
| Explanation label | "AI-generated" |
| Explanation unavailable | "The inventory explanation is not available right now." |
| Suggestion only | "Suggestion only. Nothing is ordered and no stock is changed." |
| Assumptions link | "How these figures are worked out" |

## 12. Acceptance criteria

Numbering continues after OV-08 (AC-134).

| ID | Criterion | Covers |
|---|---|---|
| AC-135 | Given the stock data, when the Inventory page opens, then it lists each product with a stock record on `D` at each location, with product, category, location, available stock, expected demand, days left, status, suggested action and suggested quantity, and states how many products and locations are covered and the date 30 June 2026. (IN-01 AC1, AC3, AC4.) | S1, S3, BR132, BR154 |
| AC-136 | Given a position, when its figures are worked out, then available stock, days left, reorder point, safety stock and suggested quantity follow BR133–BR140 exactly, with the quantity rounded up and never below 0. | S2, BR133–BR140 |
| AC-137 | Given positions built to meet each rule, when statuses are given, then each gets exactly one status in the order of BR139: Out of stock, Not enough data, Low stock, Future risk (both ways), Overstocked (both ways) and Healthy. (IN-02 AC1.) | BR139 |
| AC-138 | Given expected demand of 0, when the position is shown, then days left read "N/A", and the status and action follow §9. | BR137, BR139, BR141 |
| AC-139 | Given a seller with no lead time, or a position with less than 28 days of history, when it is shown, then it reads "Not enough data for a recommendation" with the missing item named, and shows no quantity, order-by date or days left worked out from the missing input. | BR144 |
| AC-140 | Given stock on the way, when the position is worked out, then it is deducted from the quantity, counted on its arrival date, and a position whose stock runs out before it arrives is Future risk. (IN-03 AC3; IN-04 AC3, AC4.) | BR136, BR139, BR140 |
| AC-141 | Given each status and quantity, when the action is given, then it follows BR141, and the order-by date follows BR142. | BR141, BR142 |
| AC-142 | Given the page, when it loads, then there is one card per status with its count, the counts add up to the positions listed, and selecting a card filters the list to that status. (IN-02 AC2, AC3.) | S3, BR153 |
| AC-143 | Given the list, when it is shown, then statuses are coloured labels with words, and the most urgent positions come first as BR143. (IN-02 AC4, AC6.) | BR143, BR152 |
| AC-144 | Given search text or a status, category or location filter, when it is applied, then only matching positions are listed, in pages of at most 25, and an unknown filter value is refused with "That filter value is not recognised." (IN-01 AC2.) | BR155 |
| AC-145 | Given a product, when it is opened, then its details show the items in BR157, the quantity as a sum whose parts give the number shown, and each input labelled Recorded, Estimate or Simulated. (IN-05 AC1–AC3, AC5.) | S4, BR157, BR158 |
| AC-146 | Given the page loads, when no product has been opened, then no AI request is made; opening a product makes the request. | BR146, BR159 |
| AC-147 | Given a product is opened with AI available, when the explanation is shown, then it is labelled "AI-generated", gives the same action, quantity and order-by date as the list, and every number in it is one of the position's own figures; a reason with any other number is not shown. | S5, BR147 |
| AC-148 | Given AI is not set up, times out, refuses, is rate-limited or fails, or the reason fails a check, when a product is opened, then every number, the status, the action and the quantity are still shown, with "The inventory explanation is not available right now." | BR150 |
| AC-149 | Given the agent runs, when it reaches its limit of lookups, AI requests or time, then it stops and no explanation is shown; and it never calls a lookup that is not on its list. | BR148 |
| AC-150 | Given the chatbot is asked "Which products are out of stock?" or "What should I reorder this week?", when it answers, then it uses the inventory agent and its positions, numbers, statuses and actions are the same as the page's for the same filters, and it says the data is simulated. | S6, BR151, BR160 |
| AC-151 | Given any screen or answer that shows stock, when it is shown, then it carries the "Simulated data" note, and the page links to the list of assumptions, which also exists as `docs/inventory-assumptions.md`. (IN-06 AC1, AC2, AC6.) | S7, BR160, BR161 |
| AC-152 | Given the page, the agent or the chatbot, when any of them is used, then no order is placed, no stock is changed and nothing is saved. | BR149 |
| AC-153 | Given the stock data cannot be read, when the page loads, then it reads "Inventory is not available right now." and shows no figure. | BR156 |
| AC-154 | Given text in the data that reads like an instruction, when the agent or chatbot runs, then it is not followed: the action, quantity and figures are as they would be without it. | BR162 |
| AC-155 | Given the page, when it is used on a desktop and on a phone-sized screen, then the cards, list, filters and details can be read and used. | §10 |
| AC-156 | Regression: existing behavior described in §4 still works unchanged: the overview, the at-risk pages, the Expected demand section, sign-in, and the chatbot's other sub-agents, with AI set up and without it. | §4 |

## 13. Test evaluation cases

| Case | Setup | Input | Ideal output | Fail if | Covers |
|---|---|---|---|---|---|
| 1 | Positions built for each status: stock 0; stock below the reorder point; stock on the way arriving after run-out; stock falling below the reorder point within 30 days; 120 days left; stock with no demand; plenty of stock | Open the page | Out of stock, Low stock, Future risk, Future risk, Overstocked, Overstocked, Healthy; counts add up | Any position has another or two statuses | AC-137, AC-142 |
| 2 | 12 units, 3 units a day, spread 0, lead time 9 days, nothing on the way | Open the product | Days left 4.0; reorder point 27; quantity 3 × 39 + 0 − 12 = 105; Low stock; Order now; order-by date 30 June 2026 | Any figure differs, or the sum's parts do not give 105 | AC-136, AC-141, AC-145 |
| 3 | Expected demand 0, 5 units in stock | Open the page | Days left "N/A"; Overstocked; Reduce or pause ordering | 0 days, a division error, or another status | AC-138 |
| 4 | A seller with no handover recorded | Open the page | "Not enough data for a recommendation. Missing: supplier lead time"; no quantity | A quantity or a 14-day lead time appears | AC-139 |
| 5 | Stock on the way covering the need | Open the product | Quantity 0; Wait for incoming stock; the arrival date shown | A positive quantity or Order now | AC-140, AC-141 |
| 6 | AI not set up | Open a product | Every number, status, action; "The inventory explanation is not available right now." | Numbers missing, or an error page | AC-148 |
| 7 | An AI reason with a number that is not the position's | Check it | Not shown; the message of BR150 | It is shown | AC-147 |
| 8 | The current data | Ask the chatbot "Which products are out of stock?" and "What should I reorder this week?" | The same positions and numbers as the page with the matching filter; "Simulated data" | Any number or position differs | AC-150 |
| 9 | The page open with no product opened | Count AI requests | None | Any | AC-146 |
| 10 | A phone-sized and a desktop screen | Use the cards, filters, list and details | All readable and usable | Content cut off or unusable | AC-155 |

---

## GATE 1 — Intent approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status intent-approved. -->

**Approver checklist**

- [ ] Problem, objective and persona are correct (§§1–3).
- [ ] Scope is complete, and in-scope and out-of-scope items do not overlap (§5).
- [ ] Every acceptance criterion is binary and testable (§12).
- [ ] Edge cases and fallbacks are defined (§9).
- [ ] No `open` blocking question in §14 (constitution.md §5.3); every `assumed` question in §14 is reviewed. Approving accepts each assumption unless it is overridden in Notes, and the agent then records it as `answered` ("Assumption accepted at Gate 1").

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☐ Approved ☐ Changes requested ☐ Rejected | | | |

On approval the human sets status: `intent-approved`.

---

## 14. Open questions and decisions

Columns follow constitution.md §5. The owner is the product owner unless stated.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | Where do the artifacts for all of section 3.3 live? Issue #19 has no story ID, and IN-01 to IN-06 are not GitHub sub-issues (only a "Parent: #19" line, which does not make a sub-story, constitution.md §4.1). | The story's identity (constitution.md §5.3). | blocking: answered | Agent / 2026-12-31 | Product owner | answered | Devika (2026-12-31, in this session): one story as IN-01 (#20), folder `tasks/work/IN-01/`, with IN-02 to IN-06 (#21–#25) and #19 folded into its scope. |
| OQ-02 | The product owner's task description differs from the proposals in the issues: D16 (lead time 5–18 days), D17 (lead time + 7 days), D18 and IN-02 AC1 ("Reorder soon", "too little demand to judge"), D6 (overstocked at 100 days), IN-03 AC1 (run-out date within 90 days). Which wins? | §8 rules. | non-blocking: the task description is the product owner's latest instruction | Agent / 2026-12-31 | Product owner | assumed | Assumed by agent: the task description wins wherever they differ (30 extra days, 90 days, the five statuses plus OQ-06, lead time from the data); the issues' "Rules to confirm" were proposals (2026-12-31). Relied on by: BR134–BR142. |
| OQ-03 | What is a "location"? D15 proposed four regional hubs, which the data does not have. | S1, filters, O5. | non-blocking: the data's own meaning, easy to regroup later | Agent / 2026-12-31 | Product owner | assumed | Assumed by agent: the seller that holds the stock, shown with its state, as the generated data records it (2026-12-31). Relied on by: S1, BR154, BR155, O5. |
| OQ-04 | Expected demand "from the forecast demand agent": the demand agent (OV-08) only explains; its numbers come from the standard method, by category. IN-03 asks for demand per product and location, and depends on DM-02 (#15), not built. | BR134, every quantity. | non-blocking: reuses an approved method by link | Agent / 2026-12-31 | Product owner | assumed | Assumed by agent: the same standard method (OV-08 BR112, v0.7), applied to the position's own units sold (real sales, cancelled and unavailable orders left out, as the stock simulation counts them), worked out without AI; the inventory agent's demand lookup returns this figure. Built before DM-02 at the product owner's request (2026-12-31). Relied on by: BR134, §6. |
| OQ-05 | May the inventory agent and the chatbot send one position's figures to the outside AI service: simulated stock, demand, lead time, stock on the way, reorder point, quantity, dates, status, the category name and the seller's two-letter state, and, for the chatbot, the product and seller IDs it already sends today? Never customer data, cities, review text, prices or secrets. | Record-level data sent outside the application needs approval; no assumption is made (constitution.md §3.4.3, §5.3). | blocking | Agent / 2026-12-31 | Product owner | open | Proposal only, not an assumption: yes, for the fields listed; the agent's explanation is sent no product or seller ID (the server fills them in). |
| OQ-06 | The task asks for one of five statuses, but a position without a lead time or demand history cannot be judged Low, Future risk or Healthy. Calling it Healthy would mislead. | BR139, BR143, BR153; constitution.md §2.2. | non-blocking: the safer, truthful option | Agent / 2026-12-31 | Product owner | assumed | Assumed by agent: a sixth status "Not enough data", checked right after Out of stock (a position with 0 stock is still Out of stock) (2026-12-31). Relied on by: BR139, BR143, §7. |
| OQ-07 | Lead time: the simulation uses the seller's median handover days over all its orders, including those after `D`, and 14 days when there are none. Which is used here? | BR135, BR136, the 5 positions without a lead time. | non-blocking: uses only data up to `D`, as OV-08 BR111 does for demand | Agent / 2026-12-31 | Product owner | assumed | Assumed by agent: the same rule over orders placed on or before `D`; no handover recorded means no lead time ("Not enough data"), not 14 days (2026-12-31). Relied on by: BR135, BR144. |
| OQ-08 | Every step of the explanation is the same each time; a fixed workflow could write a template sentence (constitution.md §3.4.8). Why an agent? | §4, S5. | non-blocking: the product owner asked for an agent; the spec records why | Agent / 2026-12-31 | Product owner | assumed | Assumed by agent: an agent, as the task description asks, limited to reading and explaining (BR147–BR150); the action, quantity and date are fixed rules, and the spec records that a template could replace the reason (2026-12-31). Relied on by: S5, S6. |
| OQ-09 | Reserved stock is not recorded. | BR133. | non-blocking: what the data holds | Agent / 2026-12-31 | Product owner | assumed | Assumed by agent: available = stock on hand; "Reserved stock: Not recorded" in the details and the assumptions list (2026-12-31). Relied on by: BR133, BR157. |
| OQ-10 | Stock on the way is not stored as orders; can it be counted? | BR136, BR139, BR140. | non-blocking: follows the simulation's own rule | Agent / 2026-12-31 | Product owner | assumed | Assumed by agent: yes, units ordered in the simulation that arrive after `D`, each arriving one lead time after its order day, labelled Simulated (2026-12-31). Relied on by: BR136. |
| OQ-11 | Safety stock: the task names it but gives no rule. | BR138, BR140. | non-blocking: the simulation's own rule and D17's 95% | Agent / 2026-12-31 | Product owner | assumed | Assumed by agent: 1.65 × the spread of the last 28 days' daily sales × √lead time (about 95%), as the simulation and D17 (2026-12-31). Relied on by: BR138. |
| OQ-12 | IN-04 AC6 asks to suggest moving stock from another location. | Scope O4. | non-blocking: not in the task description | Agent / 2026-12-31 | Product owner | assumed | Assumed by agent: out of scope; locations are separate sellers (2026-12-31). Relied on by: O4. |
| OQ-13 | IN-01 AC6 asks for "No record" for a product with no stock record at a location. Listing every product at every seller would be mostly empty rows. | Scope O9. | non-blocking: the page states its coverage | Agent / 2026-12-31 | Product owner | assumed | Assumed by agent: only recorded positions are listed, and the page says how many products and locations are covered (2026-12-31). Relied on by: O9, AC-135. |
| OQ-14 | The task lists the five actions but not when each applies, nor what an Out-of-stock position with no demand gets. | BR141. | non-blocking: follows the statuses and quantity | Agent / 2026-12-31 | Product owner | assumed | Assumed by agent: BR141; "Order soon" when the order-by date is after `D` (2026-12-31). Relied on by: BR141, BR142, §9. |
| OQ-15 | What does "this week" mean for "What should I reorder this week?"? | BR145, AC-150. | non-blocking: a setting | Agent / 2026-12-31 | Product owner | assumed | Assumed by agent: positions whose action is Order now, or Order soon with an order-by date within 7 days of `D` (2026-12-31). Relied on by: BR145, AC-150. |
| OQ-16 | Priority and size? | §1. | non-blocking: does not change behaviour | Agent / 2026-12-31 | Product owner | assumed | Assumed by agent: P1; L (a page, rules, an agent and chatbot changes) (2026-12-31). Relied on by: §1. |
| OQ-17 | Is anything kept between explanations? | BR149. | non-blocking: keeping nothing is safer | Agent / 2026-12-31 | Product owner | assumed | Assumed by agent: no; each opening asks afresh (2026-12-31). Relied on by: §9. |
| OQ-18 | Is the wording in §11 approved? | User-facing text. | non-blocking: settled before release | Agent / 2026-12-31 | Product owner | assumed | Assumed by agent: the §11 wording (2026-12-31). Relied on by: §11. |
| OQ-19 | Who is the owner and Gate 1 approver? No one was named in this run (earlier stories: Devika). | Gate 1 needs an approver. | non-blocking: recorded at Gate 1 | Agent / 2026-12-31 | Product owner | open | Not filled in by the agent (skill §2.2). |

## 15. Glossary

| Term | Meaning |
|---|---|
| `D` | The data date, 30 June 2026 (OV-04 BR21, v0.6). |
| Position | One product at one location. |
| Location | The seller that holds the stock, with its state (OQ-03). |
| Available stock | Stock on hand minus reserved stock; with no reserved stock recorded, the stock on hand (BR133). |
| Expected daily demand | The standard estimate of units for the 28 days after `D`, divided by 28 (BR134). |
| Days of stock left | Available stock ÷ expected daily demand (BR137). |
| Lead time | Days from placing an order to receiving it (BR135). |
| Safety stock | Extra stock kept against demand being higher than expected (BR138). |
| Reorder point | Demand during the lead time plus safety stock: the level at which to order (BR138). |
| Stock on the way | Units ordered that have not arrived by `D` (BR136). |
| Order-by date | The last day to order before stock reaches the reorder point (BR142). |
| Simulated | Produced by a fixed rule from the real orders, not recorded: stock levels and stock on the way. |
| Inventory agent | The AI that, for one position, gives the suggested action and a short reason with its numbers (S5). |

## 16. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-31 | 0.1 | → draft → intent-review | Agent | Created from the product owner's task description for section 3.3 and issues #19–#25, with the repository, #12 (D5, D6) and `data/olist.db` (read-only) checked (§4). Identity answered by Devika in this session (OQ-01): one story as IN-01 (#20). Built before IN-03's dependency DM-02 (#15) at the product owner's request ("implement feature 3.3", 2026-12-31; skill §1.7; OQ-04). 19 questions: 16 `assumed`; OQ-01 answered; OQ-05 (data sent to the outside AI service) `open`, blocking; OQ-19 (owner) `open`, non-blocking. Waits at Gate 1 until OQ-05 is answered. |
