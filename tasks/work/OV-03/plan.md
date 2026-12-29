---
plan_id: OV-03
title: View delivery performance
intent: tasks/work/OV-03/intent.md
spec: tasks/work/OV-03/spec.md
status: in-progress
version: 0.5
author: Agent
plan_approver: Devika
release_approver: Shruthy
created: 2026-12-28
last_updated: 2026-12-28
branch: feature/OV-03-delivery-performance
pr: null
current_task: T7
---

# View delivery performance — Implementation Plan

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Adapted to constitution.md and the sdd skill: paths under tasks/work/<id>/; the agent never commits, pushes or opens a PR (rules 2 and 7). -->

Before acting, check all three statuses: the intent must be `in-delivery`, the spec `spec-approved` or `in-delivery`, and the plan as below. If any does not match, stop and report.

| Plan status | What the agent may do |
|---|---|
| `draft` | Read the intent, spec, project docs and code. Run read-only baseline checks (§4). Fill in Parts A–B. Do not change code. |
| `plan-review` | Wait. Revise only when a reviewer asks, or to record an owner's answer to an open question (constitution.md §5.6). |
| `plan-approved` | Set status `in-progress`, set `branch:`, start at T1. |
| `in-progress` | Execute tasks in order. Verify each one, record evidence in Part C, update `current_task`, tick it off. |
| `blocked` / `on-hold` | Stop. Describe the blocker in §21. Resume only after a human resolves it. |
| `in-review` | Fix only review feedback. Re-record the affected evidence in §16. |
| `done` / `rejected` | No changes. |

1. **Never approve a gate.** Never set `plan-approved` or `done`. Never fill in an approver, a decision, `plan_approver` or `release_approver`.
2. **Stop at every gate.** After planning, set `plan-review`. After execution, set `in-review` and leave `pr: null`: the human commits, pushes and opens the pull request. In both cases, summarise and end the turn.
3. **Execute the approved plan, not a better idea.** Change only the files in §7. Log any deviation in §18 before making it.
4. **Escalation ladder.** Then stop working, in every case:
   - Scope, business rule or acceptance-criterion change → record it, set the intent to `intent-review`.
   - Contract change (spec §§4–8) → record it, set the spec to `spec-review`.
   - Task or file-list change → record it in §18, set this plan to `plan-review`.
   - Retry limit (§13) reached → record it in §21, set this plan to `blocked`.
5. **Verify before you tick.** A task is done only when its verification command gives the expected result. Never weaken, skip or delete a test to make it pass.
6. **Leave a resumable trail.** Keep `current_task` and §20 (Session handoff) current at the end of every session and task.
7. **Stay within the §13 guardrails.** No commit, push, force push, data deletion, publishing or deploying.
8. **Keep the change log** (§23) current on every status change and review round.

---

# Part A — Baseline

## 1. Source documents

| Document | Path | Version | Approved on | Approved by |
|---|---|---|---|---|
| Intent | [tasks/work/OV-03/intent.md](intent.md) | v0.3 approved; now v0.5 (§14 answers and links only) | 2026-12-28 | Devika (Gate 1 table) |
| Spec | [tasks/work/OV-03/spec.md](spec.md) | v0.2 approved; now v0.3 (`in-delivery`, change log only) | 2026-12-28 | Devika (Gate 2 table) |

**Project docs read**

- [x] constitution.md
- [x] CLAUDE.md
- [x] docs/architecture.md
- [x] docs/domain.md
- [x] docs/templates/plan_template.md
- [x] tasks/work/OV-02/plan.md (patterns, commands, and its open T7–T8)

## 2. Codebase reconnaissance

| Area | Finding (file:line) | Impact on plan |
|---|---|---|
| Period functions | `validate_period` (`apps/api/app/modules/orders/service.py:64`), `latest_order_date` (`:72`), `resolve_periods` (`:83`), `_day_after` (`:103`). | T2 reuses them unchanged (spec §7 steps 1–2, 4). |
| Cancelled statuses | `CANCELLED_STATUSES = ("canceled", "unavailable")` (`service.py:174`), used by `stage_counts` (`:196`). | T2 binds the same constant, so OV-03's Cancelled matches OV-02 BR8 (spec §7 step 3). |
| Service errors | `PeriodIncomplete`, `PeriodStartAfterEnd`, `OrderDataUnavailable` (`service.py:35-49`). | T2 raises them; T3 maps them as `/volume` and `/stages` do (`apps/api/app/modules/orders/router.py:14`, `:39`). |
| Schemas | `Period` (`apps/api/app/modules/orders/schemas.py:9`); `FulfilmentStages` (`:50`) is the pattern for a section response. | T1 adds `DeliveredFigures`, `OpenFigures`, `DeliveryPerformance`. |
| Router | `APIRouter(prefix="/orders")`, already included under `/api` in `apps/api/app/main.py`. | T3 adds `GET /delivery`; `main.py` untouched. |
| Data | `olist_orders.order_estimated_delivery_date` is set on every row, always `00:00:00`. Queries checked read-only on 2026-12-28 (spec §10): delivered 5,947/393 for 2018-08-01–28; open 4 overdue / 1,733 no outcome; `SUM` over no rows returns NULL. | Confirms spec §7, including the `COALESCE(…, 0)` in step 4. |
| Backend test fixture | `make_db` in `apps/api/tests/test_fulfilment_stages.py:25` inserts 7 columns (no estimated date). | T2 writes its own fixture in the new test file, adding `order_estimated_delivery_date`. OV-02's tests are not changed. |
| Frontend section pattern | `FulfilmentStages` (`apps/web/src/features/orders/FulfilmentStages.tsx`): a `shown` ref skips repeat requests (`:39`, `:48`), an `AbortController` per request (`:50`), unavailable state (`:79`), dimmed while loading (`:93`). | T5 copies the same structure for `DeliveryPerformance`. |
| Frontend API | `fetchFulfilmentStages` (`apps/web/src/features/orders/api.ts`) maps every failure to `"unavailable"` and rethrows aborts; `formatCount` gives `en-GB` separators. | T4 follows it and adds `formatRate`. |
| Styles | `.card` (`apps/web/src/styles/app.css:218`), `.stat` (`:241-256`), `.fulfilment*` (`:263-282`), `.notice--error` (`:328`). | T5 reuses them and adds `.delivery*` styles. |
| OV-02 web tests | `routedFetch` (`apps/web/tests/fulfilment-stages.test.tsx:342-361`) answers every URL other than `/api/orders/volume` with a fulfilment-stages body; the BR3 test (`:403-413`) expects exactly 2 `section` elements on the overview. | Once T6 adds the delivery section, BR3 fails, and the delivery section receives a wrong body. Changing these OV-02 tests needs approval (§21 OQ-P2). |
| OV-01 / smoke tests | `BR1` (`apps/web/tests/order-volume.test.tsx:490-502`) is scoped to the order-volume section; it and the AC-8 smoke test (`apps/web/tests/smoke.test.tsx:8-10`) render `App`, and extra `fetch` calls get `undefined` or a real failure. | The delivery section shows its unavailable state there; both tests keep passing unchanged (A5). |
| CLAUDE.md | "Working endpoints" lists only `/api/health` and `/api/dataset` (`CLAUDE.md:7`). OV-02's T7, which adds `/api/orders/stages`, is not done. | T7 adds `/api/orders/delivery`; overlap with OV-02 T7 is §21 OQ-P4. |
| Branch | On `feature/OV-02-fulfilment-status` at `1c3e819`. Working tree clean except `tasks/work/OV-03/`. OV-02's plan is `in-progress` at T7, paused for its M2 check. | OV-03 branches from the OV-02 branch (spec OQ-S4); when is §21 OQ-P3. |

