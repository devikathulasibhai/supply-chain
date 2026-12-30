---
spec_id: OV-07
title: View demand trends
intent: tasks/work/OV-07/intent.md
plan: tasks/work/OV-07/plan.md
status: in-delivery
version: 0.9
author: Agent
spec_approver: Devika
created: 2026-12-30
last_updated: 2026-12-30
issue: 7
parent: null
depends_on: []
---

# View demand trends — Technical Specification

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Paths adapted to tasks/work/<STORY-ID>/ per constitution.md §4.1. -->

Before acting, check the intent's status; if it isn't `intent-approved` or `in-delivery`, stop and report.

| Spec status | What the agent may do |
|---|---|
| `draft` | Read the intent, the project docs and the code. Fill in Parts A–B. Do not write code. |
| `spec-review` | Wait. Revise only when a reviewer asks. |
| `spec-approved` | Create `tasks/work/OV-07/plan.md`, link it in `plan:`, set status `in-delivery`. Do not edit Parts A–B. |
| `in-delivery` | Read-only, except §13 (Open questions and decisions) and §15 (Change log). |
| `done` / `rejected` / `on-hold` | No changes, except recording an owner's answer to an open question (constitution.md §5.7). |

1. Never approve a gate. Never set `spec-approved` or `done`. Never fill in an approver, a decision or `spec_approver`.
2. Design only. No sequencing, tasks or estimates; those belong in the plan.
3. The intent is the source of truth. If the intent is wrong or incomplete, record it in §13, set this spec to `on-hold`, and set the intent to `intent-review`.
4. Contracts §§4–8 are frozen after approval. Any change to them sends this spec back to `spec-review`.
5. Never invent requirements. Every design element must trace to a row in §2.
6. Keep the change log (§15) current on every status change and review round.
7. **Assume visibly, never silently** (constitution.md §5). If anything is unclear, missing or conflicting, raise an open question with your best matching assumption (status `assumed`) and carry on. Stop only for the cases in constitution.md §5.3, which stay `open`.

---

# Part A — Requirements traceability

## 1. Source intent

| Field | Value |
|---|---|
| Intent | [OV-07](intent.md) v0.5 (Gate 1 re-approved 2026-12-30 for OQ-15; first approved at v0.1) |
| Approved on | 2026-12-30 |
| Approved by | Devika |
| Objective | Operations users can tell, from the overview alone, whether demand over the last 28 days rose or fell compared with the 28 days before, and which categories drove the change, without being misled by small or random movements. Baseline: not possible in the application today (§4). Target: the figures, the change and the category lists for `D` are shown, and every category labelled increasing or decreasing meets BR101. The issue gives no numeric success measure (§14 OQ-12). |
| Out of scope | O1–O10 (intent §5.2): explaining why demand changed; price or promotion analysis; single-product trends; category, seller and location filters (OV-10); period choice or product view on the demand page (DM-01); the full label list and "variable" labels (DM-05); forecasts (OV-08); Recorded/Estimate labels and refresh date (OV-11); alerts or exceptions; revenue. These must not be designed or built. |

## 2. Requirement mapping

