---
spec_id: OV-01
title: View order volumes
intent: tasks/work/OV-01/intent.md
plan: tasks/work/OV-01/plan.md
status: in-delivery
version: 0.1
author: Agent
spec_approver: Devika
created: 2026-12-28
last_updated: 2026-12-28
---

# View order volumes — Technical Specification

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. -->

Before acting, check the intent's status; if it isn't `intent-approved` or `in-delivery`, stop and report.

| Spec status | What the agent may do |
|---|---|
| `draft` | Read the intent, the project docs and the code. Fill in Parts A–B. Do not write code. |
| `spec-review` | Wait. Revise only when a reviewer asks. |
| `spec-approved` | Create `docs/plans/<id>_plan.md`, link it in `plan:`, set status `in-delivery`. Do not edit Parts A–B. |
| `in-delivery` | Read-only, except §13 (Open questions and decisions) and §15 (Change log). |
| `done` / `rejected` / `on-hold` | No changes. |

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
| Intent | [OV-01](intent.md) v0.2 |
| Approved on | 2026-12-28 (status set to `intent-approved` by the owner; the date is not written in the Gate 1 table, §13 row 1) |
| Approved by | Not written in the intent's Gate 1 table; the owner is Devika (§13 row 1). |
| Objective | Operations users can read order volume for a period, and its direction compared with the previous period, directly on the overview, without exporting or adding up raw records. Baseline: not possible in the application today (verified absent, §4). Target: available on the overview for the default period and for any period the user selects. The issue gives no numeric success measure (§14 Q16). |
| Out of scope | O1, O2, O3, O4, O5, O6. These must not be designed or built. |

The design rests on the owner's decisions in intent §14 (2026-12-28). The ones it relies on most: Q1 and Q5 (a 28-day default period including its end day, compared with the 28 days immediately before), Q2 and Q3 (an order counts once on its purchase date, whatever its status or number of items), Q4 (the default period ends on the latest order date in the data), Q6 (OV-01 provides the date range only; the other filters come with OV-10), Q10 (whole-number percentage with a sign), Q12 (any range of at least one day, start on or before end), Q13 (the unavailable-data message), Q17 (the date as recorded) and Q19 (Olist orders only).

## 2. Requirement mapping

| Intent ref (S/BR/AC) | Technical requirement | Design section |
|---|---|---|
| S1 | The API returns the number of orders placed in the period, counted from the orders table by purchase date, once per order, whatever its status or number of items (intent Q2, Q3, Q17). With no period given, it uses the default period ending on the latest order date (Q1, Q4, Q5). | §6.1, §7 |
| S2 | The API returns the previous period of equal length, its total, and the percentage change, or no percentage when the previous total is 0. The UI shows the change as a signed whole number, or the message for no earlier orders (Q10). | §6.1, §6.2, §7, §8 |
| S3 | The API returns one daily value for every day in the period, 0 where there are none. The UI draws one bar per day; selecting a bar shows its date and exact count. | §6.1, §6.2 |
| S4 | The figures follow the selected date range. The category, seller, location and status selections are not provided in OV-01 (Q6); OV-10 adds them to the same endpoint without changing its current contract. | §6.1, §6.2, §10 |
| BR1 | The overview page shows the order-volume section. | §6.2 |
| BR2 | Every figure is computed for the requested period and its previous period only; the API rejects a period whose start is after its end. | §6.1, §7, §8 |
| AC-1 | The `total` in the response equals the number of orders whose purchase date falls in the period, and the UI shows it. | §6.1, §6.2, §7 |
| AC-2 | With `previous_total` > 0, `change_percent` = (`total` − `previous_total`) ÷ `previous_total` × 100, and the UI shows it rounded to a whole number with its sign. | §6.1, §6.2, §7 |
| AC-3 | `daily` has exactly one entry per day from `start` to `end` inclusive, in date order, with `orders` = 0 on days without orders; the UI draws every entry. | §6.1, §6.2, §7 |
| AC-4 | `total` is the sum of the `daily` values (§7 step 4). | §7 |
| AC-5 | Orders are counted from the orders table, which holds one row per order, never from order items. | §7 |
| AC-6 | With `previous_total` = 0, `change_percent` is `null`, and the UI shows "No earlier orders to compare" with no percentage. | §6.1, §6.2, §8 |
| AC-7 | Selecting a bar (by pointer or keyboard) shows that day's date and exact order count. | §6.2 |
| AC-8 | `GET /api/health`, `GET /api/dataset` and the "Supply Chain" heading are unchanged; the existing AC-8 tests keep passing. | §4, §10 |

