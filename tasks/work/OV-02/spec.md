---
spec_id: OV-02
title: View fulfilment status
intent: tasks/work/OV-02/intent.md
plan: tasks/work/OV-02/plan.md
status: in-delivery
version: 0.9
author: Agent
spec_approver: Devika
created: 2026-12-28
last_updated: 2026-12-28
---

# View fulfilment status — Technical Specification

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Paths adapted to tasks/work/<id>/ per constitution.md §4.1. -->

Before acting, check the intent's status; if it isn't `intent-approved` or `in-delivery`, stop and report.

| Spec status | What the agent may do |
|---|---|
| `draft` | Read the intent, the project docs and the code. Fill in Parts A–B. Do not write code. |
| `spec-review` | Wait. Revise only when a reviewer asks, or to record an owner's answer to an open question (constitution.md §5.6). |
| `spec-approved` | Create `tasks/work/OV-02/plan.md`, link it in `plan:`, set status `in-delivery`. Do not edit Parts A–B. |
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
| Intent | [OV-02](intent.md) v0.2 |
| Approved on | 2026-12-28 |
| Approved by | Devika (intent Gate 1 table: "Approved", Devika, 2026-12-28, v0.2) |
| Objective | Operations users can see the spread of orders across fulfilment stages for a period directly on the overview, without exporting or adding up raw records. Baseline: not possible in the application today (verified absent, §4). Target: available for the default period and for any period the user selects. The issue gives no numeric success measure. |
| Out of scope | O1, O2, O3, O4, O5, O6, O7, O8, O9. These must not be designed or built. In particular: no order list and no clickable counts (O8), and no status filter (O9). |

The design rests on the owner's answers in intent §14 (2026-12-28):

- OQ-01 (the five D2 stages)
- OQ-02 and OQ-03 (canceled and unavailable orders are Cancelled)
- OQ-04 and OQ-05 (otherwise the furthest stage recorded, and the dates decide)
- OQ-06 (the stage at the end of the data)
- OQ-07 (no order list)
- OQ-08 (no status filter)

It also inherits OV-01's period rules (OV-01 intent Q1, Q4, Q5, Q12, Q17).

## 2. Requirement mapping

| Intent ref (S/BR/AC) | Technical requirement | Design section |
|---|---|---|
| S1 | The API returns, for the orders placed in the period, the number in each stage. The UI shows them. | §6.1, §6.2, §7 |
| S2 | The API always returns all five stages, with 0 where there are none. The UI shows each one's name and count as text. | §6.1, §6.2 |
| S3 | The UI shows the cancellation-date note under the stage counts. | §6.2 |
| S4 | The stage of each order is worked out on the server by one rule (§7 step 4), so each order is in exactly one stage. | §7 |
| BR3 | The overview page shows the fulfilment section. | §4, §6.2 |
| BR4 | No status filter in OV-02 (O9). The endpoint and the section always cover all five stages. OV-10 can add an optional filter parameter later without changing existing fields. | §6.1, §10 |
| BR5 | The stage counts use the same purchase-date range, the same table and the same period rules as `GET /api/orders/volume`, so their sum equals its `total`. | §7, §10 |
| BR6 | `stages` holds exactly five entries, in this order: `awaiting_approval`, `with_seller`, `with_carrier`, `delivered`, `cancelled`. The UI labels them "Awaiting approval", "With seller", "With carrier", "Delivered", "Cancelled". | §6.1, §6.2 |
| BR7 | One row of `olist_orders` per order, and one stage per row (§7 step 4). | §7 |
| BR8 | §7 step 4, first branch: `order_status` "canceled" or "unavailable" → `cancelled`, whatever the dates. | §7 |
| BR9 | §7 step 4, remaining branches, in this order: delivery date → `delivered`; carrier date → `with_carrier`; approval date → `with_seller`; none → `awaiting_approval`. The dates are tested for presence only, never compared in time, and the status is not used. | §7 |
| BR10 | The stage is computed from the dates as loaded, that is at the end of the data. Dates are never compared with the period's end. | §7 |
| AC-9 | Each entry's `orders` is the number of orders placed in the period in that stage, and the UI shows it. | §6.1, §6.2, §7 |
| AC-10 | `total` = the sum of `stages[].orders`, and equals `GET /api/orders/volume`'s `total` for the same period. | §6.1, §7 |
| AC-11 | A stage with no orders is returned with `orders: 0` and shown as "0". | §6.1, §6.2 |
| AC-12 | Each stage is shown as a visible text name with a visible text count. Colour is not used to tell stages apart. | §6.2, §10 |
| AC-14 | An order with no later date stays in the stage of its furthest recorded date (§7 step 4). | §7 |
| AC-15 | The cancellation-date note is always shown with the counts. | §6.2 |
| AC-16 | When the data cannot be read, the section shows the unavailable message and no counts. | §6.2, §8 |
| AC-17 | `GET /api/orders/volume`, `GET /api/health`, `GET /api/dataset` and the OV-01 section are unchanged. The OV-01 and AC-8 tests keep passing. | §4, §10 |
| AC-18 | §7 step 4, first branch. | §7 |
| AC-19 | §7 step 4, remaining branches: presence of dates only, status ignored. | §7 |
| AC-20 | The stage counts are plain text: no link, button, `tabindex` or click handler. | §6.2 |