| Intent ref (S/BR/AC) | Technical requirement | Design section |
|---|---|---|
| S1 | `GET /api/demand/trend` returns one daily unit value for every day of the chart window, at least the 56 days ending on `D`; the overview's demand section draws them. | §6.1, §6.2, §7.1 |
| S2 | The response carries `total`, `previous_total` and `change_percent` for the two fixed 28-day periods; the section shows them. | §6.1, §6.2, §7.1 |
| S3 | The response carries `increasing` and `decreasing`, each at most five categories that pass the label test. | §6.1, §7.2 |
| S4 | `GET /api/demand/categories/{key}` and the page `/demand/categories/<key>` show one category's chart, total, change and table. | §6.1, §6.2, §7.3 |
| S5 | Every chart has a "Show values as a table" control listing every day and the totals. | §6.2 |
| S6 | The optional `from` query parameter moves only the chart's start, never earlier than the first recorded order day; the section shows the date range note, and the "chart start limited" message when the start was limited (§13 OQ-10, OQ-11). | §6.1, §6.2, §7.1 |
| S7 | The response carries `data_date`, `period` and `previous_period`; the section states them. | §6.1, §6.2 |
| BR97 | Units are counted as `olist_order_items` rows joined to `olist_orders` on `order_id`, grouped by the first 10 characters of `order_purchase_timestamp`, with no filter on `order_status`. | §7.1 |
| BR98 | `D` is the constant `DATA_DATE` in `app/modules/risks/service.py` (OV-04), imported, never redefined; every query has an upper bound of `D`. | §4, §7.1 |
| BR99 | The periods are worked out on the server from `D` alone: `[D−27, D]` and `[D−55, D−28]`; `from` is never used for them. | §7.1 |
| BR100 | `change_percent` is unrounded, and `null` when `previous_total` is 0; the UI rounds it to a signed whole number, half away from zero, as OV-01 does. | §6.1, §6.2 |
| BR101 | The label test in §7.2: at least 20 units, a change of at least 15%, and an exact two-sided chance test below 1 in 20. | §7.2 |
| BR102 | Categories failing any part of §7.2 are never returned in either list. | §7.2 |
| BR103 | Lists are sorted by the size of the change in units (descending), then the shown name (case-insensitive), and cut to five; each item carries both periods' units, the change and the label key. | §6.1, §6.2, §7.2 |
| BR104 | Chart start = the earlier of `from` and `D−55`, but never before the first recorded order day `F` (4 September 2016 in the current data); the chart always ends on `D` and always holds at least the 56 days ending on `D`. | §6.1, §6.2, §7.1 |
| BR105 | The category endpoint applies §7.1 to one category; `uncategorised` is the key for products with no category; the shown name falls back to the stored name. | §6.1, §7.3 |
| BR106 | No filter parameters now; the design keeps the category, seller and location filters to OV-10, whose spec adds them to these endpoints. | §6.1, §11 |
| BR107 | The daily series has one entry per day, with 0 for days without units; the table lists the same entries and the totals. | §6.1, §6.2, §7.1 |
| BR108 | A database error answers 503 `DEMAND_DATA_UNAVAILABLE`; the UI shows the §11 message and no figures. | §6.2, §8 |
| BR109 | Only `olist_*` tables are read; `retail_store_inventory` is never queried. | §7.1 |
| AC-104 | Default request: `chart.days` = 56, `chart.end` = 2018-06-30, 56 daily entries, zeros present; the section states `D`. | §6.1, §7.1 |
| AC-105 | Counting each item row, Cancelled included, and orders with no items adding nothing. | §7.1 |
| AC-106 | For the current data: `total` 6,709, `previous_total` 6,791, shown as "−1%". | §6.1, §7.1 |
| AC-107 | At most five per list, sorted by change in units, each with both units, the change and a word label. | §6.2, §7.2 |
| AC-108 | §7.2 excludes too-small, under-15% and could-be-chance categories. | §7.2 |
| AC-109 | Selecting a listed category opens `/demand/categories/<key>`, which shows that category's 56 days, total, change, `D` and a link back. | §6.2, §7.3 |
| AC-110 | Each chart's table holds every daily entry, adding up to the totals shown. | §6.2 |
| AC-111 | `from` before `D−55` moves the chart start only; `from` before `F` gives a chart starting on `F` with `chart_start_limited` true and the §11 "chart start limited" message; an unknown key answers 422 `CATEGORY_NOT_FOUND` and the page shows "This category was not found." | §6.1, §7.1, §7.3, §8 |
| AC-112 | 503 on either endpoint shows the §11 message; other sections keep working. | §6.2, §8 |
| AC-113 | Every query bounds purchase dates by `D`; the 20 demo orders (October 2018) can never count. | §7.1 |
| AC-114 | No existing route, schema or component changes behaviour; their tests run as regression. | §4, §10 |

---

# Part B — Technical design

## 3. Design overview

A new `demand` area, built the same way as `orders` and `risks`, adds two read-only endpoints. One serves the overview summary and one serves a single category's page. Both count order-item rows per purchase day up to the fixed data date `D` (30 June 2018), which is imported from OV-04's risk service so the two stories always agree. The server works out every figure: the two fixed 28-day totals, the change, the daily series and the category labels. It uses one plain SQL query per request and an exact chance test in stdlib Python, so no new dependency is needed. The web app adds a demand section to the overview, below the delivery section. It passes in the start of the overview's period, which only moves the chart. The web app also adds a category page. Every chart has a native, collapsible table of its values. No AI is used.

```mermaid
flowchart LR
    O[OverviewPage] -->|period.start| S[DemandTrend section]
    S -->|GET /api/demand/trend?from=| R[demand router]
    P[CategoryDemandPage] -->|GET /api/demand/categories/key| R
    R --> V[demand service]
    V -->|DATA_DATE| K[risks.service]
    V -->|read-only SQL| DB[(olist.db)]
```

## 4. Architecture impact

