---
spec_id: OV-03
title: View delivery performance
intent: tasks/work/OV-03/intent.md
plan: tasks/work/OV-03/plan.md
status: in-delivery
version: 0.4
author: Agent
spec_approver: Devika
created: 2026-12-28
last_updated: 2026-12-28
---

# View delivery performance — Technical Specification

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Paths adapted to tasks/work/<id>/ per constitution.md §4.1. -->

Before acting, check the intent's status; if it isn't `intent-approved` or `in-delivery`, stop and report.

| Spec status | What the agent may do |
|---|---|
| `draft` | Read the intent, the project docs and the code. Fill in Parts A–B. Do not write code. |
| `spec-review` | Wait. Revise only when a reviewer asks, or to record an owner's answer to an open question (constitution.md §5.6). |
| `spec-approved` | Create `tasks/work/OV-03/plan.md`, link it in `plan:`, set status `in-delivery`. Do not edit Parts A–B. |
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
| Intent | [OV-03](intent.md) v0.3 |
| Approved on | 2026-12-28 |
| Approved by | Devika (intent Gate 1 table: "Approved", Devika, 2026-12-28, v0.3) |
| Objective | Operations users can judge, directly on the overview, whether delivery promises are being kept, and see which late orders still need action. Baseline: not possible in the application today (verified absent, §4). Target: available for the default period and for any period the user selects. The issue gives no numeric success measure. |
| Out of scope | O1, O2, O3, O4, O5, O6, O7, O8. These must not be designed or built. In particular: no prediction or at-risk figure (O1), no filters beyond the OV-01 period (O4), no order list and no clickable figures (O6), no previous-period comparison or daily breakdown (O7). |

The design rests on the owner's answers in intent §14 (Devika, 2026-12-28):

- OQ-01: the reference day is the end of the data (BR15)
- OQ-02, OQ-05: the estimated delivery date is the promise; calendar days are compared (BR14, BR15)
- OQ-03: delivered and open follow the OV-02 stages; Cancelled is in no figure (BR13)
- OQ-04: deliveries count in the period of their purchase date (BR19)
- OQ-06: the rate is a whole percentage (BR16)
- OQ-07: 46 days or more is "No outcome recorded", whatever the period (BR17)
- OQ-08: no "Not yet due" figure (BR20)

It inherits OV-01's period rules and OV-02's stage rules (BR8, BR9).

## 2. Requirement mapping

| Intent ref (S/BR/AC) | Technical requirement | Design section |
|---|---|---|
| S1 | The API returns, for the orders placed in the period, the number delivered on time and delivered late. The UI shows them. | §6.1, §6.2, §7 |
| S2 | The API returns the on-time rate, or `null` when nothing was delivered. The UI shows it as a whole percentage, or "No deliveries yet". | §6.1, §6.2, §7 |
| S3 | The API returns the overdue count computed over all open orders, never filtered by the period. The UI shows it in its own group, apart from the delivered figures, with the statement that it ignores the period. | §6.1, §6.2, §7 |
| S4 | The API returns the no-outcome count. The UI shows it in the open-orders group, labelled as a limitation of the data. | §6.1, §6.2, §7 |
| BR11 | The overview page always renders the delivery section. | §4, §6.2 |
| BR12 | "No outcome recorded" carries its explanation; "No deliveries yet" replaces a rate that cannot be computed; unavailable data shows a message, never zeros. | §6.2, §8 |
| BR13 | Two disjoint row sets, both excluding `order_status` "canceled" and "unavailable": delivered (delivery date recorded) and open (delivery date not recorded). Within each, the `CASE`/comparison puts a row in exactly one figure. | §7 steps 3–5 |
| BR14 | `substr(delivered,1,10) <= substr(estimated,1,10)` → on time, otherwise late. | §7 step 4 |
| BR15 | Days past = reference day − promised day, in whole days; 1 to 45 → overdue. Reference day = `latest_order_date`. | §7 step 5 |
| BR16 | `on_time_rate` = on_time ÷ (on_time + late) × 100, unrounded; the UI rounds it half away from zero to a whole number. | §6.1, §6.2, §7 step 6 |
| BR17 | Days past ≥ 46 → no outcome recorded, over all open orders. | §7 step 5 |
| BR18 | The open-orders query has no period condition. | §7 step 5 |
| BR19 | The delivered query uses the OV-01 purchase-date range. | §7 step 4 |
| BR20 | Open orders with days past ≤ 0 are counted in no figure and not returned. | §7 step 5 |
| AC-21 | `delivered.on_time`, `delivered.late` and `open.overdue` are returned and shown. | §6.1, §6.2 |
| AC-22 | `delivered.on_time_rate` is computed from delivered orders only, and shown. | §6.1, §6.2, §7 |
| AC-23 | Same-day delivery satisfies `<=` in §7 step 4. | §7 |
| AC-24 | Two visually separate groups, each with its own sub-heading; every figure a text name and a text value; no colour carries meaning. | §6.2, §10 |
| AC-25 | `open` does not depend on `start`/`end`; the UI shows the period statement under the open group. | §6.1, §6.2, §7 |
| AC-26 | `on_time_rate` is `null` when on_time + late = 0; the UI shows "No deliveries yet". | §6.1, §6.2 |
| AC-27 | `open.no_outcome` is shown as "No outcome recorded" with its explanation, never added to overdue. | §6.2, §7 |
| AC-28 | Boundary: 45 days past → overdue; 46 → no outcome. | §7 step 5 |
| AC-29 | Data not readable → 503 `ORDER_DATA_UNAVAILABLE`; the section shows only the unavailable message. | §6.2, §8 |
| AC-30 | `/api/orders/volume`, `/api/orders/stages`, `/api/health`, `/api/dataset`, and the OV-01 and OV-02 sections are unchanged; their tests keep passing. | §4, §10 |