---

# Part B — Technical design

## 3. Design overview

A new read-only endpoint in the backend orders module, `GET /api/orders/volume`, counts orders per purchase date for the requested period and for the period of equal length before it. It uses the existing read-only database connection, and returns the total, the previous total, the percentage change and a complete daily series. With no period given, it works out the default period from the latest order date in the data. A new order-volume section on the frontend overview calls the endpoint through the existing `/api` proxy. It shows the total, the change and a bar chart with one bar per day, plus two date fields for choosing another period. All counting happens in one place on the server, so the total, the chart and later OV-02 counts agree.

```mermaid
flowchart LR
    U["Operations user"] --> P["Overview page<br/>order-volume section<br/>apps/web/src/features/orders/"]
    P -->|"GET /api/orders/volume?start&end"| V["Vite proxy /api<br/>apps/web/vite.config.js"]
    V --> R["orders router<br/>apps/api/app/modules/orders/router.py"]
    R --> S["orders service<br/>count per purchase date"]
    S -->|"read-only, get_db"| D[("data/olist.db<br/>olist_orders")]
```

## 4. Architecture impact

`docs/architecture.md` still describes an empty scaffold with no database (§13 row 4), so patterns are cited from the code and CLAUDE.md.

| Layer/module | Impact | Pattern followed | Doc reference |
|---|---|---|---|
| `apps/api/app/main.py` | modified: include the orders router in the existing `api` router | Every route under the `/api` `APIRouter`; `dataset_router` is included the same way | CLAUDE.md "How the two connect"; `apps/api/app/main.py` |
| `apps/api/app/modules/orders/router.py` | new content (file exists, empty): `APIRouter(prefix="/orders", tags=["orders"])` with `GET /volume` | Router with a prefix, Pydantic `response_model`, and the database passed in as `Annotated[sqlite3.Connection, Depends(get_db)]` | `apps/api/app/db/router.py` (`dataset_status`); CLAUDE.md "Feature-sliced by business area" |
| `apps/api/app/modules/orders/schemas.py` | new content: response models for §6.1 | Pydantic `BaseModel` response models | `apps/api/app/db/router.py` (`TableStatus`, `DatasetStatus`) |
| `apps/api/app/modules/orders/service.py` | new content: default period, period validation, counting | Plain functions over a `sqlite3.Connection`, parameterised SQL with stdlib `sqlite3`, no ORM | CLAUDE.md "Data"; `apps/api/app/db/router.py` |
| `apps/api/app/modules/orders/models.py` | none: stays empty, because no tables are added and the project has no ORM | — | CLAUDE.md "Data" (no ORM) |
| `apps/api/app/db/session.py` (`get_db`) | none: reused as is, including its 503 when the database file is missing | Shared read-only connection dependency | `apps/api/app/db/session.py` |
| `apps/web/src/features/orders/` | new: `api.ts` (request function and response types), `OrderVolume.tsx` (section), `DailyOrdersChart.tsx` (bars and selected day), `PeriodFields.tsx` (start and end dates) | Feature folder per business area; relative `/api/...` URLs only | CLAUDE.md "Feature-sliced by business area", "How the two connect"; `apps/web/vite.config.js` |
| `apps/web/src/pages/OverviewPage.tsx` | new: the overview page, holding the order-volume section | Pages in `src/pages` (placeholder folder) | CLAUDE.md "Data" (frontend shared folders) |
| `apps/web/src/App.tsx` | modified: keeps the "Supply Chain" heading and renders the overview page below it | Single-page app root | `apps/web/src/App.tsx` |
| Tests | new: `apps/api/tests/test_order_volume.py`, `apps/web/tests/order-volume.test.tsx`; existing tests unchanged | pytest with the `client` fixture and a temporary SQLite file through `DATABASE_PATH`; Vitest with Testing Library and a stubbed `fetch` | `apps/api/tests/conftest.py`; `apps/api/tests/test_olist_import.py`; `apps/web/tests/smoke.test.tsx` |