| Layer/module | Impact | Pattern followed | Doc reference |
|---|---|---|---|
| `apps/api/app/modules/demand/` (`router.py`, `service.py`, `schemas.py`, `__init__.py`) | new | Feature slice: thin router, SQL and rules in the service, Pydantic responses (§13 OQ-01) | constitution.md §3.2.1–3.2.4; CLAUDE.md Architecture |
| `apps/api/app/main.py` | modified: include the demand router under `/api` | Routers under the `/api` router | constitution.md §3.2.2 |
| `apps/api/app/modules/risks/service.py` | none: `DATA_DATE` is imported, not changed (§13 OQ-08) | As `investigations/agent.py` already imports it | OV-04 BR21 (intent v0.6) |
| `apps/api/app/db/session.py` (`get_db`) | none: used as is | Read-only connection | constitution.md §3.2.5 |
| `apps/web/src/features/demand/` (`api.ts`, `DemandTrend.tsx`, `DailyUnitsChart.tsx`, `UnitsTable.tsx`, `CategoryList.tsx`) | new | One API module per feature; typed error kinds (§13 OQ-07) | constitution.md §3.3 |
| `apps/web/src/pages/CategoryDemandPage.tsx` | new | Page per route, as `RisksPage.tsx` | — |
| `apps/web/src/pages/OverviewPage.tsx` | modified: adds `<DemandTrend from={period?.start} />` after `DeliveryPerformance`; nothing else changes | As OV-02, OV-03 and OV-13 added their sections | — |
| `apps/web/src/App.tsx` | modified: one route, `/demand/categories/<key>` | Path matching as for `/risks` | — |
| `apps/web/src/styles/app.css` | modified: classes for the new section, reusing the theme variables | Existing `chart__` and `card` styles | — |
| OV-01 files (`DailyOrdersChart.tsx`, `orders/api.ts`, `orders/service.py`) | none: not edited (§13 OQ-07) | Completed story protected | constitution.md §4.8 |

## 5. Data model changes

None. Nothing is stored; both endpoints only read the imported database.

| Aspect | Strategy |
|---|---|
| Seed/fixture data | Tests build a small temporary Olist database with known orders, items, products and categories, as the existing API tests do (`apps/api/tests/conftest.py`). |
| Reset | Each test gets a fresh temporary database. The real `data/olist.db` is only read. |

## 6. Interface contracts

### 6.1 API

| Method | Path | Request | Success | Errors |
|---|---|---|---|---|
| GET | `/api/demand/trend` | Query `from` (optional, ISO date): the overview period's start. It only moves the chart's start, and never before `F` (BR104; §7.1 step 2). Any valid date is accepted; one before `F` is not an error. | 200 `DemandTrend` | 503 `DEMAND_DATA_UNAVAILABLE`; FastAPI's own 422 for a malformed date (the UI never sends one) |
| GET | `/api/demand/categories/{key}` | Path `key`: a stored `product_category_name`, or `uncategorised` (§13 OQ-04). No `from` (§13 OQ-06). | 200 `CategoryDemand` | 422 `CATEGORY_NOT_FOUND`; 503 `DEMAND_DATA_UNAVAILABLE` |

**Response shapes** (`schemas.py`; dates are ISO `YYYY-MM-DD`)

```text
DateRange      { start: date, end: date }
ChartRange     { start: date, end: date, days: int }
DailyUnits     { date: date, units: int }
CategoryRef    { key: str, name: str }
CategoryTrend  { category: CategoryRef,
                 units: int,                 # last 28 days
                 previous_units: int,        # 28 days before
                 change_units: int,          # units − previous_units
                 change_percent: float|None, # unrounded; None when previous_units is 0
                 label: "increasing" | "decreasing" }
LabelRule      { min_units: 20, min_change_percent: 15, max_chance: 0.05 }

DemandTrend    { data_date: date,            # D, 2018-06-30
                 period: DateRange,          # D−27 … D
                 previous_period: DateRange, # D−55 … D−28
                 chart: ChartRange,          # earlier of from and D−55 … D
                 chart_follows_range: bool,  # true when from moved the start
                 chart_start_limited: bool,  # true when from was before F and the start was set to F
                 total: int, previous_total: int,
                 change_percent: float|None, # None when previous_total is 0
                 daily: DailyUnits[],        # one per chart day, oldest first
                 increasing: CategoryTrend[],# ≤ 5, §7.2 order
                 decreasing: CategoryTrend[],# ≤ 5, §7.2 order
                 label_rule: LabelRule }

CategoryDemand { data_date, period, previous_period, chart (always 56 days),
                 category: CategoryRef,
                 total, previous_total, change_percent, daily }
```