---

# Part B — Technical design

## 3. Design overview

A new read-only endpoint in the backend orders module, `GET /api/orders/delivery`, returns two groups of figures. **Delivered**: for the orders placed in the requested period (OV-01's purchase-date range and period rules), how many were delivered on or before their promised day and how many after, with the on-time rate. **Open**: over every open order whatever the period, how many are 1 to 45 days past their promised day (overdue) and how many 46 days or more (no outcome recorded), measured on the latest order date. Cancelled orders follow OV-02 BR8 and are in neither group. All values are bound as parameters.

A new delivery section on the overview receives the period the OV-01 section shows, exactly as the OV-02 fulfilment section does, and shows the two groups side by side as text, with the explanatory notes.

```mermaid
flowchart LR
    OV["OrderVolume<br/>(OV-01, unchanged)"] -->|"onPeriodShown(period)"| OP["OverviewPage"]
    OP -->|"period"| FS["FulfilmentStages<br/>(OV-02, unchanged)"]
    OP -->|"period"| DP["DeliveryPerformance<br/>(new)"]
    DP -->|"GET /api/orders/delivery?start&end"| R["orders router<br/>/delivery"]
    R --> S["orders service<br/>delivery_performance()"]
    S -->|"read-only, get_db"| D[("data/olist.db<br/>olist_orders")]
```

## 4. Architecture impact

| Layer/module | Impact | Pattern followed | Doc reference |
|---|---|---|---|
| `apps/api/app/modules/orders/router.py` | modified: add `GET /delivery`, mapping service errors to 422 and 503 exactly as `/volume` and `/stages` do | Thin router | constitution.md §3.2.1–3; `docs/architecture.md` §A3 |
| `apps/api/app/modules/orders/service.py` | modified: add `delivery_performance(db, start, end)`, the constant `NO_OUTCOME_AFTER_DAYS = 45` and two fixed SQL statements. Reuses `validate_period`, `latest_order_date`, `resolve_periods`, `_day_after` and `CANCELLED_STATUSES`, and changes none of them | Plain functions over a `sqlite3.Connection`; parameterised SQL | constitution.md §3.2.4 |
| `apps/api/app/modules/orders/schemas.py` | modified: add `DeliveredFigures`, `OpenFigures` and `DeliveryPerformance`, reusing `Period` | Pydantic response models | `docs/architecture.md` §A3 |
| `apps/api/app/main.py` | none: the orders router is already included under `/api` | — | — |
| `apps/web/src/features/orders/api.ts` | modified: add `fetchDeliveryPerformance`, its types, `DeliveryPerformanceError` and `formatRate`. Existing exports unchanged | One API module per feature; relative `/api` URL; typed error kinds | constitution.md §3.3.2–3 |
| `apps/web/src/features/orders/DeliveryPerformance.tsx` | new: the delivery section, with the same request, cancel and dimming behaviour as `FulfilmentStages` | Section component (`card`, `stat`) | constitution.md §3.3.1, §3.3.4 |
| `apps/web/src/pages/OverviewPage.tsx` | modified: renders `DeliveryPerformance period={period}` after `FulfilmentStages` | Page composes feature sections | OV-02 spec §6.2 |
| `apps/web/src/features/orders/OrderVolume.tsx`, `FulfilmentStages.tsx` | none | — | — |
| `apps/web/src/styles/app.css` | modified: styles for the two groups and the notes, using existing theme tokens | Existing stylesheet | `apps/web/src/styles/theme.css` |
| Tests | new: `apps/api/tests/test_delivery_performance.py` and `apps/web/tests/delivery-performance.test.tsx`. Existing tests unchanged | pytest with a temporary SQLite file through `DATABASE_PATH`; Vitest with a stubbed `fetch` | `apps/api/tests/test_fulfilment_stages.py`; `apps/web/tests/fulfilment-stages.test.tsx` |

## 5. Data model changes

None. OV-03 only reads `olist_orders`: `order_status`, `order_purchase_timestamp`, `order_delivered_customer_date` and `order_estimated_delivery_date`. No table, column or index is added.

| Entity | Change | Migration/backfill | Reversible? |
|---|---|---|---|
| None | None | None | N/A — nothing changes |

| Aspect | Strategy |
|---|---|
| Seed/fixture data | None in the repository. Backend tests build a temporary SQLite file with chosen statuses and dates, covering: delivered the day before, on and after the promise; a delivery later on the promised day (time of day ignored); open orders 0, 1, 45 and 46 days past at the reference day; an open order placed outside the period; a canceled order with a delivery date; an unavailable order; a "delivered" order with no delivery date; an empty string as a missing date. Frontend tests stub `fetch`. |
| Reset | `npm run data:import` rebuilds `data/olist.db`. Test databases are temporary per test. |

## 6. Interface contracts

### 6.1 API

| Method | Path | Request | Success | Errors |
|---|---|---|---|---|
| `GET` | `/api/orders/delivery` | Query, as for `/api/orders/volume`: `start` and `end`, ISO dates (`YYYY-MM-DD`), inclusive, both or neither. Neither: the default period. | `200`, JSON below | `INVALID_DATE`, `PERIOD_INCOMPLETE`, `PERIOD_START_AFTER_END`, `ORDER_DATA_UNAVAILABLE` (§8) |

Success body (example: 2018-08-01 to 2018-08-28 on today's data):

```json
{
  "period": { "start": "2018-08-01", "end": "2018-08-28", "days": 28 },
  "is_default_period": false,
  "latest_order_date": "2018-10-17",
  "delivered": { "on_time": 5947, "late": 393, "on_time_rate": 93.80126182965299 },
  "open": { "reference_date": "2018-10-17", "overdue": 4, "no_outcome": 1733, "no_outcome_after_days": 45 }
}
```

| Field | Type | Meaning |
|---|---|---|
| `period`, `is_default_period`, `latest_order_date` | as in `/api/orders/volume` | The period the `delivered` figures cover, resolved by the same rules. |
| `delivered.on_time`, `delivered.late` | integer ≥ 0 | Orders placed in the period and delivered, on or before / after their promised day (BR14, BR19). |
| `delivered.on_time_rate` | number 0–100, or `null` | `on_time ÷ (on_time + late) × 100`, unrounded; `null` when both are 0 (AC-26). |
| `open.reference_date` | ISO date | The day "past the promise" is measured on: always `latest_order_date` (BR15). |
| `open.overdue` | integer ≥ 0 | Open orders 1 to 45 days past their promised day, whatever the period (BR15, BR18). |
| `open.no_outcome` | integer ≥ 0 | Open orders 46 days or more past their promised day, whatever the period (BR17). |
| `open.no_outcome_after_days` | integer | 45: the limit, returned so the UI's wording never disagrees with the rule. |

`open` is the same for every period on the same data (AC-25). Error bodies are as for `/api/orders/volume`. `GET /api/orders/volume` and `GET /api/orders/stages` are unchanged.

### 6.2 UI

| Component | Change | Loading / Empty / Error / Success states | Visibility conditions |
|---|---|---|---|
| Overview page (`OverviewPage`) | modified | Renders `DeliveryPerformance` with the same `period` it already passes to `FulfilmentStages`. No states of its own. | Always. |
| Delivery section (`DeliveryPerformance`) | new | **Requests:** as `FulfilmentStages` (OV-02 spec §6.2): the default period until a period is received; a new request only when the period differs from the one shown; the request in progress is cancelled, so an older answer never replaces a newer one. **Loading:** on first load, empty placeholders and `aria-busy`; on a period change, the last figures stay visible, dimmed and `aria-busy`. **Empty:** a period with no deliveries is a success: "On time" 0, "Late" 0, "On-time rate" "No deliveries yet" (AC-26). The open group is shown as usual, with 0 where there are none. **Error:** for `ORDER_DATA_UNAVAILABLE`, any other error status or a network failure, only "Delivery performance is not available right now." (intent §11, OQ-10), `role="alert"`, no figures. **Success:** the heading "Delivery performance" (§13 OQ-S1), then two groups (below). | Always shown on the overview, below the fulfilment section. |
| Delivered group | new | Sub-heading "Delivered orders" (§13 OQ-S1). A description list: "On time" / count; "Late" / count; "On-time rate" / whole percentage (e.g. "94%") or "No deliveries yet". Counts with thousands separators. | With Success. |
| Open-orders group | new | A separate box with its own sub-heading "Open orders" (§13 OQ-S1), so it is visually apart from the delivered group (AC-24). A description list: "Overdue" / count; "No outcome recorded" / count. Under it, the two notes (intent §11, OQ-09): "Overdue includes every open order past its promised date, whatever the period." (AC-25) and "No outcome recorded: open orders more than 45 days past their promised date. Olist has no later record of them." (AC-27), with the 45 taken from `no_outcome_after_days`. | With Success. |
| All figures | — | Plain text only: no link, button, `tabindex` or click handler (O6). No colour or icon carries meaning (AC-24). | — |

### 6.3 Other interfaces

None. No configuration, environment variable, event or file is added or changed.

## 7. Business logic and validation

`delivery_performance(db, start, end)` runs these steps in order:

1. **Validate.** `validate_period(start, end)`, unchanged: `PERIOD_INCOMPLETE` or `PERIOD_START_AFTER_END`. Badly formed dates are rejected before this step: `INVALID_DATE`.
2. **Resolve.** `latest_order_date(db)` (missing or empty table → `ORDER_DATA_UNAVAILABLE`), then `resolve_periods(...)`; only the period is used. The reference day is `latest` (BR15).
3. **Exclude Cancelled.** Both queries below keep only rows whose `order_status` is not `?` ("canceled") or `?` ("unavailable"): the bound `CANCELLED_STATUSES` from OV-02 (BR13). "Recorded" means not NULL and not the empty string, as in OV-02.
4. **Delivered (period).** Rows with `order_purchase_timestamp >= ?` and `< ?` (the OV-01 bounds, BR19) and a recorded `order_delivered_customer_date`. On time when `substr(order_delivered_customer_date, 1, 10) <= substr(order_estimated_delivery_date, 1, 10)`, otherwise late (BR14, AC-23): calendar days compared as text, time of day ignored. Sums are wrapped in `COALESCE(…, 0)` so an empty period gives 0, not null.
5. **Open (whatever the period).** Rows with no recorded `order_delivered_customer_date`, with no purchase-date condition (BR18). Days past = `julianday(?) − julianday(substr(order_estimated_delivery_date, 1, 10))`, the reference day bound. 1 to `?` (45) → overdue (BR15); more than `?` → no outcome recorded (BR17, AC-28); 0 or less → in no figure (BR20).
6. **Rate.** `on_time_rate` = `on_time / (on_time + late) * 100` in Python, or `None` when the sum is 0 (BR16, AC-26). Not rounded on the server, so the UI rounds once.

The SQL text is fixed; every value (statuses, dates, the 45-day limit) is bound (constitution.md §3.2.4). The case of an order with no promised date is §13 OQ-S2.

| Intent rule | Enforced in | Order of checks | Failure → error code |
|---|---|---|---|
| BR11 | `OverviewPage`; the endpoint in `router.py` | 1. The database is available (`get_db`) | `ORDER_DATA_UNAVAILABLE` |
| BR19 | `service.py`, steps 1, 2, 4 | 2. Dates well formed; 3. both or neither; 4. start on or before end; 5. orders exist | `INVALID_DATE`; `PERIOD_INCOMPLETE`; `PERIOD_START_AFTER_END`; `ORDER_DATA_UNAVAILABLE` |
| BR13–BR18, BR20 | `service.py`, steps 3–6 | After the checks above; cannot fail except a missing table | `ORDER_DATA_UNAVAILABLE` |
| BR12 | `DeliveryPerformance` | — | — |

## 8. Error handling

| Code | HTTP/type | Message (from intent §11) | Raised where | Side effects on failure |
|---|---|---|---|---|
| `INVALID_DATE` | 422, FastAPI's standard validation body | None shown: the UI only sends periods the OV-01 section has shown. If it occurs, the unavailable message. | FastAPI query validation | None (read-only) |
| `PERIOD_INCOMPLETE` | 422, `{"detail": {"code", "message"}}` | None shown, as above. | `service.py`, step 1 | None (read-only) |
| `PERIOD_START_AFTER_END` | 422, `{"detail": {"code", "message"}}` | None shown: the section only receives valid periods. If it occurs, the unavailable message. | `service.py`, step 1 | None (read-only) |
| `ORDER_DATA_UNAVAILABLE` | 503: the service's `{"detail": {"code", "message"}}`, or `get_db`'s existing string `detail` when the file is missing | "Delivery performance is not available right now." (intent §11, OQ-10; shown by the UI, never the server's `message`) | `get_db`; `service.py`, steps 2, 4, 5. The UI maps any other error status and network failures to it. | None (read-only); no figures shown |

## 9. Security, privacy and permissions

| Concern | Design |
|---|---|
| Authorization | None, by decision: there is no sign-in (`docs/architecture.md` §A5), and the product owner accepted that OV-03 is open to anyone who can reach the application until sign-in exists (intent OQ-11, Devika, 2026-12-28; constitution.md §3.5.2). |
| Input sanitisation | `start` and `end` are parsed as dates by FastAPI; anything else is rejected (`INVALID_DATE`). They, the statuses, the reference day and the 45-day limit reach SQL only as bound parameters. |
| Data exposure | Four counts, one rate, two dates and the limit: no order IDs, customers, sellers, individual dates or prices (constitution.md §2.4). Nothing is logged beyond Uvicorn's access log. |
| Secrets | None. The OpenAI connection is not used. |
| Server-side enforcement vs UI hints | All classification, counting and the rate are computed on the server; the UI only formats them. The database is opened read-only (`mode=ro`). |

## 10. Non-functional considerations

| Area | Requirement or approach |
|---|---|
| Performance | The default request answers in under 500 ms on the full dataset on a developer machine. Measured read-only on 2026-12-28: delivered query 0 ms (default period), 47 ms (28 days in August 2018), 856 ms (all the data), using the existing `ix_olist_orders_order_purchase_timestamp` index (`EXPLAIN QUERY PLAN`: SEARCH); open-orders query 45 ms (full table SCAN, independent of the period). |
| Accessibility | WCAG 2.1 AA, as OV-01 and OV-02. Heading, two sub-headed groups and description lists, read in order. Nothing relies on colour (AC-24). `aria-busy` while loading, `role="alert"` for the unavailable message. No interactive elements (O6). |
| Compatibility / backward compatibility | Additive only: one new endpoint and one new section. `/api/orders/volume`, `/api/orders/stages`, `/api/health`, `/api/dataset`, `OrderVolume` and `FulfilmentStages` are unchanged, so their tests keep passing (AC-30). OV-10 can add optional filter parameters later without changing the fields (BR18 "matches the other filters"). |
| Observability | N/A — no logs, metrics or traces are added. |

## 11. Alternatives considered

| Option | Pros | Cons | Decision |
|---|---|---|---|
| One endpoint `/api/orders/delivery` returning both groups | One request, one error state for the section, one place for the reference day | The open group is recomputed on each period change (45 ms) | Chosen |
| Two endpoints: delivered (with period) and open (no period) | The open figures could be fetched once | Two error states in one section; more code for a 45 ms saving | Rejected |
| Add the figures to `/api/orders/stages` | Fewer endpoints | Changes OV-02's contract; mixes two features' rules | Rejected |
| Reference day = today's date | — | Rejected by the owner (intent OQ-01): overdue would always be 0 | Rejected |
| Round the rate on the server | One place for the display rule | A rounded value loses precision for any other use; the UI already rounds OV-01's change the same way | Rejected |
| Compute classifications in Python over fetched rows | Easier to read for some | Moves up to 98,207 rows into Python; slower | Rejected |
| Add an index for the open-orders query | Faster scan | A data model change and import rebuild for a 45 ms query | Rejected |

## 12. Design risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The default period shows "No deliveries yet", because the data ends (all 8 orders in it are Cancelled). | High | Medium | Expected by intent case 3 and accepted with OV-01's default. Labelling how current the data is belongs to OV-11 (O5). |
| Nearly every open order (1,733 of 1,737) is "No outcome recorded", so overdue looks small. | High | Low | The owner's rule (BR17); the note explains it (AC-27). |
| The delivered rule and OV-02's Delivered stage drift apart later. | Low | Medium | Both use `CANCELLED_STATUSES` and the same "recorded" test; a backend test asserts on_time + late equals OV-02's `delivered` count for the same period. |
| Promised and delivery dates are compared as recorded, with no time-zone conversion. | Low | Low | The owner's rule (OQ-05); the promised date has no time of day. |
| A future dataset has orders with no promised date. | Low | Medium | §13 OQ-S2. |

---

## GATE 2 — Spec approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status spec-approved. -->

**Approver checklist**

- [x] Every intent item is mapped in §2, and nothing out of scope is designed.
- [x] The design follows the project architecture and conventions (§4).
- [x] Contracts §§4–8 are complete and backward compatible, or the breakage is accepted.
- [x] Security and non-functional requirements are addressed (§§9–10).
- [x] Risks are acceptable (§12), and no blocking open question in §13 is still open.

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☑  Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-28 | v0.2 |

On approval the human sets status: `spec-approved`.

---

# Part C — Tracking

## 13. Open questions

Columns follow constitution.md §5. "Blocking" means it blocks Gate 2. The three intent questions marked "needed before Gate 2" are carried here, and are answered in the intent.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-09 (intent) | What exact wording states that overdue ignores the period, and explains "No outcome recorded"? Proposed in intent §11: "Overdue includes every open order past its promised date, whatever the period." and "No outcome recorded: open orders more than 45 days past their promised date. Olist has no later record of them." | The notes in §6.2 (AC-25, AC-27). | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: accepted as proposed. Recorded in intent §14; applied to §6.2. |
| OQ-10 (intent) | What does the user see when the data is unavailable? Proposed: "Delivery performance is not available right now." | The error text in §6.2 and §8 (AC-29). | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: accepted as proposed. Recorded in intent §14; applied to §6.2 and §8. |
| OQ-11 (intent) | Is OV-03 open to anyone who can reach the application until sign-in exists, as OV-01 and OV-02 are? | §9 Authorization; constitution.md §3.5.2 requires the product owner's acceptance. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: yes, open to anyone until sign-in exists. Recorded in intent §14; applied to §9. |
| OQ-S1 | The intent gives no headings or labels for the section. Proposed: section heading "Delivery performance" (issue #3's title); group sub-headings "Delivered orders" and "Open orders"; figure labels "On time", "Late", "On-time rate", "Overdue", "No outcome recorded". | The visible text and accessible names in §6.2. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: accepted as proposed. Applied to §6.2. |
| OQ-S2 | What happens to an order with no promised date? No loaded order lacks one (intent §4), but the rule is undefined. Options: count it in no figure and say so; count it as "No outcome recorded"; or treat the data as unavailable. | BR12 (missing information shown as a limitation); the behaviour of §7 steps 4–5 for such rows. | non-blocking: no loaded order lacks a promised date; needed before Gate 3, so tests can cover it | Agent / 2026-12-28 | Technical lead | answered | Devika, 2026-12-28: an order with no recorded promised date (NULL or '') is in no figure. Applies to §7 steps 4–5; tested in plan T2. |
| OQ-S3 | Who is the technical lead approving this spec? `spec_approver` is blank because no one was named. | Gate 2 cannot be recorded without one. | blocking | Agent / 2026-12-28 | Technical lead | answered | Devika, 2026-12-28: Devika is the technical lead and spec approver (also the intent's product owner). |
| OQ-S4 | OV-02 is not yet released (its plan waits for the M2 check), and OV-03 builds on its `CANCELLED_STATUSES` and the `period` passed by `OverviewPage`. Should OV-03 be built on the OV-02 branch, or wait until OV-02 is merged? | Where the OV-03 branch starts; whether the plan can begin. | non-blocking: does not change the design; needed before Gate 3 | Agent / 2026-12-28 | Technical lead | answered | Devika, 2026-12-28: branch `feature/OV-03-delivery-performance` from `feature/OV-02-fulfilment-status`, stacked as OV-02 was on OV-01; it is merged after OV-02. |

## 14. References

| Reference | Used for |
|---|---|
| [tasks/work/OV-03/intent.md](intent.md) v0.3 | Every requirement and decision. |
| [tasks/work/OV-02/spec.md](../OV-02/spec.md), [tasks/work/OV-01/spec.md](../OV-01/spec.md) | Period rules, error codes, UI states, the section pattern and test patterns this spec reuses. |
| constitution.md | Stack, thin routers, parameterised SQL, error shape, one API module per feature, aggregates only (§§2–3), open questions (§5). |
| CLAUDE.md | The `/api` router and feature slices. |
| docs/architecture.md | Request flow (§A4), identity (§A5), verification (§A8). |
| docs/domain.md | Order dates and statuses (§4.1, §7). |
| `apps/api/app/modules/orders/service.py` | `validate_period`, `latest_order_date`, `resolve_periods`, `_day_after`, `CANCELLED_STATUSES`. |
| `apps/web/src/features/orders/FulfilmentStages.tsx`, `api.ts`, `apps/web/src/pages/OverviewPage.tsx` | The section and request pattern, and the integration point. |
| `data/olist.db` | Checked read-only on 2026-12-28: the figures for intent cases 3–5 (0/0, overdue 4, no outcome 1,733; 5,947/393; 89,936/6,534), timings and query plans. |
| WCAG 2.1 AA | Accessibility target (§10). |

## 15. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-28 | 0.1 | → draft | Agent | Created from intent OV-03 v0.3 (Gate 1 approved by Devika, 2026-12-28). |
| 2026-12-28 | 0.1 | draft → spec-review | Agent | Parts A–B filled in: one read-only endpoint with a delivered group (period) and an open group (whatever the period), one new section, no data changes. 7 open questions: 5 block Gate 2, 2 non-blocking. Ready for Gate 2 review. |
| 2026-12-28 | 0.1 | spec-review → spec-approved | Devika | `spec_approver` set; Gate 2 checklist ticked; "Approved", Devika, 2026-12-28, v0.1 written in the Gate 2 table, while 5 blocking questions were still open. |
| 2026-12-28 | 0.2 | spec-approved → spec-review | Agent | Recorded Devika's answers to OQ-09, OQ-10, OQ-11, OQ-S1, OQ-S3 and OQ-S4 (constitution.md §5.6); applied the wordings and labels to §6.2 and §8, and the visibility decision to §9. OQ-S2 stays open (non-blocking, needed before Gate 3). Status returned to `spec-review` because the Gate 2 approval was recorded on v0.1 before these answers (§5.3); it needs re-confirming on v0.2. |
| 2026-12-28 | 0.2 | spec-review → spec-approved | Devika | Status set back to `spec-approved`; Gate 2 table now reads "Approved", Devika, 2026-12-28, v0.2. No blocking question open. |
| 2026-12-28 | 0.3 | spec-approved → in-delivery | Agent | Plan `tasks/work/OV-03/plan.md` created (status `plan-review`) and linked. Parts A–B unchanged. OQ-S2 carried to plan §21 as blocking Gate 3. |
| 2026-12-28 | 0.4 | — (in-delivery) | Agent | Recorded Devika's answer to OQ-S2 in §13 (constitution.md §5.6): an order with no promised date is in no figure. Parts A–B unchanged (frozen); the decision applies to §7 steps 4–5. |