## 3. Assumptions

| ID | Assumption | Confirmed at Gate 3 |
|---|---|---|
| A1 | Work happens on a new branch `feature/OV-03-delivery-performance`, created from the tip of `feature/OV-02-fulfilment-status` (spec OQ-S4), only once the OV-02 plan is `in-review` (§21 OQ-P3). | ☐ |
| A2 | Nothing is committed, pushed or opened as a pull request by the agent. Every change stays uncommitted (sdd skill rule 5); §14's commit column reads "—" and §17 lists the files per task. | ☐ |
| A3 | Commands run with `apps/api/.venv` instead of `uv`, which is not installed. | ☐ |
| A4 | `data/olist.db` stays as checked on 2026-12-28 (99,441 orders, latest 2018-10-17), so intent §13 cases 3–5 give the stated figures. | ☐ |
| A5 | OV-01's `BR1` and the AC-8 smoke test are not changed. With OV-03 they also mount the delivery section, which shows its unavailable state there. | ☐ |
| A6 | `fetchDeliveryPerformance` treats a 200 body without `delivered` and `open` objects as unavailable, so a wrong body never renders as figures (constitution.md §2.2; spec §6.2 Error state). | ☐ |

## 4. Pre-flight baseline

Run on 2026-12-28, before any change, from the repository root.