---

# Part B — Technical design

## 3. Design overview

A new read-only endpoint in the backend orders module, `GET /api/orders/stages`, counts the orders placed in the requested period by fulfilment stage. It reuses OV-01's period functions (validation, the default period, the purchase-date range), so it covers exactly the orders that `GET /api/orders/volume` counts, and the stage counts add up to that total. One SQL `CASE` expression assigns each order its stage, so the rule lives in one place. Every value is bound as a parameter.

A new fulfilment section on the overview calls the endpoint through the existing `/api` proxy and shows the five stages as names and numbers, with the cancellation-date note. The period fields stay in the OV-01 section. The overview page passes the period that the OV-01 section shows to the fulfilment section, so both always describe the same period.

```mermaid
flowchart LR
    U["Operations user"] --> PF["PeriodFields<br/>(OV-01, unchanged)"]
    PF --> OV["OrderVolume<br/>(OV-01)"]
    OV -->|"onPeriodShown(period)"| OP["OverviewPage"]
    OP -->|"period"| FS["FulfilmentStages<br/>(new)"]
    FS -->|"GET /api/orders/stages?start&end"| R["orders router<br/>/stages"]
    R --> S["orders service<br/>stage_counts()"]
    S -->|"read-only, get_db"| D[("data/olist.db<br/>olist_orders")]
```

## 4. Architecture impact