The `daily` totals over `period` and `previous_period` always equal `total` and `previous_total`.

### 6.2 UI

| Component | Change | Loading / Empty / Error / Success states | Visibility conditions |
|---|---|---|---|
| `DemandTrend` (overview section) | new. Heading "Units ordered, as of 30 June 2018" (from `data_date`). The period line from intent §11. The 28-day total and the change (signed whole %, or "No earlier units to compare"). The date range note, and, when `chart_start_limited` is true, the intent §11 "chart start limited" message with the date taken from `chart.start` ("The chart starts on 4 September 2016, the first day with recorded orders."). The chart, table control and two category lists. | Loading: section marked busy; earlier data stays dimmed while a new `from` loads. Empty: N/A, since every chart day has a value (BR107); an empty list shows its §11 sentence. Error: "Demand trends are not available right now." and no figures. Success: as described. A stale response is dropped (AbortController, as `OrderVolume`). | Always on the overview. It is not hidden when the order volume section fails; it then requests without `from`. |
| `DailyUnitsChart` | new: plain SVG bars, one per day, keyboard and pointer selection showing date and units (as `DailyOrdersChart`, which is not changed). | Drawn only with data | Inside `DemandTrend` and the category page |
| `UnitsTable` | new: a `<details>` with summary "Show values as a table", holding a `<table>` with Date and Units columns, one row per day, and a footer row for each period's total. | Rendered with the chart | Under every chart |
| `CategoryList` | new: two lists, "Clearest increases" and "Clearest decreases". Each item shows the category name as a link to `/demand/categories/<key>`, the units in both periods, the change ("+37%", or "New in this period"), and the label word "Increasing" or "Decreasing". The label meaning sentence (intent §11) appears below. | Empty list: its §11 sentence | Inside `DemandTrend` |
| `CategoryDemandPage` (`/demand/categories/<key>`) | new: title from the category name; `D`, the period line, total and change, chart, table and "Back to overview" link. | Loading: busy. Error 503: "Demand for this category is not available right now." Error 422: "This category was not found." with "Back to overview". Success: as described. | Anyone reaching the URL |
| `OverviewPage` | modified: renders `DemandTrend` after `DeliveryPerformance`. | — | — |

Numbers use the same grouping as the overview (`6,709`). Labels are always words, never only colour or arrow (BR103). The web app never shows the server's `message`; it maps error codes to kinds (`unavailable`, `not-found`).

### 6.3 Other interfaces

| Type | Name | Change | Contract |
|---|---|---|---|
| Web route | `/demand/categories/<key>` | new | `<key>` is URL-encoded and is the API's `key` |
| Config / env | — | none | No new setting. `D` is a code constant shared with OV-04. |

## 7. Business logic and validation

### 7.1 Daily units, periods and totals

1. `D = risks.service.DATA_DATE`. `period = [D−27, D]`, `previous_period = [D−55, D−28]`, `base_start = D−55` (BR98, BR99).
2. `F` = the first day of `MIN(order_purchase_timestamp)` in `olist_orders` (one indexed query; 2016-09-04 in the current data). `floor = min(F, base_start)`, or `base_start` when there are no orders, so the chart never holds fewer than 56 days (§13 OQ-11). `requested = min(from, base_start)` when `from` is given, else `base_start`. `chart_start = max(requested, floor)`; `chart_end = D`; `chart_follows_range = chart_start < base_start`; `chart_start_limited = requested < floor` (BR104; §13 OQ-10). `from` later than `D` therefore leaves 56 days, and the longest possible chart runs from `F` to `D` (665 days in the current data).
3. One query counts units per day in `[chart_start, D]`:
   `SELECT substr(o.order_purchase_timestamp,1,10) AS day, COUNT(*) AS units FROM olist_order_items i JOIN olist_orders o ON o.order_id = i.order_id WHERE o.order_purchase_timestamp >= ? AND o.order_purchase_timestamp < ? GROUP BY day`, with `chart_start` and `D+1` bound as `?`. No status filter (BR97, AC-105). Orders with no items have no rows (AC-105). The upper bound excludes everything after `D`, including the demo orders (AC-113).
4. The series fills every day of the chart range, using 0 where no row exists (BR107).
5. `total` and `previous_total` are sums of the series over each period. `change_percent = (total − previous_total) / previous_total × 100`, or `None` when `previous_total` is 0 (BR100).
6. A `sqlite3.Error` from any query raises `DemandDataUnavailable` (§8).

### 7.2 Category labels (BR101–BR103)

