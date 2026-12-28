---
intent_id: OV-01
title: View order volumes
status: in-delivery
version: 0.2
owner: Devika
created: 2026-12-28
last_updated: 2026-12-28
spec: tasks/work/OV-01/spec.md
related_docs:
  - CLAUDE.md
  - docs/architecture.md
  - docs/domain.md
  - https://github.com/devikathulasibhai/supply-chain/issues/1   # OV-01, source of this intent
  - https://github.com/devikathulasibhai/supply-chain/issues/12  # Supply chain overview (parent): decisions D1–D10
depends_on: []
---

# View order volumes — Intent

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
4. Never invent requirements. Where this intent is silent, apply §9; if that is not enough, raise a question in §14.

## 1. Summary

| Field | Value |
|---|---|
| Problem | Operations users have no quick view of how many orders were placed or which way volume is moving. They have to work it out from historical transaction data, by exporting or adding up raw records. |
| Outcome | The overview shows the number of orders placed in the selected period, its percentage change from the previous period of equal length, and a day-by-day chart, so users can spot unusual volume early. |
| Priority | P0 (proposed: OV-01 is first in the parent issue's suggested build order, #12; the story itself states no priority. See §14 Q15.) |
| Size | Not stated in the issue. See §14 Q15. |

## 2. Primary objective

Operations users can read order volume for a period, and its direction compared with the previous period, directly on the overview, without exporting or adding up raw records. Baseline: not possible in the application today (verified absent, §4). Target: available on the overview for the default period and for any period the user selects. The issue gives no numeric success measure (§14 Q16).

## 3. Target persona

| Type | Actor | Role | Goal | What they already know |
|---|---|---|---|---|
| Primary | Operations user | Watches the pressure that order volume puts on sellers, warehouses and carriers | See how many orders were placed and how that compares with the previous period, to spot unusual volume early | Their part of the business; how to read a total, a percentage change and a daily chart; today they work volume out from historical transaction data (issue #1, Context) |
| Secondary | None | — | — | The issue names no other actor. |

## 4. Context and current state

Checked against the repository and `data/olist.db` on 2026-12-28.

| Aspect | Current state | Source |
|---|---|---|
| Order records | The Olist dataset is loaded: 99,441 orders, one row per order, each with exactly one purchase date and time. No order lacks a purchase date. | `apps/api/app/db/olist.py` (`olist_orders`); `data/raw/olist_orders_dataset.csv`; `data/olist.db` |
| Period the data covers | Orders were placed from 2016-09-04 to 2018-10-17. Volume collapses after August 2018: 6,512 orders in August, 16 in September, 4 in October. The 28 days up to 2018-10-17 hold 8 orders; the 28 days before hold 527. | `data/olist.db` (queried) |
| Days without orders | 140 of the 774 days in that span have no orders, mostly in 2016 and at the end of the data. The busiest day is 2017-11-24, with 1,176 orders. | `data/olist.db` (queried) |
| Order statuses | Eight recorded statuses: delivered 96,478; shipped 1,107; canceled 625; unavailable 609; invoiced 314; processing 301; created 5; approved 2. | `data/olist.db` (queried) |
| Items per order | 112,650 items in all. 9,803 orders have more than one item (up to 21). 775 orders have no items at all, most of them unavailable (603) or canceled (164). | `olist_order_items` in `data/olist.db` (queried) |
| Sellers and categories per order | 1,278 orders contain items from more than one seller; 786 contain items from more than one category. 610 products have no category, and 2 categories have no English name. | `olist_order_items`, `olist_products`, `olist_product_category_name_translation` in `data/olist.db` (queried) |
| Locations | Customers are in 27 Brazilian states and sellers in 23. The data has no regions or warehouses; the inventory parent issue proposes four regional hubs (D15, #19). | `olist_customers`, `olist_sellers` in `data/olist.db`; issue #19 |
| Other data in the database | `retail_store_inventory` (73,100 rows, 2022-01-01 to 2024-01-01) comes from a separate dataset and holds no Olist orders. | `apps/api/app/db/olist.py`; commit `c0411c1` |
| Backend | Working endpoints: `GET /api/health` and `GET /api/dataset` (reports which tables are loaded and their row counts). Routes read the data through a read-only connection. A connection to an OpenAI model exists but no feature uses it. | `apps/api/app/main.py`; `apps/api/app/db/router.py`; `apps/api/app/db/session.py`; `apps/api/app/core/llm.py` |
| Orders business area | Reserved but empty: every file in the backend orders module is 0 bytes, and the frontend orders folder holds only a placeholder. | `apps/api/app/modules/orders/`; `apps/web/src/features/orders/` |
| Frontend | A single page showing the heading "Supply Chain". The web app is TypeScript (CLAUDE.md still says plain JSX). | `apps/web/src/App.tsx`; commit `283611c` |
| Existing tests | Regression tests labelled AC-8 already exist for the health check and the page heading, added under OV-01 tasks T1 and T2. Import and dataset tests exist. | `apps/api/tests/test_smoke.py`; `apps/web/tests/smoke.test.tsx`; `apps/api/tests/test_olist_import.py`; commits `f746d6a`, `283611c` |
| Identity | No sign-in, users or roles. Everyone sees the same thing. | `docs/architecture.md` §A5; `docs/domain.md` §3 (still accurate) |
| Project docs | `docs/architecture.md` (§A1, §A6) and `docs/domain.md` (§4) say there is no database or data; that is out of date since commit `9a6ddab`. | `docs/architecture.md`; `docs/domain.md` |
| Related stories | OV-02 requires its stage counts to add up to the OV-01 order total (#2, AC2). OV-10 adds the filters (#10). OV-11 labels how current the data is (#11). The parent issue proposes D1 (default period), D9 (which filters apply where) and D10 (who can see the overview). | Issues #2, #10, #11, #12 |
| Does not exist yet | An overview page; any order-volume figure; choosing a period; a daily chart; filters by category, seller, location or status. | Verified absent: `apps/web/src/`, `apps/api/app/main.py` |

## 5. Scope

### 5.1 In scope

| ID | Item |
|---|---|
| S1 | The total number of orders placed in the selected period. |
| S2 | The percentage change in that total from the previous period of equal length, or a plain statement when there is nothing earlier to compare with. |
| S3 | A daily chart with one value for every day in the period, where selecting a day shows its date and exact order count. |
| S4 | The figures follow the selected date range, and the category, seller, location and status selections where they apply (BR2). Which of these selections OV-01 itself provides is §14 Q6. |

### 5.2 Out of scope

| ID | Item | Owner or reason |
|---|---|---|
| O1 | Revenue and profit reporting | Excluded by issue #1. |
| O2 | Forecasting order volume | Excluded by issue #1; expected product demand is OV-08 (#8). |
| O3 | Exporting the figures | Excluded by issue #1. |
| O4 | Showing cancelled orders, or any fulfilment stage, separately | OV-02 (#2), per the proposed rule in §14 Q3. |
| O5 | Labels for how current or reliable the figures are | OV-11 (#11). |
| O6 | Flagging or alerting on unusual volume automatically | Not asked for in issue #1: the user judges from the figures. See §14 Q11. |

## 6. Inputs and preconditions

| Input | Required | Business validation rule | Source |
|---|---|---|---|
| Date range (period) | No; a default applies | Whole calendar days; the start must not be after the end. The default is proposed in §14 Q1 and Q4; limits on length and on dates outside the data are §14 Q12. | The user; default from decision D1 (#12) |
| Category | No | One category, per OV-10's scope (#10); how orders whose items span several categories are counted is §14 Q7. | The user (OV-10); categories from `olist_products` and `olist_product_category_name_translation` |
| Seller | No | One seller; an unknown seller code gives a clear message (OV-10 AC9). Orders with several sellers: §14 Q7. | The user (OV-10); sellers from `olist_sellers` |
| Location | No | Meaning not settled: §14 Q8. | The user (OV-10); `olist_customers`, `olist_sellers` |
| Order status | No | Which values the user picks from is not settled: §14 Q9. | The user (OV-10); `olist_orders.order_status` |
| Order records | Yes | Each order counts once, on the day it was placed (proposed, §14 Q2). | Olist dataset, `data/raw/olist_orders_dataset.csv` and related CSVs, loaded into `data/olist.db` |

**Preconditions**

- The Olist data has been loaded (`npm run data:import`), and `GET /api/dataset` reports the order tables as loaded.
- The user can reach the overview. No sign-in exists today (§4, Identity; §14 Q14).

## 7. Expected behavior (user view)

**Flow 1: See order volume for the default period**

1. The user opens the overview.
2. They see the total number of orders placed in the default period (S1, AC-1), the percentage change from the previous period of equal length (S2, AC-2), and a daily chart covering every day of the period (S3, AC-3, AC-4).

**Flow 2: Choose another period**

1. The user selects a different date range.
2. The total, the comparison and the chart all change to that period; the comparison uses the period of equal length immediately before it (S4, BR2, AC-2).

**Flow 3: Inspect a single day**

1. The user selects a day in the chart.
2. They see that day's date and its exact order count (S3, AC-7).

**Flow 4: Nothing earlier to compare with**

1. The user selects a period whose previous period has no orders, for example one starting when the data begins.
2. In place of a percentage, the comparison reads "No earlier orders to compare" (S2, AC-6).

## 8. Business rules

| ID | Rule |
|---|---|
| BR1 | The overview must show order volumes. |
| BR2 | The order-volume figures must follow the selected date range, category, seller, location and status, where each applies. |

The issue's "Rules to confirm" are not business rules until decided; they are §14 Q1–Q3.

## 9. Missing context, edge cases and fallbacks

| Situation | Expected behavior | Related IDs |
|---|---|---|
| Invalid input | A period whose start is after its end is not accepted; the figures keep showing the last valid period and the user is told why (§11). Other limits are §14 Q12. | S4, §14 Q12 |
| Missing permission | N/A — there is no sign-in or role today (§4), and decision D10 proposes that every operations user sees the whole overview. See §14 Q14. | §14 Q14 |
| Wrong state or conflict | A period with no orders shows a total of 0 and a 0 for each day; it is not an error. A period after the data ends (2018-10-17) behaves the same way (§14 Q4). | AC-3, AC-4, §14 Q4 |
| Dependency unavailable | If the order data is not available, the section says so and does not show 0 (consistent with OV-11 AC6). Exact wording: §11, §14 Q13. | §11, §14 Q13 |
| Duplicate action | N/A — this is a read-only view; selecting the same period again shows the same figures. | — |
| Previous period has no orders | The comparison reads "No earlier orders to compare" and shows no percentage. | AC-6 |
| A day with no orders | The chart shows that day with a value of 0; no day is skipped. | AC-3 |
| An order with several items | It adds exactly 1 to the total and to the day it was placed. | AC-5, §14 Q2 |
| An order with no items (775 in the data) | It counts like any other order (proposed, §14 Q2), but no category or seller selection can match it (§14 Q7). | AC-1, §14 Q2, Q7 |
| Items from several sellers or categories in one order | Not settled: §14 Q7. | §14 Q7 |
| Cancelled or unavailable orders | Included in the volume (proposed, §14 Q3). | §14 Q3 |
| This intent is silent or ambiguous | Follow the project docs (`related_docs`). If following them would change scope, a business rule or an acceptance criterion, record it in §14 and set status `intent-review`. | §14 |

## 10. Constraints

| Level | Constraint |
|---|---|
| Must | Figures are drawn only from recorded Olist orders; nothing is estimated or simulated. |
| Must | The order total is the same figure OV-02's stage counts add up to (#2, AC2), for the same period and selections. |
| Must | The view is read-only: nothing in OV-01 changes any order. |
| Must | The health check, the dataset report and the page heading keep working as they do today (AC-8). |
| Should | Follow the parent issue's proposed decisions D1, D9 and D10 (#12) until they are decided otherwise. |

## 11. User-facing messages

| Situation | Message shown |
|---|---|
| The previous period has no orders | "No earlier orders to compare" |
| The selected start date is after the end date | Proposed: "The start date must be on or before the end date." (§14 Q12) |
| The order data is not available | Proposed: "Order volumes are not available right now." (§14 Q13) |

## 12. Acceptance criteria

`docs/intents/` does not exist yet, so no AC numbers are in use there; numbering starts at AC-1. The existing AC-8 regression tests (§4) match AC-8 below.

| ID | Criterion | Covers |
|---|---|---|
| AC-1 | Given orders placed in the selected period, when the user views the overview, then it shows the total number of orders placed in that period. | S1, BR1, BR2 |
| AC-2 | Given the previous period of equal length (the same number of days, ending the day before the selected period starts) has at least one order, when the user views the overview, then it shows the percentage change from that period's total to the selected period's total. | S2, BR2, §14 Q10 |
| AC-3 | Given a selected period of N days, when the user views the daily chart, then it shows exactly N values, one for each day in the period, with 0 for each day without orders. | S3 |
| AC-4 | Given any selected period, when the user views the overview, then the daily values add up to the total shown. | S1, S3 |
| AC-5 | Given an order with several items placed in the selected period, when the user views the overview, then that order adds exactly 1 to the total and 1 to the day it was placed. | S1, S3, §14 Q2 |
| AC-6 | Given the previous period of equal length has no orders, when the user views the overview, then the comparison reads "No earlier orders to compare" and no percentage is shown. | S2, §11 |
| AC-7 | Given the daily chart is shown, when the user selects a day, then that day's date and exact order count are shown. | S3 |
| AC-8 | Regression: existing behavior described in §4 still works unchanged — `GET /api/health` returns `{"status": "ok"}`, `GET /api/dataset` reports the loaded tables, and the page still shows the heading "Supply Chain". | §4 |

## 13. Test evaluation cases

| Case | Setup | Input | Ideal output | Fail if | Covers |
|---|---|---|---|---|---|
| 1 | Orders: 1 on day 1 with 4 items, 2 on day 2, none on day 3. Previous 3 days: 2 orders. | Select days 1–3 | Total 3; change +50%; chart shows 1, 2, 0 | Total is not 3, the multi-item order counts more than once, day 3 is missing or not 0, or the values do not add up to 3 | AC-1, AC-2, AC-3, AC-4, AC-5 |
| 2 | Orders in the selected period; none in the period of equal length before it | Select a period that starts when the data starts (2016-09-04) | The comparison reads "No earlier orders to compare"; no percentage is shown | Any percentage, "0%", "∞" or an error is shown | AC-6 |
| 3 | The loaded Olist data | Select 2018-08-01 to 2018-08-28 | Total 6,493 (the cancelled and unavailable orders included); previous period 2018-07-04 to 2018-07-31 has 5,720, so the change is +13.5% (format: §14 Q10); 28 daily values adding up to 6,493 | The total counts items (7,232) instead of orders, excludes cancelled orders, or the daily values do not add up to the total | AC-1, AC-2, AC-3, AC-4, §14 Q3 |
| 4 | The daily chart is shown for any period | Select 2017-11-24 in a period that includes it | Shows 24 November 2017 and 1,176 orders | The date or the count is missing, rounded or wrong | AC-7 |
| 5 | The application as it is today | Call `GET /api/health`, call `GET /api/dataset`, open the page | `{"status": "ok"}`; the loaded tables are reported; the heading "Supply Chain" shows | Any of the three changes | AC-8 |

---

## GATE 1 — Intent approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status intent-approved. -->

**Approver checklist**

- [x] Problem, objective and persona are correct (§§1–3).
- [x] Scope is complete, and in-scope and out-of-scope items do not overlap (§5).
- [x] Every acceptance criterion is binary and testable (§12).
- [x] Edge cases and fallbacks are defined (§9).
- [x] No open question in §14 blocks Gate 1.

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☑ Approved ☐ Changes requested ☐ Rejected | | | |

On approval the human sets status: `intent-approved`.

---

## 14. Open questions and decisions

| # | Question | Raised by | Decision/default | Status | Blocks |
|---|---|---|---|---|---|
| 1 | Is the default period the last 28 days, compared with the 28 days before? (Issue #1 "Rules to confirm"; decision D1 in #12.) | Issue #1 | Decided by owner (Devika), 2026-12-28: yes, the last 28 days compared with the 28 days before. | decided | Gate 1 |
| 2 | Does an order count once, on the day it was placed, however many items it holds? (Issue #1 "Rules to confirm".) This also covers the 775 orders with no items. | Issue #1 | Decided by owner (Devika), 2026-12-28: yes; an order counts once on its purchase date, including orders with no items. | decided | Gate 1 |
| 3 | Are cancelled orders included in volume, and shown separately in OV-02? (Issue #1 "Rules to confirm".) Does "cancelled" include the 609 orders with status "unavailable" as well as the 625 "canceled"? | Issue #1 | Decided by owner (Devika), 2026-12-28: yes, all orders are included in the volume whatever their status; the separate cancelled figure is OV-02's. | decided | Gate 1 |
| 4 | What does "the last 28 days" count back from? The data ends on 2018-10-17, and almost stops after August 2018. Counting back from the latest order gives 8 orders against 527 before (−98%), which is the data ending, not real volume. Counting back from today's date gives no orders at all. Should the default end on the last order date, the last day with complete data, or a date chosen by the team? | Agent | Decided by owner (Devika), 2026-12-28: the default period ends on the latest order date in the data (2018-10-17 today), and moves if newer data is loaded. | decided | Gate 1 |
| 5 | Is a period "the last 28 days" including the end day (28 days in all), and is the previous period the 28 days immediately before it, with no gap? | Agent | Decided by owner (Devika), 2026-12-28: yes, 28 days including the end day; the previous period is the 28 days immediately before. | decided | Gate 1 |
| 6 | Which selections does OV-01 itself deliver? The confirmed rule says the figures follow date range, category, seller, location and status, but those filters are OV-10 (#10), which depends on OV-01. | Agent | Decided by owner (Devika), 2026-12-28: OV-01 delivers choosing the date range; the category, seller, location and status filters come with OV-10, and OV-01's figures must follow them from then on. | decided | Gate 1 |
| 7 | When a category or seller is selected, how is an order whose items span several categories (786 orders) or sellers (1,278) counted? Is it counted once if any item matches? Orders with no items (775) can never match such a selection; is that acceptable? | Agent | Decided by owner (Devika), 2026-12-28: counted once if any of its items matches; orders with no items are excluded from category and seller selections only. | decided | Gate 1 |
| 8 | What does "location" mean for order volume: the customer's location, the seller's, or the region that serves the customer (OV-10's proposal)? The data has states and cities but no regions (§4). | Agent | Decided by owner (Devika), 2026-12-28: OV-10's proposal, the region serving the customer, once the regions are defined. | decided | Gate 1 |
| 9 | Which values does the status selection offer: Olist's eight recorded statuses, or the five fulfilment stages proposed in D2 (#12)? | Agent | Decided by owner (Devika), 2026-12-28: the five stages in D2, so OV-01 and OV-02 agree. | decided | Gate 1 |
| 10 | How is the percentage change shown: how many decimals, with a + or − sign, and what reads when there is no change or when the selected period has no orders (−100%)? | Agent | Decided by owner (Devika), 2026-12-28: a whole number with its sign, e.g. "+14%", "0%", "−100%". | decided | Gate 2 |
| 11 | The story's goal is to "spot unusual volume early". Should the overview point out unusual changes itself, and if so above what limit? | Agent | Decided by owner (Devika), 2026-12-28: no; the user judges from the total, the change and the chart (O6). | decided | Gate 1 |
| 12 | Which periods may the user choose: a minimum or maximum length, dates in the future, dates before or after the data? What is the exact message for an invalid range? | Agent | Decided by owner (Devika), 2026-12-28: any range of at least one whole day, start on or before end; dates without data show 0. Message as proposed in §11. | decided | Gate 2 |
| 13 | What exactly does the user see when the order data is unavailable? | Agent | Decided by owner (Devika), 2026-12-28: "Order volumes are not available right now." (§11), with no figures shown. | decided | Gate 2 |
| 14 | Decision D10 says every signed-in operations user sees the whole overview, but no sign-in exists (§4). Is OV-01 open to anyone who can reach the application until sign-in exists? | Agent | Decided by owner (Devika), 2026-12-28: yes, no restriction until sign-in exists. | decided | none |
| 15 | What are this intent's priority and size? The issue states neither. | Agent | Decided by owner (Devika), 2026-12-28: P0, from the parent's build order (#12); size left for the owner. | decided | Gate 1 |
| 16 | Is there a measurable success target (for example, how quickly a user can find the volume trend), or is the objective in §2 enough? | Agent | Decided by owner (Devika), 2026-12-28: the qualitative objective in §2. | decided | none |
| 17 | The purchase times carry no time zone, and Brazil spans several. Is "the day it was placed" the date as recorded? | Agent | Decided by owner (Devika), 2026-12-28: the date as recorded. | decided | Gate 2 |
| 18 | How do the 610 products with no category, and the 2 categories without an English name, appear in a category selection? | Agent | Decided by owner (Devika), 2026-12-28: products with no category grouped as "Uncategorised"; untranslated categories shown by their original name. | decided | Gate 2 |
| 19 | Does OV-01 use only the Olist orders? The database also holds the unrelated retail store inventory data (2022–2024). | Agent | Decided by owner (Devika), 2026-12-28: Olist orders only. | decided | none |
| 20 | Where do intents live? The template says `docs/intents/<id>_intent.md`; this one is at `tasks/work/OV-01/intent.md` as requested, and AC numbering was checked against `docs/intents/`, which does not exist. Its `related_docs` default also names `docs/ARCHITECTURE.md` and `docs/DOMAIN.md`, but the files are lowercase. | Agent | Decided by owner (Devika), 2026-12-28: keep this location; numbering starts at AC-1. | decided | none |
| 21 | The status was set to `intent-approved`, but the Gate 1 record is empty (no checklist item ticked; no decision, approver or date) and Q1–Q9, Q11 and Q15, which block Gate 1, are still open; Q4 has no default. Spec work cannot start from an approval that is not recorded, or design the default period without Q4. | Agent | Resolved 2026-12-28: the owner set `intent-approved` again and decided Q1–Q20 (accepting the defaults, and choosing the latest order date for Q4). | decided | Gate 1 |

## 15. Glossary

| Term | Meaning |
|---|---|
| Olist | A Brazilian online marketplace whose public order data (2016–2018) the application uses. |
| Overview | The single page meant to show the general health of the supply chain (parent issue #12). |
| Order placed | An order on the date and time the customer made the purchase. |
| Selected period | The range of whole days the figures cover, chosen by the user or set by default. |
| Previous period of equal length | The same number of days, ending the day before the selected period starts. |
| Order volume | The number of orders placed in a period. |
| Fulfilment stage | Where an order stands between purchase and delivery; shown in OV-02. |
| OV-01 … OV-11 | The overview stories in parent issue #12. |
| D1 … D10 | Decisions proposed in parent issue #12 that the stories rely on. |
| S, O, BR, AC | IDs used here for in-scope items, out-of-scope items, business rules and acceptance criteria. |
| Gate 1 | The human review that approves this intent before a spec is written. |

## 16. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-28 | 0.1 | → draft | Agent | Created from GitHub issue #1 (OV-01), checked against the repository and `data/olist.db`. |
| 2026-12-28 | 0.1 | draft → intent-review | Agent | Every section filled in; 20 open questions raised: 11 block Gate 1, 5 block Gate 2. Ready for Gate 1 review. |
| 2026-12-28 | 0.1 | intent-review → intent-approved | Not recorded | Status changed without a completed Gate 1 block (see §14 Q21). |
| 2026-12-28 | 0.2 | intent-approved → intent-review | Agent | Spec rule 3: the Gate 1 record is empty and 11 Gate 1 questions are open, Q4 with no default (§14 Q21). Spec created and put on hold. |
| 2026-12-28 | 0.2 | intent-review → intent-approved | Devika | Gate 1 checklist and "Approved" ticked; approver and date not written in the Gate 1 table. Q1–Q21 decided by the owner (Q4: the default period ends on the latest order date; all other defaults accepted). |
| 2026-12-28 | 0.2 | intent-approved → in-delivery | Agent | Spec `tasks/work/OV-01/spec.md` created (status `spec-review`) and linked. |