| Layer/module | Impact | Pattern followed | Doc reference |
|---|---|---|---|
| `apps/api/app/modules/orders/router.py` | modified: add `GET /stages` beside `GET /volume`, mapping service errors to 422 and 503 exactly as `/volume` does | Thin router: parse, call the service, map errors | constitution.md §3.2.1–3; `docs/architecture.md` §A3 |
| `apps/api/app/modules/orders/service.py` | modified: add `stage_counts(db, start, end)` and the stage constants. It reuses `validate_period`, `latest_order_date`, `resolve_periods` and `_day_after`, and changes none of them | Plain functions over a `sqlite3.Connection`; parameterised SQL | constitution.md §3.2.4; `docs/architecture.md` §A3 |
| `apps/api/app/modules/orders/schemas.py` | modified: add `StageCount` and `FulfilmentStages`, and reuse `Period` | Pydantic response models | `docs/architecture.md` §A3 |
| `apps/api/app/main.py` | none: the orders router is already included under `/api` | — | `apps/api/app/main.py` |
| `apps/api/app/modules/shipments/` | none: the stage is a property of an order, computed from `olist_orders` (§11) | — | `docs/domain.md` §4.3 |
| `apps/web/src/features/orders/api.ts` | modified: add `fetchFulfilmentStages`, its types, the stage labels and `FulfilmentStagesError`. Existing exports are unchanged | One API module per feature; relative `/api` URL; typed error kinds | constitution.md §3.3.2–3 |
| `apps/web/src/features/orders/FulfilmentStages.tsx` | new: the fulfilment section | Section component in the feature folder, styled like `OrderVolume` (`card`, `stat`) | constitution.md §3.3.1 |
| `apps/web/src/features/orders/OrderVolume.tsx` | modified, additively: an optional prop `onPeriodShown?: (period: Period) => void`, called with `data.period` after each successful response. Without the prop it behaves exactly as today | — | OV-01 spec §6.2 |
| `apps/web/src/pages/OverviewPage.tsx` | modified: holds the period shown, and renders `OrderVolume` then `FulfilmentStages` | Page composes feature sections | `docs/architecture.md` §A2 |
| `apps/web/src/styles/app.css` | modified: styles for the stage list and the note, using existing theme tokens | Existing stylesheet | `apps/web/src/styles/theme.css` |
| Tests | new: `apps/api/tests/test_fulfilment_stages.py` and `apps/web/tests/fulfilment-stages.test.tsx`. Existing tests unchanged | pytest with a temporary SQLite file through `DATABASE_PATH`; Vitest with a stubbed `fetch` | `apps/api/tests/test_order_volume.py` (`make_db`); `apps/web/tests/order-volume.test.tsx` |

## 5. Data model changes

None. OV-02 only reads `olist_orders`, using `order_status`, `order_purchase_timestamp`, `order_approved_at`, `order_delivered_carrier_date` and `order_delivered_customer_date` (`apps/api/app/db/olist.py`). No table, column or index is added.

| Entity | Change | Migration/backfill | Reversible? |
|---|---|---|---|
| None | None | None | N/A — nothing changes |

| Aspect | Strategy |
|---|---|
| Seed/fixture data | None in the repository. Backend tests build a temporary SQLite file holding `olist_orders` rows with chosen statuses and dates. It covers every BR8 and BR9 branch, a canceled order with a delivery date, an unavailable order with an approval date, a "delivered" order without a delivery date, dates out of sequence, and an empty string as a missing date. They point `DATABASE_PATH` at it, as `apps/api/tests/test_order_volume.py` does. Frontend tests stub `fetch`. |
| Reset | `npm run data:import` rebuilds `data/olist.db`. Test databases are temporary per test. |

## 6. Interface contracts

### 6.1 API

| Method | Path | Request | Success | Errors |
|---|---|---|---|---|
| `GET` | `/api/orders/stages` | Query, as for `/api/orders/volume`: `start` and `end`, ISO dates (`YYYY-MM-DD`), inclusive, both or neither. Neither: the default period. | `200`, JSON below | `INVALID_DATE`, `PERIOD_INCOMPLETE`, `PERIOD_START_AFTER_END`, `ORDER_DATA_UNAVAILABLE` (§8) |