1. One query counts units per category in each period over `[D−55, D]`, as in §7.1 step 3, joining `olist_products` on `product_id` and grouping by `product_category_name`. A `NULL` category gives the key `uncategorised`. The shown name is `product_category_name_english` from a `LEFT JOIN` on `olist_product_category_name_translation`, else the stored name, else "Uncategorised" (§13 OQ-04). An item whose product row is missing counts in the overview total, but in no category.
2. For each category, `a` is its units in `period`, `b` is its units in `previous_period`, and `n = a + b`. It is labelled only if all of these hold:
   - **Volume:** `n ≥ 20` (D14).
   - **Size:** `b = 0`, or `|a − b| × 100 ≥ 15 × b`, compared in integers (D13).
   - **Chance:** an exact two-sided binomial test gives `p < 0.05` (D13; §13 OQ-02). If demand had not changed, each of the `n` units would be equally likely to fall in either period (equal lengths). With `k = min(a, b)`, `p = min(1, 2 × Σ_{i=0..k} C(n, i) / 2ⁿ)`. It is computed exactly with integers (`math.comb`), so `p < 1/20` is tested without floating-point error.

   The label is "increasing" when `a > b` and "decreasing" when `a < b`. `a = b` is never labelled.
3. Each list is sorted by `|change_units|` descending, then by the shown name (case-insensitive), then by key, and cut to five.
4. With the current data, the rule gives 5 increasing categories (health_beauty +230 units, pet_shop, stationery, furniture_living_room, signaling_and_security) and 6 decreasing ones (furniture_decor −147, garden_tools, cool_stuff, office_furniture, books_technical, food_drink). The overview lists the first five decreasing (§4 of the intent; queried 2026-12-30).

### 7.3 Category page

1. Validate `key`. It must equal a non-null `product_category_name` in `olist_products`, or be `uncategorised` while at least one product has no category. Otherwise the service raises `CategoryNotFound` (§13 OQ-09). Matching is exact; the key is bound as `?` and never built into SQL.
2. Apply §7.1 to that category only (adding `p.product_category_name = ?` or `IS NULL`), with the chart fixed at 56 days (§13 OQ-06).