## 5. Data model changes

None. OV-01 only reads `olist_orders` (`apps/api/app/db/olist.py`). The index it needs, on `order_purchase_timestamp`, already exists and serves the period query by itself.

| Entity | Change | Migration/backfill | Reversible? |
|---|---|---|---|
| None | None | None | N/A — nothing changes |

| Aspect | Strategy |
|---|---|
| Seed/fixture data | None in the repository. Backend tests build a small temporary SQLite file holding only `olist_orders` rows (including an order with several items, cancelled and unavailable orders, and days with no orders) and point `DATABASE_PATH` at it, as `apps/api/tests/test_olist_import.py` does. Frontend tests stub `fetch` with fixed responses. |
| Reset | `npm run data:import` rebuilds `data/olist.db` from `data/raw/` (`apps/api/app/db/importer.py`). Test databases are temporary per test. |

## 6. Interface contracts

### 6.1 API

| Method | Path | Request | Success | Errors |
|---|---|---|---|---|
| `GET` | `/api/orders/volume` | Query, both optional but only together: `start` and `end`, ISO dates (`YYYY-MM-DD`), inclusive. Both omitted: the default period (§7 step 2). | `200`, JSON below | `INVALID_DATE`, `PERIOD_INCOMPLETE`, `PERIOD_START_AFTER_END`, `ORDER_DATA_UNAVAILABLE` (§8) |