Success body (example: 2018-08-01 to 2018-08-28 on today's data):

```json
{
  "period": { "start": "2018-08-01", "end": "2018-08-28", "days": 28 },
  "is_default_period": false,
  "latest_order_date": "2018-10-17",
  "total": 6493,
  "stages": [
    { "stage": "awaiting_approval", "orders": 0 },
    { "stage": "with_seller", "orders": 23 },
    { "stage": "with_carrier", "orders": 47 },
    { "stage": "delivered", "orders": 6340 },
    { "stage": "cancelled", "orders": 83 }
  ]
}
```

| Field | Type | Meaning |
|---|---|---|
| `period`, `is_default_period`, `latest_order_date` | as in `/api/orders/volume` | The period the counts cover, resolved by the same rules (OV-01 spec §6.1, §7). |
| `total` | integer ≥ 0 | Orders placed in the period; always the sum of `stages[].orders`, and equal to `/api/orders/volume`'s `total` for the same request. |
| `stages` | array of exactly 5 | In BR6 order. `stage` is one of `awaiting_approval`, `with_seller`, `with_carrier`, `delivered`, `cancelled`; `orders` is an integer ≥ 0. |

Error bodies are as for `/api/orders/volume`: `{"detail": {"code", "message"}}` for the codes the service raises. The UI decides what to show from the HTTP status and `code`, never from `message`.

`GET /api/orders/volume` is unchanged.

### 6.2 UI

| Component | Change | Loading / Empty / Error / Success states | Visibility conditions |
|---|---|---|---|
| Overview page (`OverviewPage`) | modified | Holds the period the OV-01 section shows (`undefined` until its first response). Renders `OrderVolume` with `onPeriodShown`, then `FulfilmentStages` with that period. No states of its own. | Always. |
| Fulfilment section (`FulfilmentStages`) | new | **Requests:** with no period yet, it requests the default period. When it receives a period that differs from the one it shows, it requests that period, and cancels any request still in progress, so an older answer never replaces a newer one. When the period equals the one shown, it sends nothing. **Loading:** on first load, empty placeholders and `aria-busy`. On a period change, the last counts stay visible, dimmed and `aria-busy`. No loading text, as in OV-01. **Empty:** a period with no orders is a success, and every stage shows "0". **Error:** for `ORDER_DATA_UNAVAILABLE`, any other error status or a network failure, only "Fulfilment status is not available right now." (intent §11, OQ-11), with `role="alert"` and no counts. **Success:** the heading (§13 OQ-S1), then the five stages in BR6 order, each as a text name and a count with thousands separators (e.g. "With seller" / "23"), then the note (intent §11, OQ-09). | Always shown on the overview, below the order-volume section. |
| Stage list (inside `FulfilmentStages`) | new | A description list (`dl`): each stage a `dt` (name) and `dd` (count). Plain text only: no link, button, `tabindex`, `role` or click handler (AC-20, O8). No colour or icon carries meaning (AC-12). | With the section's Success state. |
| Order-volume section (`OrderVolume`) | modified: optional `onPeriodShown` | Unchanged. After each successful response it calls `onPeriodShown(data.period)` if given. A rejected period (start after end) calls nothing, so the fulfilment section keeps the last valid period, as the OV-01 section does. A failed response (the order-volume section shows its unavailable message) also calls nothing, so the fulfilment section keeps showing the counts of the last period both sections showed, undimmed (§13 OQ-S6, option a). | Unchanged. |

### 6.3 Other interfaces

None. No configuration, environment variable, event or file is added or changed.

## 7. Business logic and validation

`stage_counts(db, start, end)` runs these steps in order:

1. **Validate.** `validate_period(start, end)`, unchanged from OV-01: `PERIOD_INCOMPLETE` or `PERIOD_START_AFTER_END`. Badly formed dates are rejected before this step: `INVALID_DATE`.
2. **Resolve the period.** `latest_order_date(db)`, then `resolve_periods(start, end, latest)`: the default is the 28 days ending on the latest order date. Only the period is used; the previous period is ignored. A missing or empty table gives `ORDER_DATA_UNAVAILABLE`.
3. **Select the orders.** Rows of `olist_orders` with `order_purchase_timestamp >= start` and `< _day_after(end)`: the same expression and bounds as `count_by_day`, so the same orders as OV-01 (BR5, AC-10).
4. **Assign stages.** One `CASE` per row, first match wins. "Recorded" means not NULL and not the empty string.
   1. `order_status` is `?` ("canceled") or `?` ("unavailable") → `cancelled` (BR8, AC-18).
   2. `order_delivered_customer_date` recorded → `delivered`.
   3. `order_delivered_carrier_date` recorded → `with_carrier`.
   4. `order_approved_at` recorded → `with_seller`.
   5. Otherwise → `awaiting_approval`. (BR9, AC-14, AC-19.)

   Dates are tested only for presence. They are never compared with each other (BR9: out-of-sequence dates do not matter) or with the period's end (BR10). The status is used only in branch 1 (BR9: the dates decide).
5. **Group and complete.** Group by stage and count. Build the five entries in BR6 order, taking 0 for a stage with no rows (AC-11). `total` is the sum of the five (AC-10).

The status values and both dates are bound as parameters. The SQL text is fixed and contains no input (constitution.md §3.2.4).

| Intent rule | Enforced in | Order of checks | Failure → error code |
|---|---|---|---|
| BR3 | `OverviewPage` always renders `FulfilmentStages`; the endpoint in `router.py` | 1. The database is available (`get_db`) | `ORDER_DATA_UNAVAILABLE` |
| BR5 | `service.py`: shared period functions and range bounds (steps 1–3) | 2. Dates well formed; 3. both or neither; 4. start on or before end; 5. orders exist (for the default period) | `INVALID_DATE`; `PERIOD_INCOMPLETE`; `PERIOD_START_AFTER_END`; `ORDER_DATA_UNAVAILABLE` |
| BR6–BR10 | `service.py`, step 4 and step 5 | After the checks above; cannot fail | — |
| BR4 | No filter parameter exists; all five stages are always returned | — | — |

## 8. Error handling

| Code | HTTP/type | Message (from intent §11) | Raised where | Side effects on failure |
|---|---|---|---|---|
| `INVALID_DATE` | 422, FastAPI's standard validation body | None shown: the UI only sends periods the OV-01 section has shown. If it occurs, the section shows the unavailable message. | FastAPI query validation in `router.py` | None (read-only) |
| `PERIOD_INCOMPLETE` | 422, `{"detail": {"code", "message"}}` | None shown, as above. | `service.py`, step 1 | None (read-only) |
| `PERIOD_START_AFTER_END` | 422, `{"detail": {"code", "message"}}` | None shown: the section only receives valid periods (§6.2). If it occurs, the unavailable message. | `service.py`, step 1 | None (read-only) |
| `ORDER_DATA_UNAVAILABLE` | 503: the service's `{"detail": {"code", "message"}}`, or `get_db`'s existing string `detail` when the file is missing | "Fulfilment status is not available right now." (shown by the UI; the server's `message` is OV-01's and is not shown) | `get_db` (file missing); `service.py`, step 2 or 3 (table missing or empty). The UI maps any other error status and network failures to it. | None (read-only); the section shows no counts |

## 9. Security, privacy and permissions

| Concern | Design |
|---|---|
| Authorization | N/A — there is no sign-in (`docs/architecture.md` §A5). Whether the section is open to anyone until sign-in exists is intent OQ-12, which the product owner must accept (constitution.md §3.5.2). |
| Input sanitisation | `start` and `end` are parsed as dates by FastAPI, and anything else is rejected (`INVALID_DATE`). They reach SQL only as bound parameters, as do the two status values. |
| Data exposure | Only five counts, the total and the period are returned: no order IDs, customers, sellers, dates of individual orders or prices (constitution.md §2.4). Nothing is logged beyond Uvicorn's access log. |
| Secrets | None. The OpenAI connection is not used. |
| Server-side enforcement vs UI hints | Stage assignment, validation and counting all happen on the server. The UI only displays. The database is opened read-only (`mode=ro`). |

## 10. Non-functional considerations

| Area | Requirement or approach |
|---|---|
| Performance | The default request answers in under 500 ms on the full dataset on a developer machine. Measured: about 40 ms warm for a 28-day period. The query is a range search on the existing `ix_olist_orders_order_purchase_timestamp` index (checked with `EXPLAIN QUERY PLAN`). A period covering all the data takes about 650 ms warm, because each matching row is read from the table (§12). |
| Accessibility | WCAG 2.1 AA, as in OV-01. Stage names and counts are text in a description list under a heading, so they are read in order. Nothing relies on colour (AC-12). The section uses `aria-busy` while loading, and `role="alert"` for the unavailable message. There are no interactive elements to reach by keyboard (AC-20). |
| Compatibility / backward compatibility | `GET /api/orders/volume`, `GET /api/health` and `GET /api/dataset` are unchanged, and the new endpoint is additive. `OrderVolume`'s new prop is optional, so the OV-01 tests, which render it without props, keep passing (AC-17). OV-10 can add optional filter parameters to `/api/orders/stages` without changing its fields (BR4). |
| Observability | N/A — no logs, metrics or traces are added; Uvicorn's access log records each request. |

## 11. Alternatives considered

| Option | Pros | Cons | Decision |
|---|---|---|---|
| A separate endpoint `/api/orders/stages` reusing OV-01's period functions | OV-01's contract and component stay untouched apart from one optional prop. The section has its own error state (AC-16). OV-10 can filter each figure separately (D9) | Two requests per period change | Chosen |
| Add `stages` to the `/api/orders/volume` response | One request, so the counts and the total come from one query run | Changes OV-01's contract. Couples the two sections' error states. The OV-01 component would have to render or pass on OV-02 data | Rejected |
| Lift the period state out of `OrderVolume` into `OverviewPage`, with both sections fed from it | One source of the period | Restructures OV-01's component and its tests | Rejected |
| Compute the stage in SQL with one `CASE` | One rule, one query, nothing else to keep in step | — | Chosen |
| Fetch each order's dates and compute the stage in Python | Easier to read for some | Moves up to 99,441 rows into Python; slower | Rejected |
| Put the endpoint in the `shipments` module | "Delivery" area label on issue #2 | The stage is derived from the order row, and the `shipments` module is empty; it would duplicate the period logic | Rejected |
| Add a covering index for the stage query | A whole-data period would get faster | A data model change (`olist.py`) and an import rebuild for a target the default period already meets | Rejected |

## 12. Design risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The stage counts and the OV-01 total drift apart if one side's filter changes later (for example in OV-10). | Medium | High | Both use the same functions and range bounds (§7 step 3). A backend test asserts that `stages.total` equals `volume.total` for several periods on the same database. |
| A period covering all the data takes about 650 ms. | Low | Low | Within reason for a rare request. A covering index is an option later (§11). |
| The default period shows Cancelled 8 and every other stage 0, because the data ends (intent §4). | High | Medium | Accepted with OV-01's default (OV-01 intent Q4). Labelling how current the data is belongs to OV-11 (O7). |
| Many old orders stay "With seller" or "With carrier" forever, because the stage is the one at the end of the data (BR10). Users may read them as current work. | Medium | Medium | The owner's decision (OQ-06). OV-11 labels how current the data is (O7). |
| The two sections briefly show different periods while the fulfilment request is in flight. | Medium | Low | The fulfilment section dims its counts and sets `aria-busy` until they match (§6.2). |
| The web test `BR1` already fails on this branch: it counts buttons, and the uncommitted layout adds a Menu button (`docs/architecture.md` §A8). | High | Low | Not caused by OV-02, which adds no buttons. Recorded in the plan's baseline (§13 OQ-S3). |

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
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-28 | v0.2 |

On approval the human sets status: `spec-approved`.

---

# Part C — Tracking

## 13. Open questions

Columns follow constitution.md §5. "Blocking" means it blocks Gate 2. The three intent questions marked "needed before Gate 2" are carried here, and are answered in the intent.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-09 (intent) | What exact wording states the cancellation-date limit? Proposed in intent §11: "Olist does not record when an order was cancelled, so cancelled and unavailable orders are counted as Cancelled by their status." | The note text in §6.2 (AC-15). | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: accepted as proposed. Recorded in intent §14. |
| OQ-11 (intent) | What does the user see when the data is unavailable? Proposed: "Fulfilment status is not available right now." | The error text in §6.2 and §8 (AC-16). | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: accepted as proposed. Recorded in intent §14. |
| OQ-12 (intent) | Is OV-02 open to anyone who can reach the application until sign-in exists, as OV-01 is? | §9 Authorization; constitution.md §3.5.2 requires the product owner's acceptance. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: yes, open to anyone until sign-in exists. Recorded in intent §14. Applies to §9 Authorization. |
| OQ-S1 | The intent gives no heading for the section. Proposed: "Fulfilment status", from issue #2's title. | The section's visible heading and accessible name (§6.2). | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: "Fulfilment status". Applies to the heading in §6.2. |
| OQ-S2 | Is a separate endpoint (`/api/orders/stages`) with the period passed from the OV-01 section the right design, rather than adding `stages` to `/api/orders/volume` (§11)? | It fixes the contract in §6.1 and the change to `OrderVolume` in §6.2. | blocking | Agent / 2026-12-28 | Technical lead | answered | Devika, 2026-12-28: yes, a separate endpoint (§11, as designed). |
| OQ-S3 | The web test `BR1` already fails on this branch because of the uncommitted layout (§12). Should it be fixed before OV-02 starts, or recorded as a known failure in the plan's baseline? | The AC-17 regression check cannot pass cleanly while it fails. | non-blocking: it does not change this design; needed before Gate 3 | Agent / 2026-12-28 | Technical lead | answered | Devika, 2026-12-28: fix it first, separately, before OV-02 starts. Recorded in plan §21 (OQ-P4). |
| OQ-S4 | Who is the technical lead approving this spec? `spec_approver` is blank because no one was named. | Gate 2 cannot be recorded without one. | blocking | Agent / 2026-12-28 | Technical lead | answered | Devika, 2026-12-28: confirmed: Devika is the technical lead and spec approver (also the intent's product owner). |
| OQ-S6 | Plan T8 code review (plan §18 row 3): when the order-volume section fails for a newly chosen period (not a rejected one), `onPeriodShown` is not called, so the fulfilment section keeps the previous period's counts, undimmed, with no period shown. §6.2 defines only the rejected-period case. Options: (a) keep the last counts, as today, and say so in §6.2; (b) show "Fulfilment status is not available right now." while the order-volume section is unavailable; (c) keep the counts dimmed. Proposed: (b), so no figure is shown for a period the page no longer shows (constitution.md §2.2). (b) or (c) needs `OrderVolume` to report its failure: a change to the §6.2 contract. | §6.2 (the `OrderVolume`, `OverviewPage` and `FulfilmentStages` rows); BR5. | blocking | Agent / 2026-12-28 | Technical lead | answered | Devika, 2026-12-28: (a) keep the last counts, and write that into the spec. Applied to §6.2 (`OrderVolume` row); no code change. |
| OQ-S5 | The intent template says approval bumps the version to 1.0, but the intent was approved as v0.2. Should approved artifacts move to 1.0? | Version numbering only. | non-blocking: does not change the design | Agent / 2026-12-28 | Product owner | open | |

## 14. References

| Reference | Used for |
|---|---|
| [tasks/work/OV-02/intent.md](intent.md) v0.2 | Every requirement and decision. |
| [tasks/work/OV-01/spec.md](../OV-01/spec.md) | The period rules, error codes, UI states and test patterns this spec reuses. |
| constitution.md | Stack, thin routers, parameterised SQL, error shape, one API module per feature, aggregates only (§§2–3), open questions (§5). |
| CLAUDE.md | The `/api` router and feature slices. |
| docs/architecture.md | Request flow (§A4), identity (§A5), verification and the known `BR1` failure (§A8). |
| docs/domain.md | Statuses and dates (§4.1, §7). |
| `apps/api/app/modules/orders/service.py` | `validate_period`, `latest_order_date`, `resolve_periods`, `_day_after`, `count_by_day`. |
| `apps/api/app/modules/orders/router.py`, `schemas.py` | Router and response-model pattern. |
| `apps/web/src/features/orders/api.ts`, `OrderVolume.tsx`, `apps/web/src/pages/OverviewPage.tsx` | The frontend pattern and the integration point. |
| `data/olist.db` | Checked on 2026-12-28: stage counts for intent cases 2, 3 and 8 (8; 0/23/47/6,340/83; 5/618/1,114/96,470/1,234), timing and query plan. |
| WCAG 2.1 AA | Accessibility target (§10). |

## 15. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-28 | 0.1 | → draft | Agent | Created from intent OV-02 v0.2 (Gate 1 approved by Devika, 2026-12-28). |
| 2026-12-28 | 0.1 | draft → spec-review | Agent | Parts A–B filled in: one read-only endpoint, one new section, one optional prop on `OrderVolume`, no data changes. 8 open questions: 6 block Gate 2. Ready for Gate 2 review. |
| 2026-12-28 | 0.1 | spec-review → spec-approved | Devika | Status set, `spec_approver` set, Gate 2 checklist and "Approved" ticked; approver and date not written. 6 blocking questions were still open. |
| 2026-12-28 | 0.2 | spec-approved → spec-review | Agent | Recorded the answers to OQ-09, OQ-11, OQ-12, OQ-S1, OQ-S2 and OQ-S4, and applied OQ-S1 to §6.2 and OQ-12 to §9. |
| 2026-12-28 | 0.2 | spec-review → spec-approved | Devika | Gate 2 checklist ticked; "Approved", Devika, 2026-12-28, v0.2 written in the Gate 2 table. Saving from the editor replaced the v0.2 body with the v0.1 text, so the §13 answers and the §6.2 and §9 wording were lost. |
| 2026-12-28 | 0.3 | — (spec-approved) | Agent | Re-recorded the six answers in §13 (Part C; constitution.md §5.6). Parts A–B left as saved, being frozen after approval: the heading "Fulfilment status" (OQ-S1) and the visibility decision (OQ-12) are recorded in §13 and apply to §6.2 and §9. |
| 2026-12-28 | 0.4 | spec-approved → in-delivery | Agent | Plan `tasks/work/OV-02/plan.md` created (status `plan-review`) and linked. OQ-S3 carried to plan §21 as blocking Gate 3. |
| 2026-12-28 | 0.5 | — (in-delivery) | Agent | Recorded Devika's answer to OQ-S3 in §13. |
| 2026-12-28 | 0.6 | — (in-delivery) | Agent | Plan T7: built as designed through plan T6 (`GET /api/orders/stages`, `FulfilmentStages`, `onPeriodShown`); M2 signed off by Devika. Parts A–B unchanged. |
| 2026-12-28 | 0.7 | in-delivery → spec-review | Agent | Plan T8 code review finding 3 sent back here as OQ-S6 (blocking): the §6.2 behaviour when the order-volume section fails for a new period is undefined. Answering (b) or (c) changes §6.2 and needs re-approval at Gate 2 (rule 4). |
| 2026-12-28 | 0.8 | — (spec-review) | Agent | Recorded Devika's answer to OQ-S6 (option a) and wrote it into §6.2: when the order-volume section fails, the fulfilment section keeps the last counts. This documents the built behaviour; no code change. §6.2 is a contract section (rule 4), so Gate 2 needs re-confirming on v0.8, then the status goes back to `in-delivery`. |
| 2026-12-28 | 0.8 | spec-review → spec-approved | Devika | Status set to `spec-approved`. The Gate 2 row still reads v0.2; asked in session, Devika confirmed that her Gate 2 approval (Devika, 2026-12-28) covers v0.8. |
| 2026-12-28 | 0.9 | spec-approved → in-delivery | Agent | Restored to `in-delivery` (the plan exists and is linked). No content change. |