| Intent rule | Enforced in | Order of checks | Failure → error code |
|---|---|---|---|
| BR97 | `demand/service.py` daily query | §7.1.3 | — |
| BR98 | `demand/service.py` (imported `DATA_DATE`; every query's upper bound) | §7.1.1, §7.1.3 | — |
| BR99 | `demand/service.py` | §7.1.1 | — |
| BR100 | service (`change_percent`); `features/demand/api.ts` (format) | §7.1.5 | — |
| BR101, BR102 | `demand/service.py` label test | §7.2.2 | — |
| BR103 | service (sort, cut); `CategoryList` (words) | §7.2.3 | — |
| BR104 | service (chart range); `DemandTrend` (note) | §7.1.2 | FastAPI 422 for a malformed `from` |
| BR105 | service (key check, then §7.1) | §7.3.1, §7.3.2 | `CATEGORY_NOT_FOUND` |
| BR106 | none now; OV-10 | — | — |
| BR107 | service (fill), `UnitsTable` | §7.1.4 | — |
| BR108 | router (503), components (message) | §7.1.6 | `DEMAND_DATA_UNAVAILABLE` |
| BR109 | service (only `olist_*` tables) | — | — |

## 8. Error handling

| Code | HTTP/type | Message (from intent §11) | Raised where | Side effects on failure |
|---|---|---|---|---|
| `DEMAND_DATA_UNAVAILABLE` | 503 | "Demand trends are not available right now." on `/trend`; "Demand for this category is not available right now." on `/categories/{key}` | `demand/service.py` on `sqlite3.Error`; mapped in `router.py` | None (read-only) |
| `CATEGORY_NOT_FOUND` | 422 | "This category was not found." | `demand/service.py` §7.3.1; mapped in `router.py` (§13 OQ-03) | None |

The shape is `{"detail": {"code": ..., "message": ...}}` (constitution.md §3.2.7). A malformed `from` gets FastAPI's default 422. The UI never sends one, and treats any unexpected answer as `unavailable`.

## 9. Security, privacy and permissions

| Concern | Design |
|---|---|
| Authorization | None, by decision: there is no sign-in, and both endpoints are open to anyone who can reach the application (intent §14 OQ-10, accepted at Gate 1; constitution.md §3.5.2). |
| Input sanitisation | `from` is parsed by FastAPI as a `date`. `key` is bound as a `?` parameter and checked against stored values before use. No value is formatted into SQL. |
| Data exposure | Aggregates only: units per day and per category. No order, customer, seller or product ID is returned or logged (constitution.md §2.4). |
| Secrets | None used. |
| Server-side enforcement vs UI hints | Periods, `D`, the label test, sorting and the five-item cut are all on the server. The UI only formats. |

## 10. Non-functional considerations

| Area | Requirement or approach |
|---|---|
| Performance | Each endpoint answers within 1 s on the full data for the default request. It runs two grouped queries over at most 56 days (about 13,500 item rows), using the existing index on `order_purchase_timestamp`. A very early `from` returns at most one entry per day from `F` to `D` (665 entries in the current data) (§12). |
| Accessibility | The chart has keyboard selection, as OV-01's does. Every chart has a real `<table>` (AC-110), and labels are in words. Colours come from the theme. |
| Compatibility / backward compatibility | Purely additive: no existing route, schema, component or file of a completed story changes behaviour. The OV-01 to OV-04, DR-04, OV-13, DR-06 and DR-07 tests run as regression (AC-114). |
| Observability | None added: read-only endpoints, as in OV-01. |

## 11. Alternatives considered

| Option | Pros | Cons | Decision |
|---|---|---|---|
| New `demand` module with two endpoints | Matches the business area that OV-08 and DM-01 to DM-05 will extend; keeps OV-01's files untouched | Some chart code is duplicated from OV-01 | Chosen |
| Add units to `GET /api/orders/volume` | One request | Changes a completed story's contract (constitution.md §4.8); mixes orders and units | Rejected |
| Generalise OV-01's `DailyOrdersChart` for reuse | No duplication | Edits a completed story's file | Rejected for now (§13 OQ-07) |
| Normal-approximation (z) chance test | Simple | Inaccurate for the small counts near the 20-unit floor | Rejected for the exact binomial test |
| Add `scipy` for the test | Ready-made test | A new dependency (constitution.md §3.1.2) for about 10 lines of stdlib code | Rejected |
| Category page that follows the overview's date range | Consistent with the section | Intent BR105 and AC-109 fix it at 8 weeks; DM-01 owns period choice | Rejected (§13 OQ-06) |

## 12. Design risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Units on the same order are not independent (22.6% of units in the 8 weeks are on orders with several units), so the chance test slightly overstates confidence | Medium | Low | Accepted as a starting rule, stated in §13 OQ-02; DM-05 may refine it. |
| A very early `from` (OV-01 allows any date) would return one entry per day back to that date | Low | Low | The chart never starts before `F` (§7.1 step 2; §13 OQ-10, superseding OQ-05), so the response holds at most `F` to `D`. |
| `D` changes in OV-04 and silently moves this story's figures | Low | Medium | Intended: BR98 says the same date. One shared constant, plus a test that pins the current figures. |
| Category names are snake_case English (e.g. `health_beauty`) and read awkwardly | Medium | Low | Shown as stored, as the risk pages do (§13 OQ-04). |

---

## GATE 2 — Spec approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status spec-approved. -->

**Approver checklist**

- [x] Every intent item is mapped in §2, and nothing out of scope is designed.
- [x] The design follows the project architecture and conventions (§4).
- [x] Contracts §§4–8 are complete and backward compatible, or the breakage is accepted.
- [x] Security and non-functional requirements are addressed (§§9–10).
- [x] Risks are acceptable (§12).
- [x] No `open` blocking question in §13 (constitution.md §5.3); every `assumed` question in §13 is reviewed. Approving accepts each assumption unless it is overridden in Notes, and the agent then records it as `answered` ("Assumption accepted at Gate 2").

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-30 | v0.1 |
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-30 | v0.6 |

On approval the human sets status: `spec-approved`.

---

# Part C — Tracking

## 13. Open questions and decisions

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | "Demand" is not one of the listed business areas (products, suppliers, inventory, orders, shipments). Should it be a new area, or go under `products` or `orders`? | Where OV-08 and DM-01 to DM-05 will build (§4). | non-blocking: a folder name, easy to move before others build on it | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: a new `demand` area on both sides (`app/modules/demand/`, `src/features/demand/`), as CLAUDE.md says to add new areas the same way (2026-12-30). |
| OQ-02 | Which test makes a change "unlikely to be chance" (intent BR101, OQ-05)? | Which categories are labelled (§7.2). | non-blocking: the rule's wording is fixed in the intent; only the method is chosen here | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: an exact two-sided binomial test, p = 0.5, n = units in both periods, labelled when p < 0.05. Units are treated as independent, though some share an order (§12) (2026-12-30). |
| OQ-03 | Which status does an unknown category get? The constitution names 422 for invalid input and 503 for unavailable data; no route uses 404. | The error contract (§8). | non-blocking: within the existing error shape | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: 422 `CATEGORY_NOT_FOUND`, as DR-07 uses 422 for an invalid order (2026-12-30). |
| OQ-04 | How is a category keyed and named? | URLs, links and display (§6.1, §7.2). | non-blocking: display only | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: key = the stored Portuguese `product_category_name`, or `uncategorised` (no stored name uses it; checked 2026-12-30); name = the English translation as stored, else the stored name (2 categories), else "Uncategorised", as the risk pages show stored names (2026-12-30). |
| OQ-05 | Should a very early `from` be limited? | Response size (§12). | non-blocking: matches OV-01 | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: no limit, as OV-01 accepts any period (OV-01 intent §14 Q12, v0.2); intent AC-111 says the chart starts on the range's start (2026-12-30). |
| OQ-06 | Does the category page follow the overview's date range? | §6.1 `CategoryDemand`. | non-blocking: DM-01 adds period choice | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: no; it always shows the 56 days ending on `D`, per intent AC-109 and O5 (2026-12-30). |
| OQ-07 | Should OV-01's chart and change formatter be reused? They live in `features/orders`, and OV-01 is merged into `develop` (completed). | Duplication versus editing a completed story (constitution.md §3.3.1, §4.8). | non-blocking: a later refactor can merge them | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: `features/demand` gets its own `DailyUnitsChart` and change formatter, following OV-01's behaviour; OV-01's files are not edited and are not imported across features (2026-12-30). |
| OQ-08 | Where does `D` live? | One date for OV-04 and OV-07 (intent BR98). | non-blocking: internal | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: import `DATA_DATE` from `app/modules/risks/service.py`, as `investigations` already does; no copy (2026-12-30). |
| OQ-09 | Which keys does the category page accept: only categories sold in the 8 weeks, or any category in the products table? | `CATEGORY_NOT_FOUND` (§7.3). | non-blocking: widening it later is safe | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: any category of a product in `olist_products` (73, plus `uncategorised`); a category with no recent units shows zeros (2026-12-30). |
| OQ-10 | Code review during implementation (plan T13) found that `from` has no lower limit, so `GET /api/demand/trend?from=0001-01-01` builds about 737,000 daily entries, and OV-01's date fields can send such a date from the page. This reopens OQ-05 (no limit, accepted at Gate 2). Options: (a) keep no limit (as OV-01); (b) start the chart no earlier than the first day with recorded orders (4 September 2016), saying so on screen; (c) answer 422 for a `from` before that day. (b) and (c) change §6.1 and §7.1, and arguably intent AC-111 ("the chart starts on the range's start") for dates before the data begins. | Response size and chart usability (§12 row 2); the contract | blocking: a contract change; plan T13 and Gate 4 wait | Agent (code-review) / 2026-12-30 | Technical lead | answered | Devika (2026-12-30): option (b), start the chart no earlier than 4 September 2016, the first day with recorded orders, and say so on screen. This changes intent BR104 and AC-111, so it went back to the intent as OQ-15 (intent v0.4, `intent-review`); §§2, 6.1, 6.2, 7.1 and 12 are revised after Gate 1. Earlier note: recommended by agent: (b), as it keeps every real date working and changes nothing for ranges within the data. If chosen, the intent's AC-111 wording should be confirmed by the product owner. Not assumed: the decision changes an approved contract. |
| OQ-11 | How is the first recorded order day `F` found, and what if it falls inside the 56 days (a small or new database)? | §7.1 step 2 and the response field (§6.1). | non-blocking: internal design within the approved rule | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: `F` is read from the data on each request (the earliest `order_purchase_timestamp` in `olist_orders`, all statuses, as BR97 counts all statuses), not hard-coded, so a re-import moves it; the limit applies only to `from`, so the chart still always holds the 56 days ending on `D` (intent BR104 "never shows fewer than 8 weeks"); a new boolean `chart_start_limited` tells the UI to show the message, with the date taken from `chart.start` (2026-12-30). |
| OQ-12 | §6.1 says `chart_start_limited` is true when `from` was before `F` and the start was set to `F`; the §7.1 step 2 formula (`requested < floor`) also gives true when `F` falls inside the 56 days, where the chart stays at 56 days and does not start on `F`. Which wins? | The message would name a day that is not the first recorded order day. Only a database whose first order is within 56 days of `D` can reach it (tests, never the current data). | non-blocking: the two statements agree on every database where `F` is before `D−55`, the current data included | Agent (planning) / 2026-12-30 | Technical lead | assumed | Assumed by agent: §6.1 wins, as it matches intent BR104 ("the chart starts on that day and the section says so"): `chart_start_limited = requested < floor and floor == F`, so with `F` inside the 56 days the chart keeps 56 days and shows no message (2026-12-30). Used by plan T14. |
| OQ-13 | Code review (plan T18) found that a purchase timestamp that is not an ISO date made `/api/demand/trend` (and the category endpoint) answer a bare 500: §7.1 step 6 maps only `sqlite3.Error`. What should unreadable data give? | The error contract (§8) | non-blocking: same code and message as BR108 for unreadable data | Agent (code review) / 2026-12-30 | Technical lead | assumed | Assumed by agent: a `ValueError` from reading a stored date is unreadable data like a `sqlite3.Error`, so both endpoints answer 503 `DEMAND_DATA_UNAVAILABLE` with their §8 message (2026-12-30). Used by plan T18 (§18 #6). |

## 14. References

| Reference | Used for |
|---|---|
| constitution.md | Stack, slice layout, error shape, completed-story protection, open questions |
| CLAUDE.md | `/api` router, data and module layout, commands |
| docs/architecture.md | Request flow and read-only database access (Part A) |
| docs/domain.md | Order items, products and categories (§4.1) |
| [intent.md](intent.md) v0.5 | Every requirement in §2 |
| `apps/api/app/modules/orders/` | Router, service and error patterns; date bounds as text |
| `apps/api/app/modules/risks/service.py` | `DATA_DATE` (OV-04 BR21) |
| `apps/web/src/features/orders/OrderVolume.tsx`, `DailyOrdersChart.tsx` | Loading, stale-response and chart behaviour to follow |
| `data/olist.db` (read-only, 2026-12-30) | Figures in §7.2.4 and §12 |

## 15. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-30 | 0.1 | → spec-review | Agent | Created from intent OV-07 v0.2 (Gate 1 approved by Devika, 2026-12-30). 9 questions, all `assumed` and non-blocking; none open. No new dependency, datastore or AI. Ready for Gate 2. |
| 2026-12-30 | 0.2 | spec-review → spec-approved | Agent | Approval recorded from the user's instruction: Gate 2 approved by Devika (v0.1). spec_approver set to Devika; checklist ticked; OQ-01 to OQ-09 recorded as answered (assumptions accepted at Gate 2). |
| 2026-12-30 | 0.3 | spec-approved → in-delivery | Agent | Plan created at `tasks/work/OV-07/plan.md` (v0.1, `plan-review`) and linked. No change to Parts A–B. |
| 2026-12-30 | 0.4 | in-delivery → spec-review | Agent | Code review finding during implementation recorded as OQ-10 (contract: unbounded `from`), per the plan's escalation ladder. Parts A–B unchanged until the technical lead decides. |
| 2026-12-30 | 0.5 | spec-review → on-hold | Agent | OQ-10 answered by Devika (option b). It changes intent BR104 and AC-111, so per agent rule 3 the intent is set to `intent-review` (OQ-15) and this spec waits on hold; Parts A–B are revised once Gate 1 re-approves the intent. |
| 2026-12-30 | 0.6 | on-hold → spec-review | Agent | Updated to intent v0.5 (Gate 1 re-approved for OQ-15). Changed: §1 and §14 intent version; §2 S6, BR104, AC-111; §6.1 `from` row and new `chart_start_limited` field; §6.2 `DemandTrend` message; §7.1 step 2 (first recorded order day `F` as the earliest chart start); §10 performance; §12 risk row. New OQ-11 (assumed). Ready for Gate 2. |
| 2026-12-30 | 0.7 | spec-review → spec-approved | Agent | Approval recorded from the user's instruction: Gate 2 re-approved by Devika (v0.6, the start-of-chart limit). Checklist stays ticked; OQ-11 recorded as answered (assumption accepted at Gate 2). |
| 2026-12-30 | 0.8 | spec-approved → in-delivery | Agent | Plan updated to v0.7 of this spec (`tasks/work/OV-07/plan.md` v0.6, `plan-review`). OQ-12 raised (assumed, non-blocking): `chart_start_limited` follows §6.1 when `F` falls inside the 56 days. No change to Parts A–B. |
| 2026-12-30 | 0.9 | in-delivery (no change) | Agent | OQ-13 raised during plan T18 (assumed, non-blocking): a non-ISO stored purchase date answers 503 `DEMAND_DATA_UNAVAILABLE`, as unreadable data. Parts A–B unchanged. |
