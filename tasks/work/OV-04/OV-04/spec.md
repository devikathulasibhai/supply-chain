---
spec_id: OV-04
title: Find, score and rank at-risk orders
intent: tasks/work/OV-04/OV-04/intent.md
plan: tasks/work/OV-04/OV-04/plan.md
status: done
version: 0.5
author: Agent
spec_approver: Devika
created: 2026-12-29
last_updated: 2026-12-29
issue: 55
parent: OV-04 (#4)
depends_on: []
---

# Find, score and rank at-risk orders — Technical Specification

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Paths adapted to tasks/work/<PARENT-ID>/<SUB-STORY-ID>/ per constitution.md §4.1. -->

Before acting, check the intent's status; if it isn't `intent-approved` or `in-delivery`, stop and report.

| Spec status | What the agent may do |
|---|---|
| `draft` | Read the intent, the project docs and the code. Fill in Parts A–B. Do not write code. |
| `spec-review` | Wait. Revise only when a reviewer asks, or to record an owner's answer to an open question (constitution.md §5.6). |
| `spec-approved` | Create `tasks/work/OV-04/OV-04/plan.md`, link it in `plan:`, set status `in-delivery`. Do not edit Parts A–B. |
| `in-delivery` | Read-only, except §13 (Open questions) and §15 (Change log). |
| `done` / `rejected` / `on-hold` | No changes, except recording an owner's answer to an open question (constitution.md §5.6). |

1. Never approve a gate. Never set `spec-approved` or `done`. Never fill in an approver, a decision or `spec_approver`.
2. Design only. No sequencing, tasks or estimates; those belong in the plan.
3. The intent is the source of truth. If the intent is wrong or incomplete, record it in §13, set this spec to `on-hold`, and set the intent to `intent-review`.
4. Contracts §§4–8 are frozen after approval. Any change to them sends this spec back to `spec-review`.
5. Never invent requirements. Every design element must trace to a row in §2.
6. Keep the change log (§15) current on every status change and review round.

---

# Part A — Requirements traceability

## 1. Source intent

| Field | Value |
|---|---|
| Intent | [OV-04 (#55)](intent.md) v0.3 |
| Approved on | 2026-12-29 (written "29-12-2026" in the Gate 1 table) |
| Approved by | Devika |
| Objective | Operations users can see, for the data date `D`, every open order still within its promised date that matches a risk rule, ranked by level and score, so that they can work on the most urgent ones first. Baseline: not possible in the application today (§4). Target: the ranked list is available for `D`, and the share of orders at each level that went on to be late is measured on past dates and recorded (issue AC9). The issue gives no numeric target for that share (§14 OQ-06). |
| Out of scope | O1 (written reasons, DR-04), O2 (overview count and breakdown, OV-13), O3 (review evidence, DR-06), O4 (suggested actions, DR-07), O5 (AI), O6 (exact delivery date), O7 (changing any data), O8 (a trained model), O9 (changing OV-01 to OV-03's day). These must not be designed or built. |

**Answers this design relies on** (intent §14): `D` = 30 June 2018, fixed (OQ-01, OQ-20); rules replace D4 (OQ-03); individual orders may be shown before sign-in (OQ-04); thresholds as proposed (OQ-06); rule readings (OQ-08); RK9 per order (OQ-22); main seller (OQ-07, BR37); too few past deliveries → "Not available" (OQ-11); seller state and customer state filters (OQ-12). Intent OQ-21 is open; its proposed answers (two separate state filters, English category names) are applied here and must be settled before Gate 2 (§13 OQ-01).

**Linked rules:** OV-02 BR8 (v0.5) Cancelled; OV-03 BR14 (v0.5) late; OV-03 BR15 (v0.5) overdue, applied on `D`.

## 2. Requirement mapping

| Intent ref | Technical requirement | Design section |
|---|---|---|
| S1 | The service selects the eligible orders as of `D` with one parameterised query. | §7 step 2 |
| S2 | The service evaluates RK1–RK9 for every eligible order, then its level and score. | §7 steps 3–6 |
| S3 | `GET /api/risks/orders` returns the ranked at-risk orders; the at-risk orders page lists them. | §6.1, §6.2 |
| S4 | Query parameters `level`, `risk`, `category`, `seller`, `seller_state`, `customer_state`; filter controls on the page. | §6.1, §6.2, §7 step 8 |
| S5 | The response carries `data_date`; the page shows the "Estimate" label, `D` and the known-limit note. | §6.1, §6.2 |
| S6 | A read-only command runs the same scoring on test dates and prints each level's late rate. | §6.3, §7.2 |
| S7 | A menu item "At-risk orders" links to `/risks/orders`. | §6.2 |
| BR21 | `DATA_DATE = date(2018, 6, 30)` is a constant in the risks service; no request parameter changes it. Every comparison uses the calendar day (the first 10 characters of the stored timestamp) and `<= D`. | §7 step 1 |
| BR22 | Eligibility query: purchase day ≤ `D`; delivery missing or delivery day > `D`; status not in ("canceled", "unavailable"); promised day ≥ `D`. | §7 step 2 |
| BR23 | Follows from BR22: promised day < `D` (overdue), delivered by `D`, or Cancelled are never eligible. | §7 step 2 |
| BR24 | `at_risk = eligible and any rule status == "matched"`. | §7 step 5 |
| BR25 | One function per rule, using the thresholds in §7.1, kept in one table in the service. | §7 step 3, §7.1 |
| BR26 | Level = the highest severity among matched rules. | §7 step 5 |
| BR27 | Score = sum of matched severities (High 3, Medium 2, Low 1). | §7 step 5 |
| BR28 | Sort key: (level rank, −score, days_left, order_id). | §7 step 6 |
| BR29 | Every fact read for `D` (order dates, past deliveries, handover history, daily counts) is bounded by day ≤ `D`, and a recorded date after `D` is treated as not recorded. | §7 step 1, §7.1 |
| BR30 | A rule returns `not_available` with a `missing` reason; it never counts as matched; the other rules still run. | §7 step 3, §7.1 |
| BR31 | Filters are applied together (AND) after scoring. | §7 step 8 |
| BR32 | `data_date` in the response; the page header shows "Estimate · as of 30 June 2018". | §6.1, §6.2 |
| BR33 | The page shows the known-limit note from intent §11. | §6.2 |
| BR34 | `eligible_orders == 0` → the no-eligible message; `matching_orders == 0` → the no-match message and "Clear filters"; error → the unavailable message only. | §6.2, §8 |
| BR35 | Each order in the response has level, score, promised date, days left, main seller and destination state; the page shows them. | §6.1, §6.2 |
| BR36 | The evaluation command (§7.2) prints each level's late rate on the test dates; the result is recorded in the plan's evidence. | §6.3, §7.2 |
| BR37 | Main seller per order: most items, then highest item value (sum of `price`), then lowest `seller_id`; `other_sellers` = number of other sellers. RK6 uses the main seller. | §7 step 2 |
| AC-31 | An at-risk order in the response and on the page shows the six fields. | §6.1, §6.2 |
| AC-32 | Delivered, Cancelled and overdue orders never appear. | §7 step 2 |
| AC-33 | Response order and page order follow BR28. | §7 step 6 |
| AC-34 | One High + two Medium → level High, score 7. | §7 step 5 |
| AC-35 | A delivery, handover, approval or past delivery after `D` changes nothing. | §7 step 1, §7.1 |
| AC-36 | A rule lacking data reads "Not available: <missing>", is not matched, and the others still apply. | §7.1, §6.2 |
| AC-37 | With `D` = 2018-10-17 on the Olist data, `eligible_orders` is 0 and the page shows the no-eligible message. Tested by calling the service with that date (the API keeps `D` fixed). | §7 step 1, §6.2 |
| AC-38 | Several filters combine; no match → message and "Clear filters". | §7 step 8, §6.2 |
| AC-39 | The evaluation command prints a late rate per level on the test dates. | §7.2 |
| AC-40 | Data cannot be read → 503 `RISK_DATA_UNAVAILABLE`; the page shows only the unavailable message. | §8, §6.2 |
| AC-41 | Promised on `D` → eligible, 0 days left; delivered on `D` → not eligible. | §7 step 2 |
| AC-42 | The page shows "Estimate", `D` and the known-limit note. | §6.2 |
| AC-43 | OV-01 to OV-03 endpoints, overview and their tests unchanged. | §4, §10 |
| AC-44 | Two items from X and one from Y → seller X, "+1 more seller", RK6 on X; one item each → the higher-value seller. | §7 step 2, §6.2 |
| AC-45 | RK9 matches an order whose 7 days up to its purchase day average 1.5 × or more of the 28 days before, and not another. | §7.1 |

---

# Part B — Technical design

## 3. Design overview

A new `risks` business area is added on both sides, as `CLAUDE.md` describes for new areas. On the API, `app/modules/risks/service.py` reads the data as of the fixed date `D` with parameterised SQL, computes the history the rules compare against (route, seller, category and daily figures, all bounded by `D`), evaluates the nine rules in plain Python, and ranks the at-risk orders. Because `D` is fixed and the data changes only on re-import, the scored list is computed once per database file and kept in memory; each request then filters and pages it. `GET /api/risks/orders` returns one page with the filter options. On the web, a new at-risk orders page at `/risks/orders` shows the ranked list with filters, chosen by the URL path in `App.tsx` without a routing library; the menu gets a link to it. A read-only command runs the same scoring on past dates to record each level's late rate.

```mermaid
flowchart LR
    P["AtRiskOrdersPage.tsx<br/>/risks/orders"] --> A["features/risks/api.ts<br/>fetch /api/risks/orders?…"]
    A --> R["risks/router.py<br/>GET /risks/orders"]
    R -->|"Depends(get_db)"| G["db/session.py<br/>read-only"]
    R --> S["risks/service.py<br/>cached score_orders(D)<br/>→ filter → page"]
    S -->|"parameterised SELECT, day ≤ D"| D[("data/olist.db")]
    E["python -m app.modules.risks.evaluate"] --> S
```

## 4. Architecture impact

| Layer/module | Impact | Pattern followed | Doc reference |
|---|---|---|---|
| `apps/api/app/modules/risks/` (`__init__.py`, `router.py`, `service.py`, `schemas.py`, `evaluate.py`) | new | Feature slice: thin router, rules and SQL in the service, Pydantic schemas (constitution.md §3.2.1). `models.py` is not needed (no stored data). | `docs/architecture.md` A2, A3 |
| `apps/api/app/main.py` | modified (addition): `api.include_router(risks_router)` | Routers under the `/api` router (constitution.md §3.2.2). `main.py` is from OV-01 (completed): nothing else changes. | `docs/architecture.md` A3 |
| `apps/api/app/db/session.py` | none | `get_db` read-only connection | `docs/architecture.md` A3 |
| `apps/api/app/modules/orders/` | none | — | — |
| `apps/web/src/features/risks/` (`api.ts`, `RiskFilters.tsx`, `RiskTable.tsx`) | new | One API module per feature, the only `fetch` caller, typed error kinds (constitution.md §3.3) | `docs/architecture.md` A3 |
| `apps/web/src/pages/AtRiskOrdersPage.tsx` | new | Pages in `src/pages` (as `OverviewPage.tsx`) | `CLAUDE.md` |
| `apps/web/src/App.tsx` | modified (addition): renders `AtRiskOrdersPage` with title "At-risk orders" when `window.location.pathname` is `/risks/orders`; every other path renders the overview as today. From OV-01 (completed). | — | `docs/architecture.md` A2 |
| `apps/web/src/components/AppLayout.tsx` | modified (addition): a menu item "At-risk orders" with `href="/risks/orders"`, after "Dashboard". The other items are unchanged. From OV-01 (completed). | Existing `NAV_ITEMS` list and `aria-current` by title | `docs/domain.md` §4.3 |
| `apps/web/src/styles/app.css` | modified (addition): styles for the table, filters, level badges and messages, using `theme.css` variables | Existing stylesheet | — |
| `apps/web/vite.config.js` | none: the dev server already serves `index.html` for `/risks/orders` | — | `docs/architecture.md` A7 |
| Dependencies | none added (no routing library, no new Python package) | constitution.md §3.1.2 | — |

## 5. Data model changes

| Entity | Change | Migration/backfill | Reversible? |
|---|---|---|---|
| None | No stored data changes. The scored list lives only in the API process's memory. | None | Yes: nothing is stored |

| Aspect | Strategy |
|---|---|
| Seed/fixture data | None in the repository. Backend tests build temporary SQLite files with orders, items, sellers, customers, products and category translations arranged for each rule, its threshold edges and its "Not available" case; and with events after `D`. Frontend tests stub `fetch`. |
| Reset | Tests point `DATABASE_PATH` at a new temporary file and clear the in-memory cache. Locally, `npm run data:import` rebuilds `data/olist.db`; this also removes the 20 demo orders (intent OQ-14, §13 OQ-07). |

## 6. Interface contracts

### 6.1 API

| Method | Path | Request | Success | Errors |
|---|---|---|---|---|
| GET | `/api/risks/orders` | Query, all optional: `level` = `High` \| `Medium` \| `Low`; `risk` = `RK1` … `RK9`; `category` (English name, or the Portuguese name when there is no translation); `seller` (seller ID); `seller_state`, `customer_state` (two-letter state); `page` (integer ≥ 1, default 1). Unknown `level` or `risk` values, or `page` < 1, are rejected. Other unknown values match nothing. | 200 `AtRiskOrders` (below) | 422 FastAPI validation (bad `level`, `risk`, `page`); 503 `RISK_DATA_UNAVAILABLE` |

`AtRiskOrders`:

```json
{
  "data_date": "2018-06-30",
  "eligible_orders": 1717,
  "at_risk_orders": 0,
  "matching_orders": 0,
  "page": 1,
  "page_size": 50,
  "pages": 0,
  "orders": [
    {
      "order_id": "…",
      "level": "High",
      "score": 5,
      "promised_date": "2018-07-02",
      "days_left": 2,
      "seller": { "seller_id": "…", "state": "SP" },
      "other_sellers": 0,
      "customer_state": "BA",
      "categories": ["health_beauty"],
      "rules": [
        { "rule": "RK1", "status": "not_available", "missing": "fewer than 30 past deliveries on this route" },
        { "rule": "RK2", "status": "matched", "missing": null }
      ]
    }
  ],
  "filters": {
    "levels": [{ "value": "High", "orders": 0 }],
    "risks": [{ "value": "RK2", "name": "Handover deadline missed", "severity": "High", "orders": 0 }],
    "categories": [{ "value": "health_beauty", "orders": 0 }],
    "sellers": [{ "value": "…", "orders": 0 }],
    "seller_states": [{ "value": "SP", "orders": 0 }],
    "customer_states": [{ "value": "BA", "orders": 0 }]
  }
}
```

- `rules` lists all nine rules for every order, in RK order, each `matched`, `not_matched` or `not_available` (with `missing` set only for `not_available`). DR-04 will build its reasons on this.
- `filters` lists the values found among all at-risk orders on `D`, whatever filters are set, each with its number of at-risk orders, sorted by count then value. `levels` and `risks` always list every value, including those with 0.
- `categories` holds the distinct categories of the order's items, English where translated. Items without a category add nothing.
- `page_size` is fixed at 50 (§13 OQ-04). A `page` past the last page returns `orders: []` with the counts.
- No customer ID, customer city, postcode, price, payment or review is returned (§9).

### 6.2 UI

| Component | Change | Loading / Empty / Error / Success states | Visibility conditions |
|---|---|---|---|
| `AppLayout` menu | modified: "At-risk orders" link to `/risks/orders`, marked current on that page | N/A (static) | Always |
| `AtRiskOrdersPage` (`/risks/orders`) | new: header "Estimate · as of 30 June 2018" (from `data_date`), the known-limit note, `RiskFilters`, `RiskTable`, paging | Loading: "Loading at-risk orders…" on first load; later loads keep the current rows dimmed. Empty: `eligible_orders == 0` → "No open orders are still within their promised date." with no table; `matching_orders == 0` → "No at-risk orders match these filters." and a "Clear filters" button. Error: only "At-risk orders are not available right now." Success: filters, table, "Page n of m" with Previous/Next buttons. A newer request aborts an older one, and a late answer is ignored. | Anyone who can reach the app (intent OQ-04) |
| `RiskFilters` | new: six labelled `<select>` controls (Level, Risk, Category, Seller, Seller state, Customer state), each "All" by default, options from `filters` with counts | Disabled while the first load runs | With the list |
| `RiskTable` | new: one row per order. Columns: Level (word, not colour alone), Score, Promised (e.g. "2 July 2018"), Days left ("0 days", "1 day", "2 days"), Seller (first 8 characters of the ID, full ID in `title` and accessible name, then its state, then "+1 more seller" / "+2 more sellers"), Destination (customer state), Risks (names of matched rules), Not available (for each `not_available` rule: "Not available: <missing>") | — | With the list |

- **URL state.** Filters and page are kept in the query string (`/risks/orders?level=High&customer_state=BA`), read on load and written with `history.replaceState`, so a link such as OV-13's `/risks/orders?risk=RK2` opens the filtered list. "Clear filters" removes them.
- **Wording** comes from intent §11; rule names come from intent BR25.

### 6.3 Other interfaces

| Type | Name | Change | Contract |
|---|---|---|---|
| CLI | `python -m app.modules.risks.evaluate` (run from `apps/api`) | new | Opens the database read-only (`DATABASE_PATH`), scores the test dates in §7.2 and prints, per level and for eligible orders not at risk: orders scored, delivered on time, delivered late, late rate (late ÷ delivered, whole percent), no delivery recorded. Writes nothing. Exit code 1 with a message when the database is missing. |
| Config | `DATABASE_PATH` | unchanged | As today (`app/core/config.py`) |

## 7. Business logic and validation

The service runs these steps; steps 1–6 are cached (§10, Performance).

1. **Bounds (BR21, BR29).** `D` = `DATA_DATE` (tests and the evaluation command pass another date to the internal function). A date column counts as recorded on `D` only when `substr(col, 1, 10) <= D`. Every history query has `<= D` on the date it uses.
2. **Eligible orders and main seller (BR22, BR23, BR37).** One query joins `olist_orders` with `olist_customers` (state only) and the items, and keeps orders with purchase day ≤ `D`, `order_status NOT IN ('canceled', 'unavailable')`, delivery missing or day > `D`, and promised day ≥ `D`. Per order it returns: purchase day, approval day (if ≤ `D`), carrier day (if ≤ `D`), promised day, customer state, item count, earliest `shipping_limit_date` day, heaviest item weight, item categories, and the main seller (most items, then highest `SUM(price)`, then lowest `seller_id`, by `ROW_NUMBER()`) with its state and `other_sellers`.
3. **History as of `D`** (each one parameterised query):
   - Routes (main seller state → customer state), from orders delivered by `D` with a carrier day: deliveries, average transit days (delivery day − carrier day), late share (delivery day > promised day, OV-03 BR14 v0.5).
   - Overall late share of all orders delivered by `D`.
   - Categories: orders delivered by `D` per category (any item in it) and their late share.
   - Sellers: for each seller, orders bought in the 180 days up to `D` and handed over by `D`, and how many were handed over after the earliest item handover deadline of that seller's items.
   - Orders per purchase day, for every day up to `D` (all statuses).
4. **Rules** (§7.1): each rule is a pure function of the order and the history, returning `matched`, `not_matched` or `not_available` with a reason.
5. **Level and score (BR24, BR26, BR27).** At risk when any rule is matched. Level = highest matched severity; score = sum.
6. **Ranking (BR28).** Sort by level (High, Medium, Low), score descending, days left ascending, `order_id` ascending.
7. **Cache.** Keep the result of steps 2–6 for `(database path, file size, modified time, D)`; recompute when any changes.
8. **Filters and page (BR31).** Keep orders matching all given filters: `level` equal; `risk` matched; `category` in the order's categories; `seller` equal to the main seller; `seller_state` and `customer_state` equal. Then take the page.

Day arithmetic uses calendar days (`julianday` of the day string, or `date` in Python). `days_left` = promised day − `D`. `days_in_transit` = `D` − carrier day.

### 7.1 Rules

Thresholds sit in one table in `service.py` (BR25).

| Rule | Severity | Matched when | Not matched when | Not available when (`missing`) |
|---|---|---|---|---|
| RK1 | High (3) | route average transit − days in transit (0 if not handed over) > days left | otherwise | route has fewer than 30 past deliveries: "fewer than 30 past deliveries on this route" |
| RK2 | High (3) | no carrier day ≤ `D`, and earliest handover deadline day < `D` | handed over, or deadline ≥ `D` | order has no items: "no items on the order" |
| RK3 | High (3) | handed over and days in transit > 1.5 × route average | not handed over, or ≤ 1.5 × | handed over and route has fewer than 30 past deliveries: "fewer than 30 past deliveries on this route" |
| RK4 | Medium (2) | 0 ≤ days left ≤ 3 | days left > 3 | never (every eligible order has a promised date) |
| RK5 | Medium (2) | not handed over, and (approved: approval day − purchase day > 2; not approved: `D` − purchase day > 2) | handed over, or ≤ 2 days | never |
| RK6 | Medium (2) | main seller's late-handover share ≥ 20% | < 20% | no items: "no items on the order"; fewer than 20 orders from the seller in the 180 days to `D`: "fewer than 20 recent orders from this seller" |
| RK7 | Medium (2) | seller state ≠ customer state, and route late share ≥ 1.5 × overall late share | same state, or below | different states and route has fewer than 30 past deliveries: "fewer than 30 past deliveries on this route" |
| RK8 | Low (1) | any item weighs more than 10,000 g, or any item's category has 50+ delivered orders with late share ≥ 1.5 × overall | otherwise, when at least one item was assessable | no item has a weight over 10 kg and no item's category could be assessed (none, or under 50 orders): "no product category with enough past orders" |
| RK9 | Low (1) | average orders per day over the 7 days up to the purchase day ≥ 1.5 × the average over the 28 days before them | below | the 28 days before have no orders: "no orders in the 4 weeks before purchase" |

"Route" uses the main seller's state (BR37), so an order has one route. Late shares and averages use orders recorded by `D` only (BR29).

### 7.2 Evaluation of the levels (BR36)

- **Test dates:** the last day of each month from 31 July 2017 to 31 May 2018 (11 dates). They exclude `D` and every later date, and none was used to set the thresholds, which came from the issue (§13 OQ-03).
- **Outcome:** for each at-risk order on a test date, its delivery as recorded in the full data: on time, late (OV-03 BR14 v0.5), or no delivery recorded. Late rate = late ÷ delivered; orders with no delivery are counted separately (§13 OQ-02).
- **Output:** per level, pooled over the test dates and per date, beside the same figures for eligible orders not at risk. The output is recorded in the plan's evidence (intent OQ-16, default).

| Intent rule | Enforced in | Order of checks | Failure → error code |
|---|---|---|---|
| BR21, BR29 | `risks/service.py` | 1 | — |
| BR22, BR23, BR37 | `risks/service.py` (eligibility query) | 2 | — |
| BR25, BR30 | `risks/service.py` (rule functions) | 4 | — (a rule returns `not_available`) |
| BR24, BR26, BR27 | `risks/service.py` | 5 | — |
| BR28 | `risks/service.py` | 6 | — |
| BR31 | `risks/router.py` (parse) → `risks/service.py` (filter) | 8 | 422 for bad `level`, `risk`, `page` |
| BR32–BR35 | `features/risks/`, `AtRiskOrdersPage.tsx` | display | — |
| BR34 (data) | `risks/service.py` | 2 | `RISK_DATA_UNAVAILABLE` |
| BR36 | `risks/evaluate.py` | — | exit 1 when the database is missing |

## 8. Error handling

| Code | HTTP/type | Message (from intent §11) | Raised where | Side effects on failure |
|---|---|---|---|---|
| `RISK_DATA_UNAVAILABLE` | 503 `{"detail": {"code", "message"}}` | "At-risk orders are not available right now." | `risks/service.py` when a needed table is missing or `olist_orders` is empty; `get_db` 503 when the file is missing | None (read-only; nothing is cached on failure) |
| FastAPI validation | 422 (FastAPI's standard body) | Not shown: the UI only sends listed values | FastAPI, before project code | None |

The web API module maps every non-2xx response, a network failure or a body of the wrong shape to the error kind `unavailable`, as OV-01 to OV-03 do. An abort is rethrown unchanged.

## 9. Security, privacy and permissions

| Concern | Design |
|---|---|
| Authorization | None, by decision: there is no sign-in, and the product owner accepted that individual orders are visible to anyone who can reach the app (intent OQ-04; constitution.md §3.5.2). |
| Input sanitisation | `level` and `risk` are enums and `page` an integer ≥ 1, validated by FastAPI. Text filters are compared in Python with values already read, never put into SQL. All SQL values are bound with `?`; table and column names are fixed in the code (constitution.md §3.2.4). |
| Data exposure | Record-level data, approved here and in intent OQ-04 (constitution.md §2.4): order ID, seller ID and seller state, customer state, product categories, dates and rule results. Withheld: customer IDs, customer city and postcode, prices, payments, reviews. Nothing is logged. |
| Secrets | None. No OpenAI call. |
| Server-side enforcement vs UI hints | Eligibility, rules, level, score, ranking and filters run on the server. The page only displays them; its filter lists come from the server. |

## 10. Non-functional considerations

| Area | Requirement or approach |
|---|---|
| Performance | The two heaviest history queries take about 3.5 s and 1.8 s on the full data (measured 2026-12-29), so scoring runs once per database file and `D` and is cached in process memory (§7 step 7), with a lock so that concurrent first requests compute once. Target: the first request after start-up or re-import within 15 s; later requests within 200 ms. The plan measures both. |
| Accessibility | Labelled filter controls; level shown as a word; the table has a caption and column headers; messages in a live region; keyboard-operable buttons with visible focus; matches the existing pages. |
| Compatibility / backward compatibility | Additions only. `/api/orders/*` and `/api/dataset` are unchanged. `/` and every path other than `/risks/orders` render the overview exactly as today. The OV-01 to OV-03 tests must pass unchanged (AC-43; constitution.md §4.8.2). |
| Observability | N/A: the project has no logging or metrics. |

## 11. Alternatives considered

| Option | Pros | Cons | Decision |
|---|---|---|---|
| Score once per database file, cache in memory | Fast after the first request; no stored data; follows a re-import automatically | First request is slow; memory per process | Chosen |
| Score on every request | Simplest | Several seconds per page or filter change | Rejected |
| Store the scores in the database at import | Fast always | The import is the only writer and the imported snapshot must not hold derived data (constitution.md §2.1, §3.4.10 by analogy); needs a data-model change | Rejected |
| Path check in `App.tsx`, plain links | No new dependency; matches the existing plain `<a href>` menu | Full page load on navigation | Chosen |
| A routing library | Client-side navigation | A new dependency needing approval (constitution.md §3.1.2); more than one extra page needs | Rejected |
| Rules in SQL | One query | Hard to test rule by rule and to explain "Not available" per rule (DR-04) | Rejected: SQL fetches facts, Python applies rules |

## 12. Design risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The first request is slow (over 15 s) on slower machines | Medium | Medium | The plan measures it; the page shows its loading state; indexes are not changed by this story |
| Production does not serve `index.html` for `/risks/orders` (no production serving exists, `docs/architecture.md` A7) | High once deployed | Medium | Works in the dev server; recorded as §13 OQ-05 |
| The local database's 20 demo orders distort manual checks (they are on 17 Oct 2018, not on `D`) | High until rebuilt | Low | Rebuild before the plan's baseline (intent OQ-14, §13 OQ-07) |
| OV-02 BR8 or OV-03 BR14/BR15 change before those stories are done | Low | Medium | Linked by version; a change comes back through intent OQ-19 |
| Few orders are at risk on `D` (5.9% of eligible orders were later late) | Medium | Low | The evaluation (§7.2) shows whether the levels separate late orders; thresholds can change after it (intent OQ-06) |
| The cache serves stale results if the file is replaced with the same size and time | Low | Low | The import replaces the file, which changes its modified time |

---

## GATE 2 — Spec approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status spec-approved. -->

**Approver checklist**

- [x] Every intent item is mapped in §2, and nothing out of scope is designed.
- [x] The design follows the project architecture and conventions (§4).
- [x] Contracts §§4–8 are complete and backward compatible, or the breakage is accepted.
- [x] Security and non-functional requirements are addressed (§§9–10).
- [x] Risks are acceptable (§12), and no open question in §13 blocks Gate 2.

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 29-12-2026 |v0.1 |

On approval the human sets status: `spec-approved`.

---

# Part C — Tracking

## 13. Open questions

Columns follow constitution.md §5. "Blocking" means it blocks Gate 2. The owner is the technical lead unless stated.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | Intent OQ-21 is open and must be settled before Gate 2: (a) two separate state filters, (b) English category names, (c) the seller filter as a list. This spec applies (a) and (b) as proposed and chooses a list for (c) (§6.2). Please answer intent OQ-21. | The filter contract in §6.1 and the controls in §6.2. | blocking | Agent / 2026-12-29 | Product owner (intent OQ-21) | answered | Devika, 2026-12-29 (intent OQ-21): "Accept the proposed answers." Two separate state filters, English category names, seller filter as a list, as designed in §6.1–§6.2. |
| OQ-02 | AC-39 late rate: late ÷ delivered, with "no delivery recorded" counted separately (as OV-03 keeps "No outcome recorded" apart), rather than counting undelivered orders as late? | What the recorded late rate means (BR36). | non-blocking: applies as proposed until answered; the counts of both are printed either way | Agent / 2026-12-29 | Technical lead | open | |
| OQ-03 | AC-39 test dates: month ends from 31 July 2017 to 31 May 2018 (11 dates)? | Which past dates the levels are tested on. | non-blocking: applies as proposed until answered; changing the list changes only the command's input | Agent / 2026-12-29 | Technical lead | open | |
| OQ-04 | Page size 50, with Previous/Next? | Page length. | non-blocking: a constant | Agent / 2026-12-29 | Technical lead | open | |
| OQ-05 | Production serving of `/risks/orders` is undecided for the whole project (`docs/architecture.md` A7). Accept dev-server-only serving for this story? | A direct link to the page fails in production without it. | non-blocking: no production deployment exists; it belongs to the project-wide serving decision | Agent / 2026-12-29 | Technical lead | open | |
| OQ-06 | Who approves this spec at Gate 2? `spec_approver` is blank because no one was named. (OV-01 to OV-03: Devika.) | Gate 2 cannot be recorded without an approver. | blocking | Agent / 2026-12-29 | Technical lead | answered | Devika, 2026-12-29: `spec_approver: Devika` set and the Gate 2 table recorded by Devika. |
| OQ-07 | Rebuild `data/olist.db` with `npm run data:import` before the plan's baseline, to remove the 20 demo orders (intent OQ-14)? | The manual check of AC-37 on the real data shows 20 orders on 17 Oct 2018 otherwise. | non-blocking: automated tests use temporary databases; needed before the plan's baseline | Agent / 2026-12-29 | Technical lead | open | |
| OQ-08 | Category filter for an order whose items are in several categories: the order matches when any of its items is in the chosen category? | Which orders a category filter shows (BR31). | non-blocking: applies as proposed until answered; it does not change any rule | Agent / 2026-12-29 | Product owner | open | |
| OQ-09 | Show the seller as the first 8 characters of its ID, with the full ID on hover and for screen readers? Olist has no seller names. | How sellers read in the table. | non-blocking: display only | Agent / 2026-12-29 | Product owner | open | |
| OQ-10 | Should route average transit leave out deliveries dated before their carrier handover (negative transit days), or count them as 0? §7 step 3 counts them as they are. | RK1 and RK3 compare against the route average. On the Olist data 20 of 82,263 deliveries by D (0.02%) are negative, so the effect is very small. | non-blocking: data-quality refinement; the approved formula is used meanwhile | Agent (code-review, plan T12) / 2026-12-29 | Technical lead | assumed | Assumed by agent: keep the approved formula in §7 step 3 unchanged (2026-12-29). Relied on by: `service.py` route stats. |

## 14. References

| Reference | Used for |
|---|---|
| constitution.md (v0.3) | Stack, slices, SQL, error shape, record-level data (§2.4), identity (§3.5), completed stories (§4.8) |
| CLAUDE.md | Adding a business area on both sides; the `/api` router; commands |
| docs/architecture.md | A2–A3 slices and boundaries, A6 database, A7 serving |
| docs/domain.md | Entities, statuses, menu (§4.3) |
| tasks/work/OV-04/OV-04/intent.md v0.3 | Source of every requirement |
| tasks/work/OV-02/intent.md v0.5 BR8; tasks/work/OV-03/intent.md v0.5 BR14, BR15 | Linked rules |
| `apps/api/app/modules/orders/{router,service,schemas}.py` | Router, error and schema patterns |
| `apps/web/src/features/orders/api.ts`, `apps/web/src/components/AppLayout.tsx`, `apps/web/src/App.tsx` | API module, error kinds, menu and page shell |
| `apps/api/app/db/olist.py` | Table and column names, indexes |

## 15. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-29 | 0.1 | → draft | Agent | Created from intent OV-04 (#55) v0.3, approved at Gate 1 by Devika (2026-12-29). Query timings measured on `data/olist.db`. |
| 2026-12-29 | 0.1 | draft → spec-review | Agent | Parts A–B filled in; every S, BR and AC of the intent mapped in §2. 9 open questions, 2 blocking Gate 2 (OQ-01, OQ-06). Ready for Gate 2 review. |
| 2026-12-29 | 0.1 | spec-review → spec-approved | Devika | `spec_approver` set; Gate 2 checklist ticked; "Approved", Devika, 29-12-2026, v0.1, while OQ-01 (blocking) was open. |
| 2026-12-29 | 0.2 | — (spec-approved) | Agent | Recorded answers to OQ-01 (intent OQ-21) and OQ-06 (constitution.md §5.6). Both match the approved design: Parts A–B and contracts §§4–8 unchanged. No blocking question open. |
| 2026-12-29 | 0.3 | spec-approved → in-delivery | Agent | Created and linked `tasks/work/OV-04/OV-04/plan.md` v0.1. Parts A–B unchanged. |
| 2026-12-29 | 0.4 | — (in-delivery) | Agent | Delivery status (plan T11): built as designed; deviations are recorded in plan §18 (#1–#6), all minor, none changes a contract in §§4–8. Parts A–B unchanged. |
| 2026-12-29 | 0.5 | — (in-delivery) | Agent | Added OQ-10 (`assumed`) from the T12 code review (plan §18.1 R4). Parts A–B and contracts §§4–8 unchanged. |