Success body (example: the default period on today's data):

```json
{
  "period": { "start": "2018-09-20", "end": "2018-10-17", "days": 28 },
  "previous_period": { "start": "2018-08-23", "end": "2018-09-19" },
  "is_default_period": true,
  "latest_order_date": "2018-10-17",
  "total": 8,
  "previous_total": 527,
  "change_percent": -98.48,
  "daily": [
    { "date": "2018-09-20", "orders": 1 },
    { "date": "2018-09-21", "orders": 0 }
  ]
}
```

| Field | Type | Meaning |
|---|---|---|
| `period.start`, `period.end` | ISO date | The period the figures cover, inclusive. |
| `period.days` | integer ≥ 1 | Number of days in the period; equals the length of `daily`. |
| `previous_period.start`, `previous_period.end` | ISO date | The same number of days, ending the day before `period.start`. |
| `is_default_period` | boolean | `true` when no period was requested. |
| `latest_order_date` | ISO date | The purchase date of the latest order in the data; the end of the default period (intent Q4). |
| `total` | integer ≥ 0 | Orders placed in the period; always the sum of `daily[].orders`. |
| `previous_total` | integer ≥ 0 | Orders placed in the previous period. |
| `change_percent` | number or `null` | (`total` − `previous_total`) ÷ `previous_total` × 100, rounded to 2 decimals; `null` when `previous_total` is 0. |
| `daily` | array | One entry per day from `period.start` to `period.end`, in date order: `date` (ISO date) and `orders` (integer ≥ 0). |

Error body, for the codes this endpoint raises itself: `{"detail": {"code": "<CODE>", "message": "<text>"}}`. `INVALID_DATE` uses FastAPI's standard validation body, and `ORDER_DATA_UNAVAILABLE` raised by `get_db` uses its existing string `detail` (§8). The UI decides what to show from the HTTP status and `code`, never from `message`.

### 6.2 UI

| Component | Change | Loading / Empty / Error / Success states | Visibility conditions |
|---|---|---|---|
| Overview page (`OverviewPage`) | new | Holds the sections; no states of its own. | Always shown below the "Supply Chain" heading. |
| Order-volume section (`OrderVolume`) | new | **Loading:** on first load, the figures are empty placeholders and the section is marked `aria-busy`; when the period changes, the last figures stay visible, dimmed and `aria-busy`, until the new ones arrive. No loading text (none in intent §11; §13 row 2). **Empty:** a period with no orders is a success: the total reads 0 and every bar is 0 (intent §9). **Error:** for `ORDER_DATA_UNAVAILABLE`, any other 5xx or a network failure, no figures are shown, only "Order volumes are not available right now." **Success:** the total (with thousands separators), the change, and the chart. | Always shown on the overview. |
| Change figure (inside `OrderVolume`) | new | **Success**, `change_percent` not null: a whole number with its sign, rounded half away from zero, e.g. "+14%", "0%", "−98%" (intent Q10; the minus is U+2212). **Success**, `change_percent` null: "No earlier orders to compare", with no percentage. Direction is in the sign, never in colour alone. Other states follow the section. | With the section. |
| Period fields (`PeriodFields`) | new | Two date fields, start and end, filled from the response's `period`. **Error:** if the start is after the end, the request is not sent; the fields show "The start date must be on or before the end date." and the figures keep showing the last valid period (intent §9). The same message is shown if the API returns `PERIOD_START_AFTER_END`. **Success:** a valid change sends a new request with `start` and `end`; a request still in progress is cancelled, so an older answer never replaces a newer one. | With the section; hidden in the Error state of the section. |
| Daily chart (`DailyOrdersChart`) | new | **Success:** one bar per entry in `daily`, including zero days, in date order, scaled to the largest value. Each bar can be selected by pointer or by keyboard (Tab to the chart, arrow keys between days, Enter or Space to select). The selected day shows its date in long form and its exact count, e.g. "24 November 2017" and "1,176". **Empty:** all bars at 0, still one per day. Loading and Error follow the section. | With the section. |

The visible labels ("Orders placed", the date field labels, the selected-day wording) are not in intent §11; they are §13 row 2.

### 6.3 Other interfaces

None. No configuration, environment variable, event or file is added or changed. The existing `DATABASE_PATH` (`apps/api/app/core/config.py`) keeps its meaning.

## 7. Business logic and validation

The service runs these steps in order for each request:

1. Read `start` and `end`. If exactly one is given → `PERIOD_INCOMPLETE`. If both are given and `start` is after `end` → `PERIOD_START_AFTER_END`. (Badly formed dates are rejected before this step → `INVALID_DATE`.)
2. If neither is given, take the default period: `end` = the date part of the latest `order_purchase_timestamp` in `olist_orders`, `start` = `end` − 27 days (intent Q1, Q4, Q5). If the table is missing or holds no orders → `ORDER_DATA_UNAVAILABLE`.
3. The previous period is the same number of days, ending the day before `start` (intent Q5; AC-2).
4. For each of the two periods, count rows of `olist_orders` (one row per order, AC-5) whose `order_purchase_timestamp` is on or after `start` at 00:00:00 and before the day after `end`, grouped by its date part (the date as recorded, intent Q17), with no filter on status (intent Q3). Build the daily series by walking every date of the period and taking 0 where no count exists (AC-3). `total` is the sum of the series (AC-4); `previous_total` is the sum for the previous period.
5. `change_percent` = (`total` − `previous_total`) ÷ `previous_total` × 100, rounded to 2 decimals, or `null` when `previous_total` is 0 (AC-2, AC-6).

Every value goes into the query as a parameter; nothing is built into the SQL text. Dates before or after the data are valid and give zeros (intent Q12).

| Intent rule | Enforced in | Order of checks | Failure → error code |
|---|---|---|---|
| BR1 | Frontend overview page (`apps/web/src/pages/OverviewPage.tsx`) always renders the order-volume section; backend endpoint `apps/api/app/modules/orders/router.py` | 1. The database is available (`get_db`, before any step above) | `ORDER_DATA_UNAVAILABLE` |
| BR2 | Backend `apps/api/app/modules/orders/service.py` (the frontend repeats the start/end check only to avoid a useless request) | 2. Dates are well formed; 3. both or neither given; 4. start on or before end; 5. orders exist for the default period | `INVALID_DATE`; `PERIOD_INCOMPLETE`; `PERIOD_START_AFTER_END`; `ORDER_DATA_UNAVAILABLE` |

`get_db` is a FastAPI dependency, so a missing database file is reported before the dates are checked.

## 8. Error handling

| Code | HTTP/type | Message (from intent §11) | Raised where | Side effects on failure |
|---|---|---|---|---|
| `INVALID_DATE` | 422, FastAPI's standard validation body | None shown: the UI's date fields only produce valid dates; if it occurs, the UI shows the `ORDER_DATA_UNAVAILABLE` message. | FastAPI query parameter validation (`date` type) in `apps/api/app/modules/orders/router.py` | None (read-only) |
| `PERIOD_INCOMPLETE` | 422, `{"detail": {"code", "message"}}` | None shown: the UI always sends both dates or neither; if it occurs, the UI shows the `ORDER_DATA_UNAVAILABLE` message. | `apps/api/app/modules/orders/service.py`, step 1 | None (read-only) |
| `PERIOD_START_AFTER_END` | 422, `{"detail": {"code", "message"}}` | "The start date must be on or before the end date." | `apps/api/app/modules/orders/service.py`, step 1; also checked in `PeriodFields` before sending | None (read-only); the UI keeps the last valid figures |
| `ORDER_DATA_UNAVAILABLE` | 503: `{"detail": {"code", "message"}}` from the service; the existing string `detail` from `get_db` when the file is missing | "Order volumes are not available right now." | `apps/api/app/db/session.py` (`get_db`, file missing); `apps/api/app/modules/orders/service.py`, step 2 (table missing or empty). The UI also maps any other 5xx and network failures to it. | None (read-only); the section shows no figures |

## 9. Security, privacy and permissions

| Concern | Design |
|---|---|
| Authorization | N/A — there is no sign-in today (`docs/architecture.md` §A5), and the owner decided the overview is open to anyone who can reach the application until sign-in exists (intent Q14, D10). |
| Input sanitisation | `start` and `end` are parsed as dates by FastAPI; anything else is rejected (`INVALID_DATE`). They reach SQL only as bound parameters. |
| Data exposure | Only daily counts and totals are returned: no order IDs, customers, sellers or prices. Nothing is logged beyond Uvicorn's standard access log. |
| Secrets | None. The OpenAI connection (`apps/api/app/core/llm.py`) is not used. |
| Server-side enforcement vs UI hints | Period validation and all counting are enforced on the server. The UI's start/end check only avoids a request it knows will fail. The database is opened read-only (`apps/api/app/db/session.py`, `mode=ro`), so nothing here can change data (intent §10). |

## 10. Non-functional considerations

| Area | Requirement or approach |
|---|---|
| Performance | The default request answers in under 500 ms on the full dataset on a developer machine. Both period queries are range scans on the existing `ix_olist_orders_order_purchase_timestamp` index, which covers them (checked with `EXPLAIN QUERY PLAN`). Response size grows with the period: about 30 bytes per day. |
| Accessibility | WCAG 2.1 AA. The chart is keyboard-operable (§6.2); each bar has an accessible name with its date and count; the selected day is announced through a polite live region; the change is conveyed by its sign and text, not colour alone; date fields have visible labels. |
| Compatibility / backward compatibility | `GET /api/health`, `GET /api/dataset` and the "Supply Chain" heading are unchanged, and their AC-8 tests (`apps/api/tests/test_smoke.py`, `apps/web/tests/smoke.test.tsx`) must keep passing. The new endpoint is additive. OV-10 can add optional filter parameters to it without changing existing fields. |
| Observability | N/A — no logs, metrics or traces are added; Uvicorn's access log records each request. |

## 11. Alternatives considered

| Option | Pros | Cons | Decision |
|---|---|---|---|
| Count on the server and return a complete daily series | One place defines what counts as an order, so the total, the chart and OV-02 agree; the zero-filled series makes AC-3 and AC-4 checkable from the response alone | The response grows with the period length | Chosen |
| Return only days that have orders, and fill the gaps in the browser | Smaller responses | AC-3 and AC-4 then depend on browser code, and every client must fill the gaps the same way | Rejected |
| Draw the chart with plain SVG in the component | No new dependency (CLAUDE.md: don't assume a library); full control over keyboard access and labels | More code to write than with a chart library | Chosen |
| Use a chart library (for example Recharts) | Less drawing code | New dependency; its keyboard support and labelling would still need checking against §10 | Rejected |
| Work out the default period on the server | Only the server knows the latest order date (intent Q4); one round trip | — | Chosen |
| A separate endpoint for the latest order date, with the period worked out in the browser | Reusable by other sections | Two requests before the first figure appears | Rejected |

## 12. Design risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The default period (the owner's decision on Q4) opens on 8 orders against 527, shown as −98%: a fall caused by the data ending, which users may read as a real collapse. | High | Medium | Accepted by the owner; the period dates are always shown next to the figures. Showing how current the data is belongs to OV-11 (O5). |
| No maximum period length (intent Q12): a period of decades returns tens of thousands of daily entries and a chart too dense to read. | Low | Medium | The date fields offer realistic ranges; §13 row 3 asks whether a maximum is wanted. |
| OV-02's stage counts must add up to this total (intent §10); a different counting rule there would break that. | Medium | Medium | The counting rule lives in one service function in the orders module, for OV-02 to reuse. |
| Purchase times are stored as text; the period query relies on their fixed `YYYY-MM-DD HH:MM:SS` form. | Low | High | Checked: all 99,441 rows have that form. A backend test fixes the format the counting depends on. |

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
| ☑ Approved ☐ Changes requested ☐ Rejected | | | |

On approval the human sets status: `spec-approved`.

---

# Part C — Tracking

## 13. Open questions and decisions

| # | Question | Raised by | Decision/default | Status | Blocks |
|---|---|---|---|---|---|
| 1 | The intent's Gate 1 table has "Approved" ticked but no approver or date, and its version is still 0.2 (approval bumps it to 1.0). Should the approver fill them in? | Agent | Taken as approved by the owner, Devika, on 2026-12-28, the day the status was set. | open | none |
| 2 | Intent §11 gives the three messages, but not the visible labels this design needs: the total ("Orders placed"), the change ("Change from previous period"), the date fields ("Start date", "End date") and the selected-day line (e.g. "24 November 2017: 1,176 orders"). Are these wordings right, and is a loading text wanted? | Agent | The wordings above; no loading text. | open | Gate 2 |
| 3 | Intent Q12 allows any period length. Should a maximum be set (for example 366 days), to keep the chart readable? It would need a new message in intent §11. | Agent | No maximum, as decided in intent Q12. | open | none |
| 4 | `docs/architecture.md` (§A1, §A6) and `docs/domain.md` (§4) still say there is no database, and CLAUDE.md says the frontend is plain JSX. §4 cites the code instead. The request named `docs/ARCHITECTURE.md` and `docs/DOMAIN.md`; only the lowercase files exist. | Agent | Cite the code; update the docs separately. | open | none |
| 5 | Where should this spec live? The template says `docs/specs/<id>_spec.md`; it is at `tasks/work/OV-01/spec.md` as requested. | Agent | Keep this location. | open | none |

## 14. References

| Reference | Used for |
|---|---|
| [tasks/work/OV-01/intent.md](intent.md) | Every requirement and decision (§§5, 8, 9, 11, 12, 14). |
| CLAUDE.md | The `/api` router, feature slices, read-only database access, no ORM. |
| docs/architecture.md | Identity (§A5: none) and the dev proxy (§A3); otherwise out of date (§13 row 4). |
| docs/domain.md | Roles and identity (§3: none); otherwise out of date (§13 row 4). |
| `apps/api/app/main.py` | Where the orders router is included. |
| `apps/api/app/db/router.py` | Router, response model and `get_db` pattern to follow. |
| `apps/api/app/db/session.py` | `get_db`: read-only connection and its 503. |
| `apps/api/app/db/olist.py` | `olist_orders` columns and the purchase-time index. |
| `apps/api/tests/conftest.py`, `apps/api/tests/test_olist_import.py` | Backend test patterns. |
| `apps/web/src/App.tsx`, `apps/web/vite.config.js`, `apps/web/tests/smoke.test.tsx` | Frontend root, `/api` proxy and test pattern. |
| `data/olist.db` | Facts checked on 2026-12-28: timestamp format, index use, latest order date. |
| WCAG 2.1 AA | Accessibility target (§10). |

## 15. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-28 | 0.1 | → draft | Agent | Created from intent OV-01 v0.2, after the owner decided intent §14 Q1–Q21. |
| 2026-12-28 | 0.1 | draft → spec-review | Agent | Parts A–B filled in: one read-only endpoint, the overview section and four error codes. Ready for Gate 2 review. |
| 2026-12-28 | 0.1 | spec-review → spec-approved | Devika | Gate 2 checklist and "Approved" ticked; approver and date not written in the Gate 2 table; `spec_approver` set. |
| 2026-12-28 | 0.1 | spec-approved → in-delivery | Agent | Plan `tasks/work/OV-01/plan.md` created (status `plan-review`) and linked. |
