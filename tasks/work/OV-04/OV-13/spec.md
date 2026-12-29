---
spec_id: OV-13
title: Clickable risk count and risk breakdown page
intent: tasks/work/OV-04/OV-13/intent.md
plan: tasks/work/OV-04/OV-13/plan.md
status: in-delivery
version: 0.6
author: Agent
spec_approver: Devika
created: 2026-12-29
last_updated: 2026-12-29
issue: 57
parent: OV-04 (#4)
depends_on: ["OV-04 (#55)"]
---

# Clickable risk count and risk breakdown page — Technical Specification

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Paths adapted to tasks/work/<PARENT-ID>/<SUB-STORY-ID>/ per constitution.md §4.1. -->

Before acting, check the intent's status; if it isn't `intent-approved` or `in-delivery`, stop and report.

| Spec status | What the agent may do |
|---|---|
| `draft` | Read the intent, the project docs and the code. Fill in Parts A–B. Do not write code. |
| `spec-review` | Wait. Revise only when a reviewer asks. |
| `spec-approved` | Create `tasks/work/OV-04/OV-13/plan.md`, link it in `plan:`, set status `in-delivery`. Do not edit Parts A–B. |
| `in-delivery` | Read-only, except §13 (Open questions and decisions) and §15 (Change log). |
| `done` / `rejected` / `on-hold` | No changes. |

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
| Intent | [OV-13 (#57)](intent.md) v0.1 (recorded as v0.2) |
| Approved on | 2026-12-29 |
| Approved by | Devika |
| Objective | An operations user can see, from the overview, how many orders are at risk on `D`, and in one step see which risks are behind them, biggest first, so that they can start with the biggest cause. Baseline: no screen shows any at-risk count today (§4). Target: the overview total, the level counts and the risk counts always agree with the at-risk list for the same `D` (issue AC7, AC8). |
| Out of scope | O1 (new or changed rules, levels, scores or `D`), O2 (trends), O3 (overview filters; following the overview's period), O4 (AI), O5 (changing the overview's existing sections, including OV-03's overdue figure), O6 (changing the at-risk list, including showing its number of matching orders), O7 (production serving), O8 (links from the level counts or the overdue figure). These must not be designed or built. |

**Decisions this design relies on** (intent §14, all accepted at Gate 1 by Devika, 2026-12-29): overdue as of `D`, OV-03 unchanged (OQ-01); Low included in the total (OQ-02); OV-03's 45-day limit, with "No outcome recorded" shown (OQ-03); §11 wording (OQ-04); risks by count, then rule number (OQ-05); only risks are selectable (OQ-06); no change to the list (OQ-07); the section below the existing ones (OQ-08); no menu item (OQ-09); no production serving work (OQ-10).

**Linked rules:** OV-04 BR21, BR23–BR27, BR30–BR32 (intent v0.6); OV-03 BR15, BR17 (intent v0.5), applied with `D` as the reference day; OV-02 BR8 (intent v0.5) Cancelled. **Linked contracts:** OV-04 spec v0.5 §6.1 (`GET /api/risks/orders`, its `risk` and `level` filters and `matching_orders`), §6.2 (URL state: `/risks/orders?risk=RK2`), §7 (`score_orders`, cached per database file), §8 (`RISK_DATA_UNAVAILABLE`).

## 2. Requirement mapping

| Intent ref (S/BR/AC) | Technical requirement | Design section |
|---|---|---|
| S1 | `AtRiskOrdersCard` on the overview shows `at_risk_orders` from `GET /api/risks/summary` as a link to `/risks`, with the estimate label. | §6.1, §6.2 |
| S2 | `RisksPage` at `/risks` lists the nine `risks` entries with name, severity and count. | §6.1, §6.2 |
| S3 | `RisksPage` shows the total and the three `levels` counts. | §6.1, §6.2 |
| S4 | Each risk with `orders > 0` links to `/risks/orders?risk=<RKn>`. | §6.2 |
| S5 | `overdue_orders` and `no_outcome_orders` in the summary; shown on `RisksPage` apart from the total. | §6.1, §6.2, §7 step 4 |
| S6 | Zero total and unavailable states on the card and the page. | §6.2, §8 |
| BR47 | `at_risk_orders` = the number of at-risk orders from `score_orders(db)`, all levels. | §7 step 2 |
| BR48 | The card shows `estimateLabel(data_date)` ("Estimate · as of 30 June 2018") beside the total. | §6.2 |
| BR49 | The total is an `<a href="/risks">` styled as a button: click and Enter navigate natively, a Space key handler navigates too; hover and `:focus-visible` styles; a normal navigation, so Back returns. | §6.2 |
| BR50 | `risks` always has nine entries, sorted on the server by `orders` descending, then rule number; each carries `name` and `severity` from the OV-04 rule table. | §6.1, §7 step 3 |
| BR51 | A risk's count = at-risk orders with that rule `matched`; the page always shows the counting note. | §7 step 3, §6.2 |
| BR52 | Counts come from one scoring result: every at-risk order has at least one matched rule (OV-04 BR24), and `levels` are counted from the same orders. | §7 steps 2–3 |
| BR53 | Only entries with `orders > 0` are links; their URL is the list's existing `risk` filter. | §6.2 |
| BR54 | One parameterised query counts open orders past their promised date on `D`, split at 45 days. | §7 step 4 |
| BR55 | `at_risk_orders == 0` → "No orders at risk", not a link, on the card and the page. | §6.2 |
| BR56 | Any failure → the card shows "Not available: the order data cannot be read right now."; the page shows "The risk breakdown is not available right now."; the card is its own section with its own request, so other sections are unaffected. | §6.2, §8 |
| BR57 | `App.tsx` renders `RisksPage` for the path `/risks` on any load; the dev server serves the app for every path. | §4, §6.2 |
| BR58 | The summary and the list read the same cached `score_orders(db)` result. | §7 step 1 |
| AC-57 | The card shows the total as a link with the estimate label. | §6.2 |
| AC-58 | The link opens `/risks` by click, Enter and Space; hover and focus styles exist. | §6.2 |
| AC-59 | `/risks` loaded directly renders the same page. | §4, §6.2 |
| AC-60 | The navigation is an ordinary link, so Back returns to the overview. | §6.2 |
| AC-61 | Nine risks, with name, count and severity, in BR50 order. | §6.1, §6.2 |
| AC-62 | An order with two matched risks counts once in the total and once under each; the note is shown. | §7 steps 2–3, §6.2 |
| AC-63 | The set of orders under all risks equals the at-risk orders; level counts sum to the total. | §7 steps 2–3 |
| AC-64 | A risk link opens `/risks/orders?risk=<RKn>`, whose `matching_orders` equals the risk's count; a 0 risk is not a link. | §6.2, §7 step 3 |
| AC-65 | `at_risk_orders == 0` → "No orders at risk" on both, not a link; the page still lists the nine risks and the overdue figures. | §6.2 |
| AC-66 | `overdue_orders` counts 1–45 days past on `D`; more than 45 goes to `no_outcome_orders`; neither is in the total. | §7 step 4, §6.2 |
| AC-67 | 503 or any failure → the card's "Not available" text and no number; the other overview sections still render; the page shows its unavailable message only. | §8, §6.2 |
| AC-68 | Summary counts equal the list's `at_risk_orders` and `matching_orders` for each `level` and `risk` filter. | §7 step 1 |
| AC-69 | Additions only; existing endpoints, pages and their tests are unchanged. | §4, §10 |

---

# Part B — Technical design

## 3. Design overview

The risks area from OV-04 gets one more read-only endpoint, `GET /api/risks/summary`. It takes the same cached scoring the list uses (`score_orders`), counts the at-risk orders, the orders per level and the orders per rule, and adds one parameterised query for the orders already past their promised date on `D`. On the web, the overview gets an "Orders at risk" section, after the existing three, that fetches the summary and shows the total as a link to `/risks`. A new `RisksPage` at `/risks` fetches the same summary and shows the total, the level counts, the nine risks (each with orders linking to the list's existing `risk` filter) and the overdue figures. `App.tsx` picks the page by path, as it does for `/risks/orders`; no routing library is added.

```mermaid
flowchart LR
    O["OverviewPage<br/>+ AtRiskOrdersCard"] --> A["features/risks/api.ts<br/>fetchRiskSummary()"]
    P["RisksPage<br/>/risks"] --> A
    P -->|"link ?risk=RKn"| L["AtRiskOrdersPage<br/>/risks/orders (OV-04)"]
    A -->|"GET /api/risks/summary"| R["risks/router.py"]
    R --> S["risks/service.py<br/>risk_summary()"]
    S --> C["score_orders(D)<br/>(cached, shared with the list)"]
    S -->|"parameterised SELECT<br/>open, past promise on D"| D[("data/olist.db")]
```

## 4. Architecture impact

| Layer/module | Impact | Pattern followed | Doc reference |
|---|---|---|---|
| `apps/api/app/modules/risks/router.py` | modified (addition): `GET /summary` handler; the existing `/orders` handler is unchanged | Thin router, service errors → 503 with `{"detail": {"code", "message"}}` (constitution.md §3.2.3, §3.2.7) | `docs/architecture.md` A3 |
| `apps/api/app/modules/risks/service.py` | modified (addition): `risk_summary()`, `overdue_counts()` and their SQL; nothing existing changes | Rules and SQL in the service; `?` parameters (constitution.md §3.2.4) | `docs/architecture.md` A3 |
| `apps/api/app/modules/risks/schemas.py` | modified (addition): `RiskSummary`, `LevelCount`, `RiskCount` | Pydantic response models | — |
| `apps/api/app/main.py` | none: the risks router is already under `/api` | — | `CLAUDE.md` |
| `apps/web/src/features/risks/api.ts` | modified (addition): `RiskSummary` types, `fetchRiskSummary`, `RiskSummaryError`; existing exports unchanged | One API module per feature, the only `fetch` caller, typed error kinds (constitution.md §3.3) | `docs/architecture.md` A3 |
| `apps/web/src/features/risks/AtRiskOrdersCard.tsx` | new: the overview section | Feature component, own request with abort, as `DeliveryPerformance.tsx` | — |
| `apps/web/src/pages/RisksPage.tsx` | new: the risk breakdown page | Pages in `src/pages`, as `AtRiskOrdersPage.tsx` | `CLAUDE.md` |
| `apps/web/src/pages/OverviewPage.tsx` | modified (addition): renders `<AtRiskOrdersCard />` after `DeliveryPerformance`. From OV-01 (completed); the three existing sections, which stay the only `<section>` elements on the overview (§13 OQ-07), and the period wiring are unchanged. | — | constitution.md §4.8.2 |
| `apps/web/src/App.tsx` | modified (addition): path `/risks` (or `/risks/`) renders `RisksPage` in `AppLayout` with the title "Risk breakdown"; `/risks/orders` and every other path are unchanged | Path check, as OV-04 spec §4 | — |
| `apps/web/src/components/AppLayout.tsx` | none (no menu item, intent OQ-09) | — | — |
| `apps/web/src/styles/app.css` | modified (addition): the link-as-button with hover and focus styles, the breakdown table and the overdue block, using `theme.css` variables | Existing stylesheet | — |
| `apps/web/vite.config.js` | none: the dev server serves `index.html` for `/risks` | — | `docs/architecture.md` A7 |
| Dependencies | none added | constitution.md §3.1.2 | — |

## 5. Data model changes

| Entity | Change | Migration/backfill | Reversible? |
|---|---|---|---|
| None | No stored data changes. The summary is computed from the existing cached scoring and one read-only query. | None | Yes: nothing is stored |

| Aspect | Strategy |
|---|---|
| Seed/fixture data | None in the repository. API tests reuse the temporary-database helpers of `tests/test_risk_orders.py` (orders, items, sellers, customers, products), adding open orders 1, 45 and 46 days past their promise on `D`, and orders matching two risks. Web tests stub `fetch`. |
| Reset | As OV-04: tests point `DATABASE_PATH` at a new temporary file and clear the scoring cache. |

## 6. Interface contracts

### 6.1 API

| Method | Path | Request | Success | Errors |
|---|---|---|---|---|
| GET | `/api/risks/summary` | None (no parameters; `D` is fixed, OV-04 BR21) | 200 `RiskSummary` (below) | 503 `RISK_DATA_UNAVAILABLE` |

`RiskSummary`, with the figures on the clean Olist data:

```json
{
  "data_date": "2018-06-30",
  "at_risk_orders": 672,
  "levels": [
    { "level": "High", "orders": 75 },
    { "level": "Medium", "orders": 543 },
    { "level": "Low", "orders": 54 }
  ],
  "risks": [
    { "rule": "RK7", "name": "Long distance", "severity": "Medium", "orders": 466 },
    { "rule": "RK6", "name": "Seller often ships late", "severity": "Medium", "orders": 132 },
    { "rule": "RK9", "name": "Busy period", "severity": "Low", "orders": 0 }
  ],
  "overdue_orders": 155,
  "no_outcome_orders": 1422
}
```

- `levels` always has three entries, in the order High, Medium, Low, including those with 0.
- `risks` always has nine entries, one per rule, sorted by `orders` descending, then by rule number (intent BR50, OQ-05). `name` and `severity` are the OV-04 rule table's (intent BR25). The example shows three of the nine.
- Only counts and the data date are returned: no order, seller or customer (§9).
- `/api/risks/orders` is unchanged.

### 6.2 UI

| Component | Change | Loading / Empty / Error / Success states | Visibility conditions |
|---|---|---|---|
| `AtRiskOrdersCard` (overview, after "Delivery performance") | new: `<div class="card" role="region" aria-labelledby>` with the heading "Orders at risk": a labelled region, not a `<section>` element, so the overview's three existing `<section>`s stay as they are (§13 OQ-07). Its messages use `role="status"`, never `role="alert"`. | Loading: "Loading orders at risk…" (§13 OQ-03). Empty (`at_risk_orders == 0`): "No orders at risk" as plain text, no link, and the estimate label. Error: only "Not available: the order data cannot be read right now." Success: the total (`formatCount`) as `<a href="/risks" class="button risk-total">`, accessible name "{n} orders at risk: see the risks behind them", with "Estimate · as of 30 June 2018" beside it. The request is made once on mount, aborted on unmount; it does not follow the overview's period. | Always on the overview |
| `RisksPage` (`/risks`, title "Risk breakdown") | new | Loading: "Loading the risk breakdown…" (§13 OQ-03). Error: only "The risk breakdown is not available right now." Empty (`at_risk_orders == 0`): "No orders at risk" in place of the total, then the level counts, the nine risks with 0 and no links, and the overdue figures. Success: "{n} orders at risk" with the estimate label; "High {n} · Medium {n} · Low {n}"; a table (caption "Orders by risk"; columns Risk, Severity, Orders), one row per `risks` entry in the order received, the risk name a link to `/risks/orders?risk=<rule>` when `orders > 0` and plain text otherwise, the count as "{n} orders" / "1 order"; the counting note; then "Overdue as of 30 June 2018: {n}" with its note and "No outcome recorded: {n}" with its note. A late answer after unmount is ignored. | Anyone who can reach the app |
| `App.tsx` | modified (addition) | — | `/risks` or `/risks/` → `RisksPage`; `/risks/orders` → `AtRiskOrdersPage` as today; any other path → overview as today |

- **Link styled as a button (intent BR49).** A real `<a href>` so that click, Enter, middle-click, "open in new tab" and Back behave as a link. A `keydown` handler for the Space key calls `preventDefault()` (no page scroll) and navigates to the same `href` with `window.location.assign`. `:hover` and `:focus-visible` styles use the existing `.button` look plus a visible outline (§10).
- **Dates and numbers** use the risks module's existing `formatLongDate`, `formatCount` and `estimateLabel`.
- **Wording** comes from intent §11 except the loading lines, the table caption and column headers (§13 OQ-03). Rule names and severities come from the response.

### 6.3 Other interfaces

| Type | Name | Change | Contract |
|---|---|---|---|
| Config | `DATABASE_PATH` | unchanged | As today |
| Docs | `CLAUDE.md` working endpoints | modified (addition) | Adds `GET /api/risks/summary` and the page `/risks` to the list |

## 7. Business logic and validation

`risk_summary(db, as_of=DATA_DATE)` in `risks/service.py`:

1. **One scoring (BR58).** `scoring = score_orders(db, as_of)`: the same cached result the list uses (OV-04 spec §7 step 7), so the counts cannot differ from the list's.
2. **Total and levels (BR47, BR52).** `at_risk_orders = len(scoring.at_risk)`. `levels` = for High, Medium, Low in that order, the number of at-risk orders with that level.
3. **Risks (BR50, BR51, BR52, BR53).** For each rule RK1–RK9, the number of at-risk orders whose matched set contains it (the same set the list's `risk` filter tests, OV-04 spec §7 step 8). Sort by count descending, then rule number. A rule that reads "Not available" for an order does not count it (OV-04 BR30).
4. **Overdue (BR54).** One parameterised query over `olist_orders`, with every value bound by `?`:
   - placed on or before `D`: `order_purchase_timestamp < <day after D>`;
   - not Cancelled: `order_status NOT IN ('canceled', 'unavailable')` (OV-02 BR8);
   - not delivered by `D`: `order_delivered_customer_date IS NULL OR substr(…, 1, 10) > D`;
   - past its promised date on `D`: `substr(order_estimated_delivery_date, 1, 10) < D` (OV-03 BR15 with `D` as the reference day);
   - days past = `julianday(D) − julianday(promised day)`; 1 to 45 → `overdue_orders`, 46 or more → `no_outcome_orders` (OV-03 BR17).

   These orders are never eligible (OV-04 BR22–BR23), so they are never in the total. The query is not cached; it reads one table.
5. **Failure.** A missing table, an empty `olist_orders` or an `sqlite3.Error` raises `RiskDataUnavailable`, as the list does (OV-04 spec §8).

| Intent rule | Enforced in | Order of checks | Failure → error code |
|---|---|---|---|
| BR58 | `risks/service.py` (`score_orders`) | 1 | `RISK_DATA_UNAVAILABLE` |
| BR47, BR52 | `risks/service.py` | 2 | — |
| BR50, BR51, BR53 (counts) | `risks/service.py` | 3 | — |
| BR54 | `risks/service.py` (`overdue_counts`) | 4 | `RISK_DATA_UNAVAILABLE` |
| BR48, BR49, BR53 (links), BR55, BR56 (display), BR57 | `AtRiskOrdersCard.tsx`, `RisksPage.tsx`, `App.tsx` | display | — |

## 8. Error handling

| Code | HTTP/type | Message (from intent §11) | Raised where | Side effects on failure |
|---|---|---|---|---|
| `RISK_DATA_UNAVAILABLE` | 503 `{"detail": {"code", "message"}}` | Server message unchanged from OV-04: "At-risk orders are not available right now." The overview shows "Not available: the order data cannot be read right now."; `/risks` shows "The risk breakdown is not available right now." | `risks/service.py`; `get_db` answers 503 when the file is missing | None (read-only; nothing is cached on failure) |

`fetchRiskSummary` maps every non-2xx response, a network failure and a body of the wrong shape to the error kind `unavailable`, as the other API functions do; an abort is rethrown unchanged. Components act on the kind only (constitution.md §3.3).

## 9. Security, privacy and permissions

| Concern | Design |
|---|---|
| Authorization | None, by decision: there is no sign-in, and the page shows counts only, to anyone who can reach the app (constitution.md §3.5.2). |
| Input sanitisation | The endpoint takes no input. The overdue query binds `D` and the statuses with `?`; table and column names are fixed in the code (constitution.md §3.2.4). |
| Data exposure | Aggregates only: the data date and counts (constitution.md §2.4). No order, seller or customer ID. Nothing is logged. |
| Secrets | None. No OpenAI call. |
| Server-side enforcement vs UI hints | Counting, sorting and the 45-day split run on the server. The UI only displays them and builds links from the rule codes it receives. |

## 10. Non-functional considerations

| Area | Requirement or approach |
|---|---|
| Performance | The summary reuses the cached scoring: after the first scoring, a request runs only the overdue query, target under 200 ms. The first request after start-up or re-import pays the scoring once (OV-04 target: within 15 s), shared with the list. The overview's other sections do not wait for it. |
| Accessibility | The overview card is a labelled region (`role="region"` with `aria-labelledby` on its heading), which assistive technology announces like a labelled `<section>` (§13 OQ-07). The total link has an accessible name that contains its visible number (WCAG 2.5.3); it works with Enter and Space; visible `:focus-visible` outline; hover style. Severity is a word, not a colour. The breakdown is a table with a caption and headers. Loading and messages use `role="status"`. |
| Compatibility / backward compatibility | Additions only. `/api/risks/orders`, `/api/orders/*` and `/api/dataset` are unchanged. The overview's three sections and the at-risk list, with DR-04's reasons, behave as before; their tests must pass unchanged (AC-69; constitution.md §4.8.2). |
| Observability | N/A: the project has no logging or metrics. |

## 11. Alternatives considered

| Option | Pros | Cons | Decision |
|---|---|---|---|
| New `GET /api/risks/summary` on the shared cached scoring | Small aggregate response; the issue asks for it; cannot disagree with the list | One more endpoint | Chosen (§13 OQ-01) |
| Reuse `GET /api/risks/orders` (its `filters.levels` and `filters.risks` already carry counts) | No new endpoint | Sends 50 orders with seller IDs to the overview for three numbers (constitution.md §2.4); no overdue figure; levels sorted by count | Rejected |
| A `<button>` that navigates | Space and Enter built in | Not a link: no "open in new tab", and the issue asks for a link styled as a button | Rejected |
| Cache the overdue counts with the scoring | Saves one query | Changes OV-04's cached structure (a completed story); the query is cheap | Rejected |
| A routing library | Client-side navigation | New dependency needing approval (constitution.md §3.1.2) | Rejected, as in OV-04 |

## 12. Design risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| OV-04 and DR-04 are not merged into `develop`, and this story changes the same files (`risks/service.py`, `schemas.py`, `router.py`, `api.ts`) | High | Medium | The plan chooses the base branch and keeps every change an addition; OV-04's and DR-04's tests run as regression |
| The first overview load waits for the scoring (several seconds) | Medium | Low | The card has its own loading state; the other sections load independently |
| OV-03's test `BR11 overview` (`apps/web/tests/delivery-performance.test.tsx:470`) expects exactly three `<section>` elements on the overview, and `AC-30 overview` (`:507`) exactly one `role="alert"`; OV-03 is merged into `develop`, so neither test may change | Certain | Medium | The card is a labelled `role="region"` `<div>` and its messages use `role="status"` (§13 OQ-07); both tests run unchanged as regression |
| `/risks` fails to open directly in production (no production serving, `docs/architecture.md` A7) | High once deployed | Medium | Out of scope (intent O7, OQ-10); works wherever `/risks/orders` works |
| The overview shows OV-03's overdue figure (17 Oct 2018) and `/risks` another (30 June 2018) | Certain | Low | Each names its date (intent OQ-01) |
| A risk's count and the list's filtered count drift apart in future changes | Low | Medium | Both come from one function; an API test compares them for every level and risk (AC-68) |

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
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-29 | v0.1 |
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-29 | v0.3 |

On approval the human sets status: `spec-approved`.

---

# Part C — Tracking

## 13. Open questions and decisions

Columns follow constitution.md §5. The owner is the technical lead unless stated.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | A new `GET /api/risks/summary`, as the issue's technical notes say, rather than reading the counts from `GET /api/risks/orders`? | The API contract (§6.1). | non-blocking: both give the same counts; the choice is reversible | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: the new endpoint, on the shared cached scoring (§11), so the overview receives counts only (2026-12-29). Relied on by: §3, §6.1, §7. |
| OQ-02 | Space on the total link: navigate with a `keydown` handler (and stop the page from scrolling), keeping a real link for click, Enter and Back? | AC-58 and AC-60. | non-blocking: an interaction detail | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: yes, as the issue's technical notes ask (§6.2) (2026-12-29). Relied on by: §6.2, AC-58. |
| OQ-03 | Some screen text is not in intent §11: the loading lines "Loading orders at risk…" and "Loading the risk breakdown…", the table caption "Orders by risk", and the column headers Risk, Severity and Orders. Is this wording approved? | User-facing text (constitution.md §3.3.4 needs a loading state). | non-blocking: the proposed wording applies until changed; must be settled before Gate 4 | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: the wording above, in the style of OV-04's "Loading at-risk orders…" (2026-12-29). Relied on by: §6.2. |
| OQ-04 | Which paths open the page: `/risks` and `/risks/`? Other paths keep opening the overview, and no menu item is marked as current on `/risks`. | AC-59; the menu. | non-blocking: a routing detail | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: `/risks` and `/risks/`; every other path behaves as today; the menu is unchanged (intent OQ-09) (2026-12-29). Relied on by: §4, §6.2. |
| OQ-05 | The overdue query is run on each summary request instead of being cached with the scoring. Acceptable? | Performance (§10). | non-blocking: it reads one table; caching can be added without changing the contract | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: yes; caching it would change OV-04's cached structure (§11) (2026-12-29). Relied on by: §7 step 4, §10. |
| OQ-06 | Who approves this spec at Gate 2? `spec_approver` is blank because no one was named in this run (OV-04 and DR-04: Devika). | Gate 2 needs an approver. | non-blocking: the approver is recorded at Gate 2, by the approver or the skill's gate command | Agent / 2026-12-29 | Technical lead | answered | Devika, recorded at Gate 2 (2026-12-29): spec_approver Devika. |
| OQ-07 | Found while planning (2026-12-29): OV-03's web test `BR11 overview` (`apps/web/tests/delivery-performance.test.tsx:470`) asserts that the overview has exactly three `<section>` elements. OV-03 is merged into `develop` (completed), so its test may not change (constitution.md §4.8.1). The approved §6.2 made the new card a `<section>`, which would fail it. Options: (a) make the card a `<div role="region" aria-labelledby>`, the same meaning to assistive technology; (b) render the card from `App.tsx` below `OverviewPage`; (c) change OV-03's test, which needs OV-03 reopened by a person (constitution.md §4.8.3). | The overview card's markup (§4, §6.2, §10); whether a completed story must change. | non-blocking: option (a) changes no completed story; the contract change sends this spec back to Gate 2 (agent rule 4) | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: (a), a labelled region `<div>` whose messages use `role="status"` (OV-03's `AC-30 overview` test also expects exactly one `role="alert"` on the overview); the overview keeps exactly three `<section>` elements (2026-12-29). Relied on by: §4 (`OverviewPage.tsx`), §6.2 (`AtRiskOrdersCard`), §10 (Accessibility), §12. |

## 14. References

| Reference | Used for |
|---|---|
| constitution.md (v0.5) | Stack, slices, SQL, error shape, aggregates (§2.4), identity (§3.5), completed stories (§4.8), open questions (§5) |
| CLAUDE.md | The `/api` router; working endpoints; commands |
| docs/architecture.md | A3 slices and boundaries, A7 serving |
| docs/domain.md | Entities and statuses |
| tasks/work/OV-04/OV-13/intent.md v0.2 | Source of every requirement |
| tasks/work/OV-04/OV-04/intent.md v0.6, spec.md v0.5 | Linked rules (BR21–BR32) and contracts (§6.1, §6.2, §7, §8) |
| tasks/work/OV-03/intent.md v0.5 BR15, BR17; tasks/work/OV-02/intent.md v0.5 BR8 | Linked rules for overdue and Cancelled |
| tasks/work/OV-04/DR-04/spec.md v0.6 | Its additions to the same files (reasons), kept unchanged |
| `apps/api/app/modules/risks/{router,service,schemas}.py` | `score_orders`, `filter_options`, `RiskDataUnavailable`, router pattern |
| `apps/web/src/features/risks/api.ts`, `apps/web/src/pages/AtRiskOrdersPage.tsx`, `apps/web/src/App.tsx`, `apps/web/src/features/orders/DeliveryPerformance.tsx` | API module, formatters, page shell, path check, section pattern |

## 15. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-29 | 0.1 | → draft | Agent | Created from intent OV-13 (#57) v0.2, approved at Gate 1 by Devika (2026-12-29). Example figures from a clean copy of the Olist data. |
| 2026-12-29 | 0.1 | draft → spec-review | Agent | Parts A–B filled in; every S, BR and AC of the intent mapped in §2. 6 open questions: 5 `assumed` (OQ-01 to OQ-05), 1 `open` under constitution.md §5.3 (OQ-06, the approver), none blocking Gate 2. Ready for Gate 2 review. |
| 2026-12-29 | 0.2 | spec-review → spec-approved | Agent | Approval recorded from the user's instruction (`/supply-chain 57 approve spec`, confirmed "yes"; skill §2.1): Gate 2 "Approved", Devika, 2026-12-29, v0.1; checklist ticked; spec_approver Devika. Assumptions OQ-01 to OQ-05 accepted at Gate 2; OQ-06 answered. |
| 2026-12-29 | 0.3 | spec-approved → spec-review | Agent | Escalated while writing the plan (agent rule 4; skill §3.3): the approved §6.2 made the overview card a `<section>`, but OV-03's merged test `BR11 overview` expects exactly three `<section>` elements on the overview. Added OQ-07 (`assumed`: a labelled `role="region"` `<div>`, messages with `role="status"`) and revised §4 (`OverviewPage.tsx` row), §6.2 (`AtRiskOrdersCard` row), §10 (Accessibility) and §12 to match. No other contract changes; no endpoint or behaviour changes. The v0.1 Gate 2 approval stays as history; v0.3 needs its own Gate 2 decision. `plan.md` is not created until then. |
| 2026-12-29 | 0.4 | spec-review → spec-approved | Agent | Approval recorded from the user's instruction (`/supply-chain 57 approve spec`, confirmed "yes"; skill §2.1): Gate 2 "Approved", Devika, 2026-12-29, v0.3. OQ-07 accepted at Gate 2. |
| 2026-12-29 | 0.5 | spec-approved → in-delivery | Agent | Created and linked `tasks/work/OV-04/OV-13/plan.md` v0.1 (`plan-review`). Parts A–B unchanged. |
| 2026-12-29 | 0.6 | in-delivery (no change) | Agent | Delivery status: §6.1 endpoint, §6.2 card and page, §7 logic built as written (plan T2–T7). The overdue query skips the purchase-time index for speed (plan §18 #2): same query, parameters and result. Parts A–B unchanged. |