| Check | Command | Result before changes |
|---|---|---|
| Working tree / branch | `git status --short`; `git branch --show-current` | Clean except `?? tasks/work/OV-03/`. On `feature/OV-02-fulfilment-status` at `1c3e819`. |
| Install | `cd apps/api && .venv/Scripts/python.exe -m pip check` | "No broken requirements found." Python 3.12.10, Node v26.15.0. `uv` not installed (A3). |
| Lint | — | N/A — no linter is configured (constitution.md §4.4) |
| Tests (API) | `cd apps/api && .venv/Scripts/python.exe -m pytest -q` | 105 passed / 0 failed |
| Tests (web) | `npm run test:web` | 56 passed / 0 failed (3 files) |
| Typecheck | `npm run typecheck` | exit 0 |
| Build | `npm run build:web` | Success: JS 227.05 kB (gzip 71.14 kB), CSS 7.02 kB |
| Endpoint | `GET /api/orders/delivery` (TestClient) | 404: does not exist |
| Re-run at T1 start | Same commands, on `feature/OV-03-delivery-performance` at `21df7e5` | API 105 passed / 0 failed; web 58 passed / 0 failed (OV-02's review fixes added 2 tests); typecheck exit 0; build success (JS 227.04 kB). This replaces 56 as the web baseline for T6 and §16.2. |

---

# Part B — Plan

## 5. Approach summary

As in OV-02, the backend comes first, from the inside out: T1 the response models, T2 the delivered and open counts in the service against small temporary databases, T3 the endpoint and its error mapping. The frontend follows: T4 the request function, T5 the section on its own, T6 the page wiring (and the agreed OV-02 test adjustment). The page is wired last, so each piece passes its own tests before the overview mounts it. Docs (T7) and the full checks with the intent's evaluation cases and review (T8) come last.

## 6. Milestones and checkpoints

| Milestone | Tasks | Exit criteria (all green) | Pause for human? |
|---|---|---|---|
| M1 — Backend endpoint | T1–T3 | API tests 0 failed (105 baseline + new); `GET /api/orders/delivery` on `data/olist.db` gives intent case 3 | No |
| M2 — Overview UI | T4–T6 | `npm run test:web` → 0 failed; `npm run typecheck` → exit 0; `npm run build:web` → success | Yes: a human looks at the running overview |
| M3 — Docs and release checks | T7–T8 | Every §16.2 check matches or beats §4; all eight intent §13 cases pass; code and security review done | Yes: Gate 4 |

## 7. Files to change

| File | Change | Purpose | Tasks |
|---|---|---|---|
| `apps/api/app/modules/orders/schemas.py` | modify | `DeliveredFigures`, `OpenFigures`, `DeliveryPerformance` (spec §6.1) | T1 |
| `apps/api/app/modules/orders/service.py` | modify | `NO_OUTCOME_AFTER_DAYS`, two fixed SQL statements, `delivery_performance` (spec §7); existing functions unchanged | T2 |
| `apps/api/app/modules/orders/router.py` | modify | `GET /delivery` and error mapping; `/volume`, `/stages` unchanged | T3 |
| `apps/api/tests/test_delivery_performance.py` | new | Service and API tests (§9) | T2, T3 |
| `apps/web/src/features/orders/api.ts` | modify | Types, `DeliveryPerformanceError`, `fetchDeliveryPerformance`, `formatRate`; existing exports unchanged | T4 |
| `apps/web/src/features/orders/DeliveryPerformance.tsx` | new | The delivery section (spec §6.2) | T5 |
| `apps/web/src/styles/app.css` | modify | `.delivery*` group and note styles | T5 |
| `apps/web/src/pages/OverviewPage.tsx` | modify | Render `DeliveryPerformance period={period}` after `FulfilmentStages` | T6 |
| `apps/web/tests/delivery-performance.test.tsx` | new | UI tests (§9) | T4, T5, T6 |
| `apps/web/tests/fulfilment-stages.test.tsx` | modify (§21 OQ-P2, approved) | BR3: check the order of the first two sections, not their exact number; `routedFetch`: answer `/api/orders/delivery` with 404 | T6 |
| `CLAUDE.md` | modify | Add `GET /api/orders/delivery` to the working endpoints (§21 OQ-P4) | T7 |
| `tasks/work/OV-03/plan.md` | modify | Part C evidence, `current_task`, handoff, change log | T1–T8 |
| `tasks/work/OV-03/spec.md`, `intent.md` | modify | Change log entries | T7 |
| `tasks/work/OV-02/plan.md` | modify (§21 OQ-P2, approved) | §18 row recording the change to its BR3 test | T6 |

No dependency is added.

## 8. Task breakdown

All commands run in Git Bash. `apps/api` commands run from `apps/api`; all others from the repository root.

| # | Task | Spec/intent refs | Files | Depends on | Verification command + expected result | Done |
|---|---|---|---|---|---|---|
| T1 | Add `DeliveredFigures` (`on_time`, `late`: int; `on_time_rate`: float \| None), `OpenFigures` (`reference_date`: date; `overdue`, `no_outcome`, `no_outcome_after_days`: int) and `DeliveryPerformance` (`period: Period`, `is_default_period`, `latest_order_date`, `delivered`, `open`). | spec §6.1 | `schemas.py` | — | `.venv/Scripts/python.exe -c "from app.modules.orders.schemas import DeliveryPerformance as D; print(sorted(D.model_fields))"` → `['delivered', 'is_default_period', 'latest_order_date', 'open', 'period']` | ☑ |
| T2 | Write the service tests first (§9), then add `NO_OUTCOME_AFTER_DAYS = 45` and `delivery_performance(db, start, end)` per spec §7 steps 1–6. Every value bound, including statuses, the reference day and 45; sums wrapped in `COALESCE(…, 0)`; the rate unrounded, `None` when nothing was delivered. An order with no recorded promised date (NULL or '') is in no figure (§21 OQ-S2). | spec §7, §13 OQ-S2; S1–S4; BR13–BR20; AC-21–AC-23, AC-25–AC-28 | `service.py`, `test_delivery_performance.py` | T1 | `.venv/Scripts/python.exe -m pytest tests/test_delivery_performance.py -q -k service` → all pass, 0 failed (at least 15 tests); `tests/test_order_volume.py tests/test_fulfilment_stages.py` → unchanged, all pass | ☑ |
| T3 | Write the API tests first, then add `GET /delivery` with optional `start`/`end`, `get_db` and `response_model=DeliveryPerformance`; map errors as `/stages` does. | spec §4, §6.1, §8; BR11 | `router.py`, `test_delivery_performance.py` | T2 | `.venv/Scripts/python.exe -m pytest -q` → 0 failed (105 + new); `.venv/Scripts/python.exe -c "from fastapi.testclient import TestClient; from app.main import app; b = TestClient(app).get('/api/orders/delivery').json(); print(b['period'], b['delivered'], b['open'])"` → `{'start': '2018-09-20', 'end': '2018-10-17', 'days': 28} {'on_time': 0, 'late': 0, 'on_time_rate': None} {'reference_date': '2018-10-17', 'overdue': 4, 'no_outcome': 1733, 'no_outcome_after_days': 45}` | ☑ |
| T4 | Write the tests first, then add to `api.ts`: the `DeliveryPerformance` types, `DeliveryPerformanceError` (kind `"unavailable"`), `fetchDeliveryPerformance(period?, signal?)` calling the relative `/api/orders/delivery` (any non-2xx, network, JSON or shape failure → `"unavailable"`, A6; abort rethrown), and `formatRate(rate)` → whole percentage, half away from zero (`93.80…` → "94%"). | spec §6.1, §6.2, §8; BR16; AC-22, AC-29 | `api.ts`, `delivery-performance.test.tsx` | T3 | `npm run test:web -- tests/delivery-performance.test.tsx -t "api"` → all pass; `npm run typecheck` → exit 0 | ☑ |
| T5 | Write the tests first, then add `DeliveryPerformance({ period })` and its styles: request rules as `FulfilmentStages`; loading (`aria-busy`, dimmed); error: only "Delivery performance is not available right now." with `role="alert"`; success: heading "Delivery performance", group "Delivered orders" (`dl`: "On time", "Late", "On-time rate" or "No deliveries yet"), a separate group "Open orders" (`dl`: "Overdue", "No outcome recorded") with the two notes; no interactive elements. | spec §6.2, §10; S1–S4; AC-21, AC-22, AC-24–AC-27, AC-29 | `DeliveryPerformance.tsx`, `app.css`, `delivery-performance.test.tsx` | T4 | `npm run test:web -- tests/delivery-performance.test.tsx -t "section"` → all pass; `npm run typecheck` → exit 0 | ☑ |
| T6 | Write the integration tests first, then render `DeliveryPerformance period={period}` after `FulfilmentStages` in `OverviewPage`. Change OV-02's BR3 test to check that the first two sections are order volume then fulfilment (not their number), and make its `routedFetch` answer unknown paths with 404 (§21 OQ-P2); record it in the OV-02 plan §18. | spec §4, §6.2; BR11; AC-25, AC-30 | `OverviewPage.tsx`, `delivery-performance.test.tsx`, `fulfilment-stages.test.tsx`, OV-02 `plan.md` | T5 | `npm run test:web` → 0 failed (56 baseline + new); `npm run typecheck` → exit 0; `npm run build:web` → success | ☑ |
| T7 | Update the project docs listed in §19. | §19 | `CLAUDE.md`, `intent.md`, `spec.md`, `plan.md` | T6; §21 OQ-P4 answered | `grep -n "GET /api/orders/delivery" CLAUDE.md` → one match; §19 boxes ticked | ☐ |
| T8 | Run the full quality gates and the intent evaluation cases, check the running app by hand, read the full diff, and run the `code-review` and `security-review` skills (new SQL). | §16; intent §13; constitution.md §4.4–4.5 | — | T7 | All §16.2 checks match or beat §4; all intent §13 cases pass; review findings fixed or routed back (§18) | ☐ |

**T2 detail**

| Field | Value |
|---|---|
| Goal | Every non-cancelled order counts in at most one figure; the delivered figures follow the period, the open figures never do. |
| Steps | 1. In the new test file, a fixture building `olist_orders` from `TABLE_DEFS` with status, purchase, delivery and estimated dates. 2. The service tests in §9 (`test_service_` + ID). 3. `delivery_performance`, reusing the period functions and `CANCELLED_STATUSES`. 4. Run the three test files. |
| Done when | The T2 commands give their expected results. |
| Rollback | Revert `service.py` and delete `test_delivery_performance.py`. |

**T8 detail**

| Field | Value |
|---|---|
| Goal | Evidence for Gate 4. |
| Steps | 1. Every §16.2 check, compared with §4. <br>2. Intent §13 cases: 1, 2 and 6 by the fixture tests; 3 by the T3 command (default period); 4 by `?start=2018-08-01&end=2018-08-28` → 5,947 / 393, rate 93.80… ("94%"), open as case 3; 5 by `?start=2016-09-04&end=2018-10-17` → 89,936 / 6,534 ("93%"); 7 by the unavailable tests; 8 by the full suites. Also: on_time + late = OV-02 `delivered` for cases 4 and 5 (spec §12). <br>3. Run the app (`uvicorn` + `npm run dev:web`): default period, change the period and see delivered figures follow while open figures stay, click a figure and see nothing happen; stop both servers. <br>4. `git diff` and `git status`: unrelated changes, secrets, debug code, unbound SQL. <br>5. `code-review` and `security-review` on the uncommitted diff; each finding recorded with the stage it went back to. |
| Done when | §16.1–§16.3 filled in with actual results; every row passes; every finding resolved or routed back. |
| Rollback | N/A — no code changes, except fixes for review findings, each logged in §14. |

## 9. Test plan (Acceptance-to-evidence map)

Pytest names start with `test_` plus the ID, with an `"AC-<n>: "` or `"BR<n>: "` docstring. Vitest names start with the ID. API tests: `apps/api/tests/test_delivery_performance.py`; web tests: `apps/web/tests/delivery-performance.test.tsx`.

| AC/rule | Test file | Test name | Level | Task | Fixtures |
|---|---|---|---|---|---|
| AC-21 | API | `test_service_ac21_returns_on_time_late_and_overdue` — "AC-21: the three figures for a period" | integration | T2 | Temporary DB (case 1 and 2 orders) |
| AC-21 | web | "AC-21 section: shows On time, Late and Overdue with their counts" | UI | T5 | Stubbed `fetch`: case 4 body |
| AC-22 | API | `test_service_ac22_rate_from_delivered_only` — "AC-22: open and cancelled orders do not change the rate" | integration | T2 | Delivered, open and canceled orders |
| AC-22 | web | "AC-22 api: formatRate rounds half away from zero" (`66.666…` → "67%", `93.80…` → "94%", `92.5` → "93%"); "AC-22 section: shows the rate as a whole percentage" | unit / UI | T4, T5 | — |
| AC-23 | API | `test_service_ac23_delivered_on_promised_day_is_on_time` — "AC-23: same day, also late in the day (time ignored)" | integration | T2 | Delivery `YYYY-MM-DD 23:59:59` on the promised day |
| AC-24 | web | "AC-24 section: the open group is a separate box with its own heading; every figure is a text name and value" | UI | T5 | Case 4 body |
| AC-25 | API | `test_service_ac25_open_figures_ignore_period` — "AC-25: the same open figures for three periods, including one with no orders; an order placed outside the period counts" | integration | T2 | Case 2 orders |
| AC-25 | web | "AC-25 section: the statement that overdue ignores the period is shown"; "AC-25 overview: changing the period keeps the open figures" | UI | T5, T6 | Routed `fetch` |
| AC-26 | API | `test_service_ac26_rate_none_when_nothing_delivered` — "AC-26: on_time 0, late 0, rate None" | integration | T2 | Period with open and canceled orders only |
| AC-26 | web | "AC-26 section: 'No deliveries yet', never 0%" | UI | T5 | Body with `on_time_rate: null` |
| AC-27 | API | `test_service_ac27_more_than_45_days_is_no_outcome` | integration | T2 | Open order 60 days past |
| AC-27 | web | "AC-27 section: 'No outcome recorded' with its explanation, not added to Overdue" | UI | T5 | Case 4 body |
| AC-28 | API | `test_service_ac28_boundary_45_overdue_46_no_outcome`; also 0 days → neither, 1 day → overdue | integration | T2 | Open orders 0, 1, 45, 46 days past the reference day |
| AC-29 | API | `test_api_unavailable_when_database_missing`, `…_table_missing`, `…_no_orders` | integration | T3 | Missing path; DB without `olist_orders`; empty table |
| AC-29 | web | "AC-29 api: non-2xx, network, JSON and wrong-shape bodies map to unavailable; abort is rethrown"; "AC-29 section: only the unavailable message, no figures" | unit / UI | T4, T5 | Stubbed `fetch` |
| AC-30 | existing suites | `test_order_volume.py`, `test_fulfilment_stages.py`, `test_smoke.py`, `order-volume.test.tsx`, `fulfilment-stages.test.tsx` (BR3 changed as approved in §21 OQ-P2), `smoke.test.tsx` | integration / UI | T2, T3, T6, T8 | Existing |
| BR11 | web | "BR11 overview: the delivery section is shown below the fulfilment section" | UI | T6 | Routed `fetch` |
| BR13 | API | `test_service_br13_cancelled_and_status_conflicts` — "BR13: canceled with a delivery date and unavailable are in no figure; 'delivered' without a delivery date is open; '' is missing" | integration | T2 | Conflicting orders |
| BR13 | API | `test_service_br13_delivered_matches_fulfilment_delivered_stage` — "on_time + late = stage_counts delivered, for several periods" | integration | T2 | Same DB |
| BR16 | API | `test_service_br16_rate_unrounded` — "2 on time of 3 → 66.666…" | integration | T2 | Case 1 orders |
| BR19 | API | `test_service_br19_delivered_by_purchase_date` — "an order placed before the period and delivered in it is not counted" | integration | T2 | Purchase/delivery across the boundary |
| BR20 | API | covered by AC-28 (0 days → in no figure) | integration | T2 | — |
| spec §7 step 1, §8 | API | `test_api_start_after_end_is_rejected`, `test_api_period_incomplete_is_rejected`, `test_api_invalid_date_is_rejected` | integration | T3 | Temporary DB |
| spec §6.1 | API | `test_api_default_period_shape`, `test_api_explicit_period`, `test_api_reference_date_is_latest_order_date` | integration | T3 | Temporary DB |
| spec §6.2 | web | "section: loading marks busy and keeps the last figures"; "section: an older answer never replaces a newer one"; "section: the same period sends no new request"; "section: figures are plain text, nothing focusable" | UI | T5 | Pending and ordered promises |
| §21 OQ-S2 | API | `test_service_oqs2_no_promised_date` — "an open and a delivered order with a NULL or '' promised date are in no figure" | integration | T2 | Orders with NULL and '' estimated date |
| Intent §13 cases 3–5 | manual (TestClient on `data/olist.db`) | T3 command and T8 step 2 | manual | T3, T8 | `data/olist.db` (A4) |

**Regression:** the 105 API tests and 56 web tests must still pass, unchanged except the OV-02 BR3 test and `routedFetch`, changed as approved in §21 OQ-P2. T6 and T8 rerun everything with typecheck and build and compare with §4.

## 10. Environment and commands

| Purpose | Command | Run from |
|---|---|---|
| Install | Nothing to install (§4). `uv` is not available (A3). | — |
| Run | `.venv/Scripts/python.exe -m uvicorn app.main:app --reload` (port 8000); `npm run dev:web` | `apps/api`; repository root |
| Single test | `.venv/Scripts/python.exe -m pytest tests/test_delivery_performance.py -q -k ac28`; `npm run test:web -- tests/delivery-performance.test.tsx -t "AC-26"` | `apps/api`; repository root |
| Full tests | `.venv/Scripts/python.exe -m pytest -q`; `npm run test:web`; `npm run typecheck` | `apps/api`; repository root |
| Lint | N/A — no linter is configured | — |
| Build | `npm run build:web` | repository root |
| Reset data | `.venv/Scripts/python.exe -m app.db.importer` (only with a human's go-ahead, §13) | `apps/api` |

## 11. Rollout and rollback

| Aspect | Approach |
|---|---|
| Branch/PR strategy | `feature/OV-03-delivery-performance` from the tip of `feature/OV-02-fulfilment-status` (A1, §21 OQ-P3). All changes stay uncommitted (A2); the human commits, pushes and opens the pull request, merged after OV-02. |
| Feature flag | None — a new, read-only section. |
| Data migration order | None — no stored data changes (spec §5). |
| Rollback steps | Before commit: `git restore` the modified §7 files and delete the new ones (`test_delivery_performance.py`, `DeliveryPerformance.tsx`, `delivery-performance.test.tsx`). After commit: `git revert`. `data/olist.db` is never written. |
| Local data reset impact | None. |

## 12. Delivery risks

| Risk | Likelihood | Impact | Mitigation / early warning |
|---|---|---|---|
| OV-02's BR3 test and `routedFetch` break once the delivery section is mounted (§2). | High | Medium | Changed in T6 as approved (§21 OQ-P2); A6 keeps a wrong body from rendering. |
| OV-02's own T7–T8 or review fixes change shared files (`service.py`, `OverviewPage.tsx`, `CLAUDE.md`) after OV-03 has branched. | Medium | Medium | §21 OQ-P3 and OQ-P4; rebase on the OV-02 tip before T1 if it moved. |
| `data/olist.db` changes before T8. | Low | Medium | §13 forbids rebuilding it; T8 checks 99,441 orders first. |
| The open-orders scan slows if the data grows. | Low | Low | 45 ms today (spec §10); an index is a later spec decision. |

## 13. Agent execution guardrails

| Guardrail | Rule | Example value |
|---|---|---|
| Allowed commands | The commands in §10; read-only `git` commands (`status`, `diff`, `log`, `show`); `git switch -c feature/OV-03-delivery-performance` once, at the start of T1. | Commands listed in §10; read-only version-control commands. |
| Forbidden actions | `git add`, `git commit`, `git push`, `gh pr create`, or any other git write except the branch creation; rebuilding or editing `data/olist.db` or `data/raw/`; editing `.env`; calling the OpenAI API; publishing; deploying; editing files outside §7. | Force push; deleting data; publishing packages; deploying; editing files outside §7. |
| May add dependencies? | No. | No, unless listed in §7 and approved at Gate 3. |
| Commit policy | None: the agent never commits (A2). §17 records the files changed per task. | One commit per task, message prefixed with the task ID. |
| Retry limit before blocked | 3 failed attempts at the same verification command; then record it in §21 and set `blocked`. | 3 failed attempts at the same verification. |
| Subagents/parallelism | None; tasks run sequentially in §8 order. | None; tasks run sequentially. |
| Human checkpoints | The end of M2 (a look at the running overview), Gate 4, and every escalation in rule 4. | Every milestone marked "Pause for human" in §6, and every gate. |

---

## GATE 3 — Plan approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status plan-approved. -->

**Approver checklist**

- [x] Every spec requirement is covered by a task (§8), and every intent AC has a test (§9).
- [x] Tasks are small and ordered, each with a concrete verification command (§8).
- [x] The file list is complete, with nothing out of scope (§7).
- [x] Every assumption is confirmed (§3).
- [x] The baseline is recorded (§4).
- [x] Guardrails and checkpoints are acceptable (§§6, 13).
- [x] Rollback and risks are acceptable (§§11–12).
- [x] No blocking open question in §21 is still open.

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☑  Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-28 | v0.1 |

On approval the human sets status: `plan-approved`.

---

# Part C — Execution and verification

## 14. Progress log

| Date/time | Task | Outcome | Result | Commit |
|---|---|---|---|---|
| 2026-12-28 | T1 | `DeliveredFigures`, `OpenFigures`, `DeliveryPerformance` added to `schemas.py`. Verification printed `['delivered', 'is_default_period', 'latest_order_date', 'open', 'period']`. | ☑ Pass ☐ Fail | — |
| 2026-12-28 | T2 | Tests written first: `test_delivery_performance.py -k service` → 23 failed (no `delivery_performance`). Then `NO_OUTCOME_AFTER_DAYS`, `_DELIVERED_SQL`, `_OPEN_SQL` and `delivery_performance` added; existing functions unchanged; a recorded promised date is required in both queries (OQ-S2). → 23 passed; `test_order_volume.py` + `test_fulfilment_stages.py` → 83 passed (unchanged). | ☑ Pass ☐ Fail | — |
| 2026-12-28 | T3 | API tests written first: `-k api` → 10 failed (no route). Then `GET /delivery` added. Full API run → 138 passed / 0 failed (105 baseline + 33 new). Live `data/olist.db`: `{'start': '2018-09-20', 'end': '2018-10-17', 'days': 28} {'on_time': 0, 'late': 0, 'on_time_rate': None} {'reference_date': '2018-10-17', 'overdue': 4, 'no_outcome': 1733, 'no_outcome_after_days': 45}` — as expected. | ☑ Pass ☐ Fail | — |
| 2026-12-28 | T4 | Tests written first: `npm run test:web -- tests/delivery-performance.test.tsx -t "api"` → 8 failed (no exports). Then the types, `DeliveryPerformanceError`, `fetchDeliveryPerformance` (non-2xx, network, JSON and wrong-shape bodies → `unavailable`, A6; abort rethrown) and `formatRate` added to `api.ts`; existing exports unchanged. → 8 passed; `npm run typecheck` → exit 0. | ☑ Pass ☐ Fail | — |
| 2026-12-28 | T5 | `DeliveryPerformance.tsx` drafted first, then the section tests written; to show them failing, the component file was moved aside: `-t "section"` → failed to resolve the import (no tests ran). With the file back → 18 passed / 8 skipped. `.delivery*` styles added to `app.css` (theme tokens only). `npm run typecheck` → exit 0. Groups are `div role="group"` with an `h4`, so the overview still has one `section` per feature. | ☑ Pass ☐ Fail | — |
| 2026-12-28 | T6 | Overview tests written first: `-t "overview"` → 3 failed. `OverviewPage` renders `DeliveryPerformance period={period}` after `FulfilmentStages` → 29 passed in the OV-03 file; full run then failed only OV-02's BR3 (`expected 3 to have length 2`), as §2 predicted. OV-02 plan §18 row 5 recorded, then the approved change made (§21 OQ-P2). `npm run test:web` → 4 files, 87 passed / 0 failed (58 baseline + 29 new); `npm run typecheck` → exit 0; `npm run build:web` → success (JS 230.32 kB, CSS 7.71 kB). Live through the Vite proxy (port 5174, API restarted because its reload had stalled): default → on_time 0, late 0, rate null, overdue 4, no_outcome 1,733; 2018-08-01–28 → 5,947 / 393 / 93.80126182965299, the spec §6.1 example. | ☑ Pass ☐ Fail | — |

## 15. Milestone sign-offs

| Milestone | Exit criteria met | Evidence | Signed off by | Date |
|---|---|---|---|---|
| M1 | ☑ | §14 rows T1–T3: API 138 passed / 0 failed; intent case 3 on `data/olist.db` | agent: exit criteria met | 2026-12-28 |
| M2 | ☐ | §14 rows T4–T6: web 87 passed / 0 failed, typecheck 0, build success | agent: exit criteria met; waiting for a human to look at the running overview | |
| M3 | ☐ | | | |

## 16. Verification evidence

### 16.1 Acceptance criteria results

| AC | Test (from §9) | Result | Evidence |
|---|---|---|---|
| AC-21 | §9 AC-21 rows | ☐ Pass ☐ Fail | |
| AC-22 | §9 AC-22 rows | ☐ Pass ☐ Fail | |
| AC-23 | §9 AC-23 row | ☐ Pass ☐ Fail | |
| AC-24 | §9 AC-24 row | ☐ Pass ☐ Fail | |
| AC-25 | §9 AC-25 rows | ☐ Pass ☐ Fail | |
| AC-26 | §9 AC-26 rows | ☐ Pass ☐ Fail | |
| AC-27 | §9 AC-27 rows | ☐ Pass ☐ Fail | |
| AC-28 | §9 AC-28 row | ☐ Pass ☐ Fail | |
| AC-29 | §9 AC-29 rows | ☐ Pass ☐ Fail | |
| AC-30 | §9 AC-30 row | ☐ Pass ☐ Fail | |

### 16.2 Final quality gates

| Check | Command | Before (§4) | After | Regression? |
|---|---|---|---|---|
| Lint | — | N/A | N/A | — |
| Tests (API) | `.venv/Scripts/python.exe -m pytest -q` | 105 passed / 0 failed | | |
| Tests (web) | `npm run test:web` | 56 passed / 0 failed | | |
| Typecheck | `npm run typecheck` | exit 0 | | |
| Build | `npm run build:web` | success | | |
| Manual check of the running app | §10 Run | N/A | | |

### 16.3 Intent test evaluation cases

| Case (intent §13) | Ideal output | Actual output | Result |
|---|---|---|---|
| 1 | On time 2, late 1, rate 67% | | ☐ Pass ☐ Fail |
| 2 | Overdue 2 in both periods, no outcome 1, period statement shown | | ☐ Pass ☐ Fail |
| 3 | Default period: 0 / 0, "No deliveries yet"; overdue 4; no outcome 1,733 | | ☐ Pass ☐ Fail |
| 4 | 2018-08-01–28: 5,947 / 393, 94%; open as case 3 | | ☐ Pass ☐ Fail |
| 5 | All data: 89,936 / 6,534, 93% | | ☐ Pass ☐ Fail |
| 6 | "No deliveries yet"; overdue still shown | | ☐ Pass ☐ Fail |
| 7 | The unavailable message, no figures | | ☐ Pass ☐ Fail |
| 8 | OV-01, OV-02, health and dataset unchanged | | ☐ Pass ☐ Fail |

## 17. Files actually changed

| File | Change | In §7? | Deviation (§18 #) |
|---|---|---|---|
| `apps/api/app/modules/orders/schemas.py` | modify (T1) | Yes | — |
| `apps/api/app/modules/orders/service.py` | modify (T2) | Yes | — |
| `apps/api/app/modules/orders/router.py` | modify (T3) | Yes | — |
| `apps/api/tests/test_delivery_performance.py` | new (T2, T3) | Yes | — |
| `apps/web/src/features/orders/api.ts` | modify (T4) | Yes | — |
| `apps/web/src/features/orders/DeliveryPerformance.tsx` | new (T5) | Yes | — |
| `apps/web/src/styles/app.css` | modify (T5) | Yes | — |
| `apps/web/src/pages/OverviewPage.tsx` | modify (T6) | Yes | — |
| `apps/web/tests/delivery-performance.test.tsx` | new (T4–T6) | Yes | — |
| `apps/web/tests/fulfilment-stages.test.tsx` | modify (T6, §21 OQ-P2) | Yes | — |
| `tasks/work/OV-02/plan.md` | modify (T6, §21 OQ-P2) | Yes | — |

## 18. Deviations

| # | Date | Deviation | Type | Reason | Approved by |
|---|---|---|---|---|---|
| — | — | None yet | — | — | — |

Review findings are recorded here too, with the stage each went back to: diff, plan, spec or intent (constitution.md §4.5).

## 19. Documentation impact

- [ ] CLAUDE.md: add `GET /api/orders/delivery` to "Working endpoints" (§21 OQ-P4).
- [ ] docs/architecture.md: as decided in §21 OQ-P4.
- [ ] docs/domain.md: as decided in §21 OQ-P4.
- [ ] Intent change log (intent §16): entry added.
- [ ] Spec change log (spec §15): entry added.

## 20. Session handoff

| Field | Value |
|---|---|
| Last completed task | None (plan in review) |
| Next task | T1, after Gate 3 and once the OV-02 plan is `in-review` (§21 OQ-P3) |
| Working tree state | Uncommitted: `tasks/work/OV-03/` (intent, spec, plan) on `feature/OV-02-fulfilment-status` |
| Failing checks | None |
| Notes | OV-02 is paused at its M2 check (its plan §6); see §21 OQ-P3. |

---

## GATE 4 — Release approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status done. -->

**Approver checklist**

- [ ] Every task in §8 is ticked, with evidence in §14 and §16.
- [ ] All acceptance criteria (§16.1) and intent evaluation cases (§16.3) pass.
- [ ] Tests, typecheck and build show no regression from §4 (there is no CI yet).
- [ ] Files changed match §7, or every deviation in §18 is approved (§17).
- [ ] Documentation is updated (§19).
- [ ] Code review is complete, with each finding resolved or routed back (§18).

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☐ Approved ☐ Changes requested ☐ Rejected | | | |

On approval the human sets status: `done` here, on the linked spec and on the linked intent.

---

# Part D — Tracking

## 21. Blockers and open questions

Columns follow constitution.md §5. "Blocking" means it blocks Gate 3.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-S2 (spec) | What happens to an order with no promised date (NULL or '')? Options: in no figure; "No outcome recorded" when open and in neither on time nor late when delivered; or the data is treated as unavailable. No loaded order lacks one. | T2's behaviour and its `oqs2` test (§9). Answered in spec §13. | blocking | Agent / 2026-12-28 | Technical lead | answered | Devika, 2026-12-28: in no figure. Recorded in spec §13. → T2, §9. |
| OQ-P1 | Who are the plan approver (Gate 3) and the release approver (Gate 4)? Both are blank because no one was named in this run. (For OV-02: Devika and Shruthy.) | Gates 3 and 4 cannot be recorded without them. | blocking | Agent / 2026-12-28 | Technical reviewer | answered | Devika, 2026-12-28: plan approver Devika; release approver Shruthy (set in the front matter by Devika). |
| OQ-P2 | OV-02's web tests break once the delivery section is on the overview (§2): BR3 expects exactly 2 sections, and `routedFetch` answers `/api/orders/delivery` with a stages body. Proposed: change BR3 to check that the first two sections are order volume then fulfilment (not their count), and make `routedFetch` answer unknown paths with 404; record it in the OV-02 plan §18, as the `BR1` fix was in OV-01. Changing another feature's tests needs approval (constitution.md §4.3.4). | T6 cannot pass the full web run without it. | blocking | Agent / 2026-12-28 | Technical reviewer | answered | Devika, 2026-12-28: yes, change them as proposed, recorded in the OV-02 plan §18. → §7, T6, §9. |
| OQ-P3 | OV-02 is still `in-progress` (paused at M2; T7–T8, its review and Gate 4 to come). Should OV-03's T1 wait until OV-02 reaches `in-review` (its code reviewed and settled), or start now from the current OV-02 tip? Proposed: wait until OV-02 is `in-review`, then branch from its tip. | Where and when the OV-03 branch starts (A1); the rebase risk in §12. | blocking | Agent / 2026-12-28 | Technical reviewer | answered | Devika, 2026-12-28: wait for OV-02. T1 starts only once the OV-02 plan is `in-review`; then branch from its tip. → A1, §20. |
| OQ-P4 | Docs: OV-02's T7 adds `/api/orders/stages` to CLAUDE.md. Should OV-03's T7 add only `/api/orders/delivery`, and should it also update `docs/architecture.md` (which lists the API's paths) and `docs/domain.md` (§9 lists features not built)? Proposed: CLAUDE.md only, as OV-02 does. | §19 and T7. | non-blocking: docs only; needed before Gate 4 | Agent / 2026-12-28 | Technical reviewer | open | |

## 22. References

| Reference | Used for |
|---|---|
| [intent.md](intent.md), [spec.md](spec.md) | Requirements, rules, contracts and decisions. |
| constitution.md | Stack, SQL, error shape, workflow, completion checks, open questions. |
| `.claude/skills/sdd/SKILL.md` | No commits or pushes; review steps; end-of-turn report. |
| CLAUDE.md | Commands and the `/api` router. |
| docs/architecture.md | Request flow (§A4) and verification commands (§A8). |
| [tasks/work/OV-02/plan.md](../OV-02/plan.md) | Task, test and command patterns; OV-02's remaining work. |
| `apps/api/app/modules/orders/`, `apps/web/src/features/orders/`, `apps/web/src/pages/OverviewPage.tsx` | The code that OV-03 extends (§2). |
| `apps/api/tests/test_fulfilment_stages.py`, `apps/web/tests/fulfilment-stages.test.tsx`, `apps/web/tests/order-volume.test.tsx`, `apps/web/tests/smoke.test.tsx` | Test patterns and the regression suite. |
| `data/olist.db` | Figures and timings checked on 2026-12-28. |

## 23. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-28 | 0.1 | → draft | Agent | Created from spec OV-03 v0.2 (Gate 2 approved by Devika, 2026-12-28); pre-flight baseline run (§4). |
| 2026-12-28 | 0.1 | draft → plan-review | Agent | Parts A–B filled in: 8 tasks in 3 milestones; every AC, rule and error case mapped in §9. 5 open questions: 4 block Gate 3, 1 non-blocking. Ready for Gate 3 review. |
| 2026-12-28 | 0.1 | plan-review → plan-approved | Devika | `plan_approver` (Devika) and `release_approver` (Shruthy) set; Gate 3 checklist ticked; "Approved", Devika, 2026-12-28, v0.1 written in the Gate 3 table, while OQ-S2, OQ-P1, OQ-P2 and OQ-P3 (blocking) were open. A1–A6 boxes in §3 left unticked. |
| 2026-12-28 | 0.2 | plan-approved → plan-review | Agent | Recorded Devika's answers to OQ-S2 (no promised date → in no figure), OQ-P1, OQ-P2 (OV-02 test change approved) and OQ-P3 (wait for OV-02 `in-review`); updated A1, §§7, 8 (T2, T6, T7), 9, 9 regression, 12, 20. OQ-P4 stays open (non-blocking, needed before Gate 4). Status returned to `plan-review` because the Gate 3 approval was recorded on v0.1 before these answers (constitution.md §5.3); it needs re-confirming on v0.2. |
| 2026-12-28 | 0.2 | plan-review → plan-approved | Devika | Status set to `plan-approved`. The Gate 3 row still reads v0.1 and the A1–A6 boxes are unticked; asked in session, Devika confirmed that her Gate 3 approval (Devika, 2026-12-28) covers v0.2 and that A1–A6 are confirmed. |
| 2026-12-28 | 0.3 | plan-approved → in-progress | Agent | OV-02's plan is `in-review` and its work is committed (`21df7e5`), so OQ-P3's condition holds. Branch `feature/OV-03-delivery-performance` created from `21df7e5`. Baseline as in §4 (OV-02's later commits changed docs, `FulfilmentStages.tsx` and its tests; re-checked in T6). Work starts at T1. |
| 2026-12-28 | 0.4 | — (in-progress) | Agent | T1–T3 done; M1 exit criteria met. Next: T4. |
| 2026-12-28 | 0.5 | — (in-progress) | Agent | T4–T6 done; M2 agent exit criteria met, paused for the human check of the running overview. Next after M2: T7 (needs §21 OQ-P4). |
