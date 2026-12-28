---
plan_id: OV-01
title: View order volumes
intent: tasks/work/OV-01/intent.md
spec: tasks/work/OV-01/spec.md
status: in-progress
version: 0.1
author: Agent
plan_approver: Devika
release_approver: Shuthy
created: 2026-12-28
last_updated: 2026-12-28
branch: feature/OV-01-order-volumes
pr: null
current_task: T10
---

# View order volumes — Implementation Plan

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. -->

Before acting, check all three statuses: the intent must be `in-delivery`, the spec `spec-approved` or `in-delivery`, and the plan as below. If any does not match, stop and report.

| Plan status | What the agent may do |
|---|---|
| `draft` | Read the intent, spec, project docs and code. Run read-only baseline checks (§4). Fill in Parts A–B. Do not change code. |
| `plan-review` | Wait. Revise only when a reviewer asks. |
| `plan-approved` | Set status `in-progress`, set `branch:`, start at T1. |
| `in-progress` | Execute tasks in order. Verify each one, record evidence in Part C, update `current_task`, tick it off. |
| `blocked` | Stop. Describe the blocker in §21. Resume only after a human resolves it. |
| `in-review` | Fix only review feedback. Re-record the affected evidence in §16. |
| `done` / `rejected` / `on-hold` | No changes. |

1. **Never approve a gate.** Never set `plan-approved` or `done`. Never fill in an approver, a decision, `plan_approver` or `release_approver`.
2. **Stop at every gate.** After planning, set `plan-review`. After execution, set `in-review` and `pr:`. In both cases, summarise and end the turn.
3. **Execute the approved plan, not a better idea.** Change only the files in §7. Log any deviation in §18 before making it.
4. **Escalation ladder.** Then stop working, in every case:
   - Scope, business rule or acceptance-criterion change → record it, set the intent to `intent-review`.
   - Contract change (spec §§4–8) → record it, set the spec to `spec-review`.
   - Task or file-list change → record it in §18, set this plan to `plan-review`.
   - Retry limit (§13) reached → record it in §21, set this plan to `blocked`.
5. **Verify before you tick.** A task is done only when its verification command gives the expected result. Never weaken, skip or delete a test to make it pass.
6. **Leave a resumable trail.** Keep `current_task` and §20 (Session handoff) current at the end of every session and task.
7. **Stay within the §13 guardrails.** No force push, data deletion, publishing or deploying unless §13 allows it.
8. **Keep the change log** (§23) current on every status change and review round.

---

# Part A — Baseline

## 1. Source documents

| Document | Path | Version | Approved on | Approved by |
|---|---|---|---|---|
| Intent | [tasks/work/OV-01/intent.md](intent.md) | v0.2 | 2026-12-28 (status set; the Gate 1 table has no date) | Devika (owner; the Gate 1 table names no approver) |
| Spec | [tasks/work/OV-01/spec.md](spec.md) | v0.1 | 2026-12-28 (status set; the Gate 2 table has no date) | Devika (`spec_approver`; the Gate 2 table names no approver) |

Neither document's version was bumped to 1.0 on approval (spec §13 row 1).

**Project docs read**

- [x] CLAUDE.md
- [x] docs/architecture.md (the request's `docs/ARCHITECTURE.md` does not exist; only the lowercase file does)
- [x] docs/domain.md (likewise for `docs/DOMAIN.md`)
- [x] docs/templates/plan_template.md

## 2. Codebase reconnaissance

| Area | Finding (file:line) | Impact on plan |
|---|---|---|
| API router wiring | Routers are included in the `/api` router after `health`: `api.include_router(dataset_router)` (`apps/api/app/main.py:17`), then `app.include_router(api)` (`apps/api/app/main.py:18`). | T4 adds the orders router between those two lines, in the same way. |
| Router pattern | `APIRouter(prefix="/dataset", tags=["dataset"])` (`apps/api/app/db/router.py:10`); Pydantic response models (`apps/api/app/db/router.py:13-22`); the database passed as `Annotated[sqlite3.Connection, Depends(get_db)]` with `response_model` (`apps/api/app/db/router.py:25-26`). | T1 and T4 copy this shape for `/orders/volume`. |
| Database access | `get_db` raises 503 with a string `detail` when the file is missing (`apps/api/app/db/session.py:15-19`), opens read-only (`apps/api/app/db/session.py:20`) with `sqlite3.Row` rows (`apps/api/app/db/session.py:21`). | `ORDER_DATA_UNAVAILABLE` from a missing file comes from here unchanged (spec §8); the service reads rows by column name. |
| Orders table | `olist_orders` (`apps/api/app/db/olist.py:61`) has `order_purchase_timestamp TEXT` (`apps/api/app/db/olist.py:67`) and an index on it (`apps/api/app/db/olist.py:74`). Checked on `data/olist.db`: all 99,441 timestamps are `YYYY-MM-DD HH:MM:SS`, the range query uses `ix_olist_orders_order_purchase_timestamp` as a covering index, and the latest order is `2018-10-17 17:30:18`. | T3 queries by text range on that column; test fixtures must use the same timestamp form. |
| Orders module | All five files in `apps/api/app/modules/orders/` are 0 bytes (`__init__.py`, `models.py`, `router.py`, `schemas.py`, `service.py`). | T1–T4 fill `schemas.py`, `service.py` and `router.py`; `models.py` stays empty (spec §4). |
| Backend tests | The `client` fixture is a plain `TestClient(app)` (`apps/api/tests/conftest.py:7-9`). Tests point the app at a temporary database with `monkeypatch.setenv("DATABASE_PATH", ...)` (`apps/api/tests/test_olist_import.py:122`, `:140`). The AC-8 test is named `test_ac8_health_unchanged` with docstring `"AC-8: ..."` (`apps/api/tests/test_smoke.py:1-2`). | New tests follow the same fixtures; pytest names must start with `test_`, so they use `test_ac<n>_...` with an `"AC-<n>: ..."` docstring (§9). |
| Test runner config | `testpaths = ["tests"]`, `pythonpath = ["."]` (`apps/api/pyproject.toml:13-15`). | Run pytest from `apps/api`. |
| Scripts | `dev:api`, `data:import` and `test:api` all run through `uv` (`package.json:9`, `:11`, `:12`); `uv` is not installed here, so `npm run test:api` fails (§4). | §10 uses `apps/api/.venv` directly (A2). |
| Frontend root | `App` returns only `<h1>Supply Chain</h1>` (`apps/web/src/App.tsx:1-3`), rendered from `apps/web/src/main.tsx:7`. | T9 keeps the heading and adds the overview page below it. |
| Dev proxy | `/api` is proxied to `http://localhost:8000` (`apps/web/vite.config.js:6`); tests run in jsdom (`apps/web/vite.config.js:7`). | The frontend calls the relative `/api/orders/volume`. jsdom does no SVG layout, so chart tests check elements and labels, not sizes. |
| Frontend AC-8 test | Renders the whole `App` and checks the only level-1 heading (`apps/web/tests/smoke.test.tsx:8-10`). | After T9 that render also mounts the overview, which calls `fetch`. The test does not stub it, so the section falls into its error state; the heading check still holds (A4, §12). |
| TypeScript | `strict: true`, `allowImportingTsExtensions` (`apps/web/tsconfig.json:8`, `:10`); `tests` is type-checked too (`apps/web/tsconfig.json:15`). | New files import with `.tsx`/`.ts` extensions, as `apps/web/src/main.tsx:2` does; `npm run typecheck` covers the tests. |
| Dependencies | The web app has only `react` and `react-dom` at run time (`apps/web/package.json:12-15`); no chart library. The API has `fastapi`, `uvicorn`, `openai`, `python-dotenv` (`apps/api/pyproject.toml:5`). | No dependency is added: the chart is plain SVG (spec §11), and dates use Python's `datetime`. |
| Commit history | Commits named "OV-01 T1" and "OV-01 T2" already exist (`f746d6a`, `283611c`). | This plan's commits use the prefix "OV-01 plan T<n>:" so the IDs do not collide (A5). |
| Branch | Work is on `feature/OV-01-order-volumes` at `c0411c1`; `tasks/` is untracked. | Execution stays on this branch (A6). |

## 3. Assumptions

| ID | Assumption | Confirmed at Gate 3 |
|---|---|---|
| A1 | The default in spec §13 row 2 applies: the labels "Orders placed", "Change from previous period", "Start date", "End date", the selected-day line "24 November 2017: 1,176 orders", and no loading text. (The row is marked as blocking Gate 2, but Gate 2 was approved with "no open question in §13 blocks Gate 2" ticked.) | ☐ |
| A2 | Commands run with `apps/api/.venv` instead of `uv`, which is not installed; the `uv`-based npm scripts (`dev:api`, `data:import`, `test:api`) are left as they are. | ☐ |
| A3 | `data/olist.db` stays as checked on 2026-12-28 (99,441 orders, latest 2018-10-17), so intent §13 cases 3 and 4 give the figures they state. | ☐ |
| A4 | It is acceptable that the existing AC-8 frontend test (`apps/web/tests/smoke.test.tsx`) renders the overview in its error state, because it does not stub `fetch`. The test itself is not changed. | ☐ |
| A5 | Commits use the prefix "OV-01 plan T<n>:" to avoid clashing with the existing "OV-01 T1" and "OV-01 T2" commits. | ☐ |
| A6 | Execution continues on the existing branch `feature/OV-01-order-volumes`, and one pull request to `main` is opened at `in-review`. | ☐ |
| A7 | The planning documents in `tasks/work/OV-01/` (untracked today) are committed in T10 with the documentation updates. | ☐ |

## 4. Pre-flight baseline

Run on 2026-12-28, before any change, from the repository root.

| Check | Command | Result before changes |
|---|---|---|
| Working tree / branch | `git status --short`; `git branch --show-current` | Dirty only with untracked `tasks/` (the planning docs); on `feature/OV-01-order-volumes` at `c0411c1` |
| Install | `npm ls --depth=0 --workspace apps/web`; `apps/api/.venv/Scripts/python.exe -m pip check` | Success: all 10 web packages present; "No broken requirements found." `uv` not installed: `npm run test:api` fails with "'uv' is not recognized as an internal or external command". Node v26.15.0, npm 11.21.3, Python 3.12.10. |
| Lint | — | N/A — no linter is configured (no ESLint, Prettier, Ruff or similar config or dependency) |
| Tests | `cd apps/api && .venv/Scripts/python.exe -m pytest -q`; `npm run test:web` | API: 21 passed / 0 failed. Web: 1 passed / 0 failed (1 file). |
| Typecheck | `npm run typecheck` | Success (exit 0, no errors) |
| Build | `npm run build:web` | Success: `dist/assets/index-*.js` 218.62 kB (gzip 68.23 kB) |
| Endpoints (in-process) | `TestClient(app).get("/api/dataset")`, `.get("/api/orders/volume")` | `/api/dataset` → 200, 10 tables; `/api/orders/volume` → 404 (does not exist yet) |

---

# Part B — Plan

## 5. Approach summary

The backend is built first, from the inside out: response models (T1), then the period rules (T2), then counting (T3), then the endpoint and its error codes (T4). Each step is tested against a small temporary database before the next one depends on it. The frontend then follows the same order, from its request function and formatting (T5) through the three components (T6–T8) to the page that holds them (T9), so the UI is only wired into `App` once each piece passes its own tests. Documentation (T10) and the full quality gates with the intent's evaluation cases (T11) come last, when there is something complete to describe and check. The backend comes first because every UI state depends on the response contract in spec §6.1.

## 6. Milestones and checkpoints

| Milestone | Tasks | Exit criteria (all green) | Pause for human? |
|---|---|---|---|
| M1 — Backend endpoint | T1–T4 | `cd apps/api && .venv/Scripts/python.exe -m pytest -q` → 0 failed, with every test from §9 marked as API passing; `GET /api/orders/volume` answers 200 on `data/olist.db` | No |
| M2 — Overview UI | T5–T9 | `npm run test:web` → 0 failed; `npm run typecheck` → exit 0; `npm run build:web` → success | Yes: a human looks at the running overview before docs and final checks |
| M3 — Docs and release checks | T10–T11 | Every §16.2 check green with no regression from §4; all five intent §13 cases pass | Yes: Gate 4 |

## 7. Files to change

| File | Change | Purpose | Tasks |
|---|---|---|---|
| `apps/api/app/modules/orders/schemas.py` | modify (empty today) | Response models from spec §6.1 | T1 |
| `apps/api/app/modules/orders/service.py` | modify (empty today) | Period rules, default period, counting, change percent (spec §7) | T2, T3 |
| `apps/api/app/modules/orders/router.py` | modify (empty today) | `GET /orders/volume` and error mapping (spec §6.1, §8) | T4 |
| `apps/api/app/main.py` | modify | Include the orders router under `/api` | T4 |
| `apps/api/tests/test_order_volume.py` | new | Service and API tests (§9) | T2, T3, T4 |
| `apps/api/tests/test_smoke.py` | modify | Add the AC-8 regression test for `GET /api/dataset` | T4 |
| `apps/web/src/features/orders/api.ts` | new | Response types, the request function, error kinds, and value formatting | T5 |
| `apps/web/src/features/orders/PeriodFields.tsx` | new | Start and end date fields with the start-after-end check | T6 |
| `apps/web/src/features/orders/DailyOrdersChart.tsx` | new | One SVG bar per day, keyboard and pointer selection | T7 |
| `apps/web/src/features/orders/OrderVolume.tsx` | new | The section: states, total, change, period fields and chart | T8 |
| `apps/web/src/pages/OverviewPage.tsx` | new | The overview page holding the section | T9 |
| `apps/web/src/App.tsx` | modify | Render the overview page below the heading | T9 |
| `apps/web/tests/order-volume.test.tsx` | new | UI tests (§9) | T5–T9 |
| `CLAUDE.md` | modify | List `GET /api/orders/volume` among the working endpoints | T10 |
| `tasks/work/OV-01/plan.md` | modify | Part C evidence, `current_task`, handoff, change log | T1–T11 |
| `tasks/work/OV-01/spec.md` | modify | Change log entry (spec §15) | T10 |
| `tasks/work/OV-01/intent.md` | modify | Change log entry (intent §16) | T10 |

## 8. Task breakdown

All commands run in Git Bash. `apps/api` commands run from `apps/api`; all others from the repository root.

| # | Task | Spec/intent refs | Files | Depends on | Verification command + expected result | Done |
|---|---|---|---|---|---|---|
| T1 | Add the response models: period, previous period, daily entry and order volume, with the fields and types of spec §6.1. | spec §6.1; S1–S3 | `apps/api/app/modules/orders/schemas.py` | — | `.venv/Scripts/python.exe -c "from app.modules.orders.schemas import OrderVolume; print(sorted(OrderVolume.model_fields))"` → `['change_percent', 'daily', 'is_default_period', 'latest_order_date', 'period', 'previous_period', 'previous_total', 'total']` | ☑ |
| T2 | Add the period rules to the service: both dates or neither; start on or before end; default period ending on the latest order date (`end − 27 days`); previous period of equal length; missing table or no orders raises the unavailable error. Write their tests first. | spec §7 steps 1–3, §8; S1, S2, BR2 | `apps/api/app/modules/orders/service.py`, `apps/api/tests/test_order_volume.py` | T1 | `.venv/Scripts/python.exe -m pytest tests/test_order_volume.py -q -k "period or unavailable"` → all selected pass, 0 failed (at least 6 tests) | ☑ |
| T3 | Add counting to the service: orders per purchase date from `olist_orders` only, every status, a zero-filled daily series, total as its sum, previous total, change percent rounded to 2 decimals or `null`. Write the AC tests first. | spec §7 steps 4–5; S1–S3; AC-1–AC-6 | `apps/api/app/modules/orders/service.py`, `apps/api/tests/test_order_volume.py` | T2 | `.venv/Scripts/python.exe -m pytest tests/test_order_volume.py -q -k "ac1 or ac2 or ac3 or ac4 or ac5 or ac6"` → all selected pass, 0 failed | ☑ |
| T4 | Add `GET /orders/volume` to the orders router (optional `start` and `end` as dates, `get_db`, `response_model`), map service errors to 422/503 with `{"detail": {"code", "message"}}`, include the router in `main.py`, and add the AC-8 dataset regression test. | spec §4, §6.1, §8; BR2; AC-8 | `apps/api/app/modules/orders/router.py`, `apps/api/app/main.py`, `apps/api/tests/test_order_volume.py`, `apps/api/tests/test_smoke.py` | T3 | `.venv/Scripts/python.exe -m pytest -q` → 0 failed (21 baseline tests still pass, plus the new ones); and `.venv/Scripts/python.exe -c "from fastapi.testclient import TestClient; from app.main import app; r = TestClient(app).get('/api/orders/volume'); print(r.status_code, r.json()['period'], r.json()['total'], r.json()['previous_total'])"` → `200 {'start': '2018-09-20', 'end': '2018-10-17', 'days': 28} 8 527` | ☑ |
| T5 | Add `api.ts`: the response types, `fetchOrderVolume(period?, signal?)` calling the relative `/api/orders/volume`, mapping of 422 `PERIOD_START_AFTER_END` and of 503, other 5xx and network failures to error kinds, and formatting helpers (signed whole-number percent with U+2212, `en-GB` thousands separators, long dates formatted in UTC). Write their tests first. | spec §6.1, §6.2, §8; AC-2 | `apps/web/src/features/orders/api.ts`, `apps/web/tests/order-volume.test.tsx` | T4 | `npm run test:web -- tests/order-volume.test.tsx -t "api"` → all selected pass, 0 failed; `npm run typecheck` → exit 0 | ☑ |
| T6 | Add `PeriodFields`: labelled start and end date fields; start after end shows the intent §11 message and sends nothing; a valid change reports the new period. | spec §6.2, §8; BR2 | `apps/web/src/features/orders/PeriodFields.tsx`, `apps/web/tests/order-volume.test.tsx` | T5 | `npm run test:web -- tests/order-volume.test.tsx -t "BR2"` → all selected pass, 0 failed | ☑ |
| T7 | Add `DailyOrdersChart`: one SVG bar per daily entry, zero days included, each with an accessible name; Tab to the chart, arrow keys between days, Enter, Space or a click to select; the selected day's long date and exact count in a polite live region. | spec §6.2, §10; S3; AC-3, AC-7 | `apps/web/src/features/orders/DailyOrdersChart.tsx`, `apps/web/tests/order-volume.test.tsx` | T5 | `npm run test:web -- tests/order-volume.test.tsx -t "AC-3\|AC-7"` → all selected pass, 0 failed | ☑ |
| T8 | Add `OrderVolume`: loading (`aria-busy`, last figures kept and dimmed), error (only "Order volumes are not available right now."), success (total, change or "No earlier orders to compare", period fields, chart); cancel an older request when the period changes. | spec §6.2, §8; S1, S2, S4; AC-1, AC-2, AC-6 | `apps/web/src/features/orders/OrderVolume.tsx`, `apps/web/tests/order-volume.test.tsx` | T6, T7 | `npm run test:web -- tests/order-volume.test.tsx -t "AC-1\|AC-2\|AC-6\|unavailable\|loading"` → all selected pass, 0 failed | ☑ |
| T9 | Add `OverviewPage` with the section, and render it in `App` below the unchanged heading. | spec §4, §6.2; BR1; AC-8 | `apps/web/src/pages/OverviewPage.tsx`, `apps/web/src/App.tsx`, `apps/web/tests/order-volume.test.tsx` | T8 | `npm run test:web` → 0 failed (including `"AC-8: App still shows Supply Chain title"` and `"BR1: ..."`); `npm run typecheck` → exit 0; `npm run build:web` → success | ☑ |
| T10 | Update the project docs listed in §19, and commit the planning documents (A7). | §19 | `CLAUDE.md`, `tasks/work/OV-01/intent.md`, `tasks/work/OV-01/spec.md`, `tasks/work/OV-01/plan.md` | T9 | `grep -n "GET /api/orders/volume" CLAUDE.md` → one match in "Project state"; §19 boxes ticked; docs reviewed against §17 | ☐ |
| T11 | Run the full quality gates and the intent evaluation cases. | §16; intent §13 | — | T10 | All §16.2 checks green; all intent §13 cases pass | ☐ |

**T4 detail**

| Field | Value |
|---|---|
| Goal | The endpoint exists under `/api`, follows spec §6.1 exactly, and reports every §8 error code. |
| Steps | 1. Write the API tests: default period, explicit period, `INVALID_DATE`, `PERIOD_INCOMPLETE`, `PERIOD_START_AFTER_END`, `ORDER_DATA_UNAVAILABLE` (missing file, missing table, empty table). 2. Add the router with `get_db` and `response_model`. 3. Map the service's errors to `HTTPException` with `{"code", "message"}`. 4. Include the router in `apps/api/app/main.py` after the dataset router. 5. Add `test_ac8_dataset_route_unchanged` to `apps/api/tests/test_smoke.py`. |
| Done when | The two T4 commands in §8 give their expected results. |
| Rollback | `git revert` the T4 commit; the service and models from T1–T3 stay unused. |

**T8 detail**

| Field | Value |
|---|---|
| Goal | The section shows the right state for every response, with only intent §11 messages and the labels in A1. |
| Steps | 1. Write the tests: loading on first render, success figures, change shown or replaced by "No earlier orders to compare", the unavailable message for 503 and for a network failure, an old answer not replacing a newer one. 2. Build the section from `PeriodFields`, `DailyOrdersChart` and `api.ts`. 3. Keep the last figures while a new period loads. |
| Done when | The T8 command in §8 gives its expected result. |
| Rollback | `git revert` the T8 commit; T5–T7 components stay unused. |

**T11 detail**

| Field | Value |
|---|---|
| Goal | Evidence for Gate 4. |
| Steps | 1. Run every §16.2 check and compare with §4. 2. Intent §13 case 1: the AC-1–AC-5 tests (fixture). Case 2: the AC-6 tests, plus `?start=2016-09-04&end=2016-09-30` on `data/olist.db` → `change_percent: null`. Case 3: `?start=2018-08-01&end=2018-08-28` → `total: 6493`, `previous_total: 5720`, `change_percent: 13.51`, 28 daily values. Case 4: in the running app, select 24 November 2017 → "24 November 2017" and "1,176". Case 5: the AC-8 tests. 3. Run the app (`uvicorn` + `npm run dev:web`), look at the default period, change it, select a day, and stop both servers. |
| Done when | §16.1–§16.3 are filled in with actual results and every row passes. |
| Rollback | N/A — no code changes. |

## 9. Test plan

Pytest test names must start with `test_`, so backend tests follow the existing convention of `apps/api/tests/test_smoke.py:1-2`: the name starts with `test_ac<n>_` and the docstring with `"AC-<n>: "`. Vitest test names start with the AC or rule ID itself.

| AC/rule | Test file | Test name | Level | Task | Fixtures |
|---|---|---|---|---|---|
| AC-1 | `apps/api/tests/test_order_volume.py` | `test_ac1_total_counts_orders_placed_in_period` — "AC-1: the total counts every order placed in the period, whatever its status, and none outside it" | integration | T3 | Temporary DB: delivered, canceled and unavailable orders inside the period, others just outside |
| AC-1 | `apps/web/tests/order-volume.test.tsx` | "AC-1: shows the total orders placed in the period" | UI | T8 | Stubbed `fetch` with a fixed response |
| AC-2 | `apps/api/tests/test_order_volume.py` | `test_ac2_change_percent_from_previous_period` — "AC-2: change_percent is (total − previous) ÷ previous × 100, rounded to 2 decimals" | integration | T3 | Temporary DB: 3 orders in the period, 2 in the previous one → 50.0; 8 and 527 → −98.48 |
| AC-2 | `apps/web/tests/order-volume.test.tsx` | "AC-2: shows the change as a signed whole number" | UI | T5, T8 | Values 50, −98.48, 0, 0.4, −0.5 → "+50%", "−98%", "0%", "0%", "−1%" |
| AC-3 | `apps/api/tests/test_order_volume.py` | `test_ac3_daily_has_one_entry_per_day_with_zeros` — "AC-3: daily has one entry per day, in order, 0 on days without orders" | integration | T3 | Temporary DB with a day without orders in the period |
| AC-3 | `apps/web/tests/order-volume.test.tsx` | "AC-3: draws one bar per day, including days with no orders" | UI | T7 | Response with 3 days, one of them 0 |
| AC-4 | `apps/api/tests/test_order_volume.py` | `test_ac4_daily_values_add_up_to_total` — "AC-4: the daily values add up to the total" | integration | T3 | Same fixture as AC-3 |
| AC-5 | `apps/api/tests/test_order_volume.py` | `test_ac5_order_with_several_items_counts_once` — "AC-5: an order with several items adds 1 to the total and to its day" | integration | T3 | Temporary DB with `olist_order_items`: one order with 4 items, one order with none |
| AC-6 | `apps/api/tests/test_order_volume.py` | `test_ac6_no_previous_orders_gives_null_change` — "AC-6: change_percent is null when the previous period has no orders" | integration | T3 | Temporary DB with no orders before the period |
| AC-6 | `apps/web/tests/order-volume.test.tsx` | "AC-6: shows 'No earlier orders to compare' and no percentage" | UI | T8 | Response with `change_percent: null` |
| AC-7 | `apps/web/tests/order-volume.test.tsx` | "AC-7: selecting a day shows its date and exact count, by click and by keyboard" | UI | T7 | Response including 2017-11-24 with 1,176 orders |
| AC-8 | `apps/api/tests/test_smoke.py` | `test_ac8_health_unchanged` (existing) — "AC-8: GET /api/health still returns {"status": "ok"}" | integration | T4, T11 | None |
| AC-8 | `apps/api/tests/test_smoke.py` | `test_ac8_dataset_route_unchanged` (new) — "AC-8: GET /api/dataset still reports the loaded tables" | integration | T4 | Temporary DB through `import_olist`, as `apps/api/tests/test_olist_import.py:119-137` does |
| AC-8 | `apps/web/tests/smoke.test.tsx` | "AC-8: App still shows Supply Chain title" (existing) | UI | T9, T11 | None |
| BR1 | `apps/web/tests/order-volume.test.tsx` | "BR1: the overview page shows the order-volume section" | UI | T9 | Stubbed `fetch` |
| BR2 | `apps/api/tests/test_order_volume.py` | `test_br2_figures_follow_requested_period` — "BR2: an explicit period changes every figure and the previous period" | integration | T4 | Temporary DB |
| BR2 | `apps/api/tests/test_order_volume.py` | `test_br2_start_after_end_is_rejected` — "BR2: start after end → 422 PERIOD_START_AFTER_END" | integration | T2, T4 | Temporary DB |
| BR2 | `apps/web/tests/order-volume.test.tsx` | "BR2: start after end shows the message and sends no request" | UI | T6 | Stubbed `fetch` (asserted not called) |
| spec §7 step 2 (S1 default) | `apps/api/tests/test_order_volume.py` | `test_s1_default_period_ends_on_latest_order` — "S1: no period → 28 days ending on the latest order date" | integration | T2, T4 | Temporary DB |
| spec §8 | `apps/api/tests/test_order_volume.py` | `test_period_incomplete_is_rejected`, `test_invalid_date_is_rejected`, `test_unavailable_when_database_missing`, `test_unavailable_when_table_missing`, `test_unavailable_when_no_orders` | integration | T2, T4 | Temporary DB or a missing path |
| spec §6.2 | `apps/web/tests/order-volume.test.tsx` | "unavailable: 503 or network failure shows only the unavailable message"; "loading: marks the section busy and keeps the last figures" | UI | T8 | Stubbed `fetch` |

**Regression:** the 21 baseline API tests and the existing web test `"AC-8: App still shows Supply Chain title"` must still pass, unchanged, after T4 and T9; T11 reruns them all with typecheck and build, and compares with §4.

## 10. Environment and commands

| Purpose | Command | Run from |
|---|---|---|
| Install | `npm install` (web). The API venv already has every dependency (`pip check` clean, §4); `uv` is not available (A2). | repository root |
| Run | `.venv/Scripts/python.exe -m uvicorn app.main:app --reload` (API, port 8000); `npm run dev:web` (web, port 5173 or the next free one) | `apps/api`; repository root |
| Single test | `.venv/Scripts/python.exe -m pytest tests/test_order_volume.py -q -k ac1` (API); `npm run test:web -- tests/order-volume.test.tsx -t "AC-1"` (web) | `apps/api`; repository root |
| Full tests | `.venv/Scripts/python.exe -m pytest -q` (API); `npm run test:web` (web); `npm run typecheck` | `apps/api`; repository root |
| Lint | N/A — no linter is configured (§4) | — |
| Build | `npm run build:web` | repository root |
| Reset data | `.venv/Scripts/python.exe -m app.db.importer` (rebuilds `data/olist.db` from `data/raw/`; only with a human's go-ahead, §13) | `apps/api` |

## 11. Rollout and rollback

| Aspect | Approach |
|---|---|
| Branch/PR strategy | The existing branch `feature/OV-01-order-volumes`; one commit per task prefixed "OV-01 plan T<n>:"; one pull request to `main` at `in-review` (A5, A6). |
| Feature flag | None — the section is new and read-only, and the intent asks for it on the overview. |
| Data migration order | None — no stored data changes (spec §5). |
| Rollback steps | Revert the plan's commits in reverse order (`git revert`), or reset the branch to `c0411c1`, the §4 baseline. `data/olist.db` is never written. |
| Local data reset impact | None — nothing in this plan writes data; a reset only rebuilds `data/olist.db` from `data/raw/`. |

## 12. Delivery risks

| Risk | Likelihood | Impact | Mitigation / early warning |
|---|---|---|---|
| Dates shift by a day in the browser: `new Date("2018-09-20")` is UTC midnight, so formatting in a local time zone west of UTC shows 19 September. | High | Medium | T5 formats dates with `timeZone: "UTC"` and tests it; an AC-7 test with "24 November 2017" fails if this slips. |
| The existing AC-8 web test mounts the overview, whose real `fetch` of a relative URL fails in jsdom. That could log noise or leave a pending promise (A4). | Medium | Low | The section catches every request error (T8); T9's full run must show 0 failures and no unhandled rejection. If it fails, stop and log a deviation rather than change the test. |
| `uv` is missing, so the documented npm scripts for the API do not run here. | High | Low | All commands use the venv (§10); recorded as A2. |
| jsdom does not lay out SVG, so chart tests cannot check bar sizes. | High | Low | Tests check the number of bars, their accessible names and selection, not geometry; the manual check in T11 covers the look. |
| The TypeScript 7 and Vite 8 toolchain may be stricter than expected with new SVG and event types. | Low | Low | `npm run typecheck` runs in T5 and T9, not only at the end. |
| `data/olist.db` changes or is rebuilt before T11, so intent §13 cases 3 and 4 no longer match. | Low | Medium | §13 forbids rebuilding it without a human's go-ahead; T11 checks the order count (99,441) first. |

## 13. Agent execution guardrails

| Guardrail | Rule | Example value |
|---|---|---|
| Allowed commands | The commands in §10; read-only `git` commands; `git add` and `git commit` of §7 files on `feature/OV-01-order-volumes`; at `in-review` only, `git push` of that branch and `gh pr create` to `main`. | Commands listed in §10; read-only version-control commands. |
| Forbidden actions | Force push; pushing to `main`; merging; rebuilding or editing `data/olist.db` or anything in `data/raw/` without a human's go-ahead; editing `.env`; calling the OpenAI API; publishing packages; deploying; editing files outside §7. | Force push; deleting data; publishing packages; deploying; editing files outside §7. |
| May add dependencies? | No. No npm or Python package is added (none is needed, §2). | No, unless listed in §7 and approved at Gate 3. |
| Commit policy | One commit per task, message prefixed "OV-01 plan T<n>:" (A5), ending with the project's co-author line; never commit `.env`, `*.db` or `data/raw/`. | One commit per task, message prefixed with the task ID. |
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

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☑ Approved ☐ Changes requested ☐ Rejected | | | |

On approval the human sets status: `plan-approved`.

---

# Part C — Execution and verification

Filled in by the agent during execution. Nothing has run yet.

## 14. Progress log

| Date/time | Task | Outcome | Result | Commit |
|---|---|---|---|---|
| 2026-12-28 10:57 | T1 | Response models added; verification printed the expected 8 fields; DailyCount serialises `date` as an ISO string | ☑ Pass ☐ Fail | d2fc695 |
| 2026-12-28 10:57 | T2 | Period rules and their tests; `pytest tests/test_order_volume.py -k "period or unavailable"` → 10 passed, 0 failed | ☑ Pass ☐ Fail | 6948344 |
| 2026-12-28 10:59 | T3 | Counting and change percent; AC-1–AC-6 tests failed first (13 failed), then `-k "ac1 or … or ac6"` → 13 passed, 0 failed; whole file 25 passed. Minor deviation §18 row 1 (calendar edges) with its test | ☑ Pass ☐ Fail | edbcd57 |
| 2026-12-28 11:01 | T4 | pytest -q: 60 passed; live check printed 200 {'start': '2018-09-20', 'end': '2018-10-17', 'days': 28} 8 527 as expected. The 13 new API/AC-8 tests failed before the router existed. | ☑ Pass ☐ Fail | 753a928 |
| 2026-12-28 11:04 | T5 | test:web -t api: 8 passed, 0 failed; typecheck exit 0. Tests failed first (no api.ts). Two failed runs before passing: isAbort used instanceof DOMException (jsdom vs Node realm) - now checks the name; the test stub sorted rejections by instanceof Error, which a jsdom DOMException is not - now by instanceof Response. Assertions unchanged. | ☑ Pass ☐ Fail | fcea31e |
| 2026-12-28 11:05 | T6 | test:web -t BR2: 11 passed, 5 skipped, 0 failed (failed first: no PeriodFields.tsx); typecheck exit 0 | ☑ Pass ☐ Fail | 0eaef04 |
| 2026-12-28 11:06 | T7 | test:web -t 'AC-3|AC-7': 6 passed, 15 skipped, 0 failed (failed first: no DailyOrdersChart.tsx); typecheck exit 0. Bars are square (no rx) because the SVG stretches with preserveAspectRatio=none. | ☑ Pass ☐ Fail | e62c609 |
| 2026-12-28 11:08 | T8 | test:web -t 'AC-1|AC-2|AC-6|unavailable|loading': 11 passed, 19 skipped, 0 failed (failed first: no OrderVolume.tsx); whole file 30 passed; no React warnings; typecheck exit 0 | ☑ Pass ☐ Fail | d8ee518 |
| 2026-12-28 11:09 | T9 | npm run test:web: 32 passed, 0 failed (2 files; AC-8 smoke test unchanged and passing; BR1 failed first, then passed); typecheck exit 0; build:web succeeded, index js 223.25 kB (baseline 218.62 kB) | ☑ Pass ☐ Fail | 93a6fc9 |

## 15. Milestone sign-offs

| Milestone | Exit criteria met | Evidence | Signed off by | Date |
|---|---|---|---|---|
| M1 | ☑ | `pytest -q` → 60 passed, 0 failed (21 baseline + 39 new); `GET /api/orders/volume` on `data/olist.db` → `200 {'start': '2018-09-20', 'end': '2018-10-17', 'days': 28} 8 527` (T4, 753a928). No pause required. | — | — |
| M2 | ☑ | `npm run test:web` → 32 passed, 0 failed; `npm run typecheck` → exit 0; `npm run build:web` → success, 223.25 kB (T9, 93a6fc9). Awaiting the human look at the running overview. | — | — |
| M3 | ☐ | — | — | — |

## 16. Verification evidence

### 16.1 Acceptance criteria results

| AC | Test (from §9) | Result | Evidence |
|---|---|---|---|
| AC-1 | `test_ac1_total_counts_orders_placed_in_period`; "AC-1: shows the total orders placed in the period" | ☐ Pass ☐ Fail | — |
| AC-2 | `test_ac2_change_percent_from_previous_period`; "AC-2: shows the change as a signed whole number" | ☐ Pass ☐ Fail | — |
| AC-3 | `test_ac3_daily_has_one_entry_per_day_with_zeros`; "AC-3: draws one bar per day, including days with no orders" | ☐ Pass ☐ Fail | — |
| AC-4 | `test_ac4_daily_values_add_up_to_total` | ☐ Pass ☐ Fail | — |
| AC-5 | `test_ac5_order_with_several_items_counts_once` | ☐ Pass ☐ Fail | — |
| AC-6 | `test_ac6_no_previous_orders_gives_null_change`; "AC-6: shows 'No earlier orders to compare' and no percentage" | ☐ Pass ☐ Fail | — |
| AC-7 | "AC-7: selecting a day shows its date and exact count, by click and by keyboard" | ☐ Pass ☐ Fail | — |
| AC-8 | `test_ac8_health_unchanged`; `test_ac8_dataset_route_unchanged`; "AC-8: App still shows Supply Chain title" | ☐ Pass ☐ Fail | — |

### 16.2 Final quality gates

| Check | Command | Before (§4) | After | Regression? |
|---|---|---|---|---|
| Lint | N/A — no linter configured | N/A | — | — |
| Tests (API) | `cd apps/api && .venv/Scripts/python.exe -m pytest -q` | 21 passed / 0 failed | — | — |
| Tests (web) | `npm run test:web` | 1 passed / 0 failed | — | — |
| Typecheck | `npm run typecheck` | exit 0 | — | — |
| Build | `npm run build:web` | success | — | — |
| Manual check of the running app | §10 Run | N/A | — | — |

### 16.3 Intent test evaluation cases

| Case (intent §13) | Ideal output | Actual output | Result |
|---|---|---|---|
| 1 | Total 3; change +50%; chart shows 1, 2, 0 | — | ☐ Pass ☐ Fail |
| 2 | The comparison reads "No earlier orders to compare"; no percentage is shown | — | ☐ Pass ☐ Fail |
| 3 | Total 6,493 (the cancelled and unavailable orders included); previous period 2018-07-04 to 2018-07-31 has 5,720, so the change is +13.5% (format: §14 Q10); 28 daily values adding up to 6,493 | — | ☐ Pass ☐ Fail |
| 4 | Shows 24 November 2017 and 1,176 orders | — | ☐ Pass ☐ Fail |
| 5 | `{"status": "ok"}`; the loaded tables are reported; the heading "Supply Chain" shows | — | ☐ Pass ☐ Fail |

## 17. Files actually changed

| File | Change | In §7? | Deviation (§18 #) |
|---|---|---|---|
| — | Not started | — | — |

## 18. Deviations

| # | Date | Deviation | Type | Reason | Approved by |
|---|---|---|---|---|---|
| 1 | 2026-12-28 | Periods at the very edge of the calendar: the previous period of a period starting near 0001-01-01 is clamped so it does not start before 0001-01-01, and a period ending on 9999-12-31 is queried without computing the day after it. Without this, such requests would fail with a 500 instead of giving zeros, as spec §7 requires for dates outside the data. No contract field or error code changes. | minor | Python's `date` cannot go below year 1 or above year 9999 | — |
| 2 | 2026-12-28 | After T9: the `BR1` test (`apps/web/tests/order-volume.test.tsx:490-503`) counted every button on the page and failed (4, expected 3) once the layout in `488dc6a` added a Menu button. It now counts only the buttons inside the order-volume section (still 3: the chart's day bars). The assertion on the section is unchanged; only the page layout is no longer counted. Made as a separate change before OV-02 starts (OV-02 spec OQ-S3, plan OQ-P4). Web tests: 31 passed / 1 failed → 32 passed / 0 failed. | minor | The test checked the layout, not the section; the layout change was not part of OV-01's §7 | Devika, 2026-12-28 (chose this fix in session) |

## 19. Documentation impact

- [ ] CLAUDE.md: add `GET /api/orders/volume` to "Working endpoints" in "Project state".
- [ ] docs/architecture.md: N/A — already out of date well beyond OV-01 (no database, no tests); updating it is a separate change (spec §13 row 4).
- [ ] docs/domain.md: N/A — same reason (spec §13 row 4).
- [ ] Intent change log (intent §16): entry added for delivery of the plan's tasks.
- [ ] Spec change log (spec §15): entry added for delivery of the plan's tasks.

## 20. Session handoff

| Field | Value |
|---|---|
| Last completed task | T9 |
| Next task | T10 (matches `current_task`) |
| Working tree state | clean apart from untracked tasks/ |
| Failing checks | none |
| Notes | M2 complete (T5-T9). PAUSED for human at M2 per plan §6. Next after approval: T10 docs. |

---

## GATE 4 — Release approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status done. -->

**Approver checklist**

- [ ] Every task in §8 is ticked, with evidence in §14 and §16.
- [ ] All acceptance criteria (§16.1) and intent evaluation cases (§16.3) pass.
- [ ] Lint, tests and build are green in CI, with no regression from §4: <CI run link>
- [ ] Files changed match §7, or every deviation in §18 is approved (§17).
- [ ] Documentation is updated (§19).
- [ ] Code review is complete: <PR link>

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☐ Approved ☐ Changes requested ☐ Rejected | | | |

On approval the human sets status: `done` here, on the linked spec and on the linked intent.

---

# Part D — Tracking

## 21. Blockers and open questions

| # | Blocker | Raised (date / task) | Needs who/what | Resolution | Status |
|---|---|---|---|---|---|
| 1 | The project has no CI (`.github/workflows/` holds only `.gitkeep`), so the Gate 4 item "green in CI" cannot be met as written. | 2026-12-28 / planning | Gate 4 approver: accept the local §16.2 results instead, or add CI separately | — | open |

## 22. References

| Reference | Used for |
|---|---|
| CLAUDE.md | `/api` router, feature slices, read-only database, no ORM; commands (with `uv`). |
| docs/architecture.md | Dev proxy (§A3) and identity (§A5); otherwise out of date. |
| docs/domain.md | Roles and identity (§3); otherwise out of date. |
| [tasks/work/OV-01/intent.md](intent.md) | ACs, business rules, messages (§11) and evaluation cases (§13). |
| [tasks/work/OV-01/spec.md](spec.md) | The design every task builds (§§4–8). |
| `apps/api/app/main.py`, `apps/api/app/db/router.py`, `apps/api/app/db/session.py`, `apps/api/app/db/olist.py` | Patterns and data the backend tasks follow. |
| `apps/api/tests/conftest.py`, `apps/api/tests/test_smoke.py`, `apps/api/tests/test_olist_import.py` | Backend test fixtures and naming. |
| `apps/web/src/App.tsx`, `apps/web/vite.config.js`, `apps/web/tsconfig.json`, `apps/web/tests/smoke.test.tsx` | Frontend root, proxy, compiler settings and test pattern. |
| WCAG 2.1 AA | Accessibility target from spec §10. |

## 23. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-28 | 0.1 | → draft | Agent | Created from spec OV-01 v0.1. |
| 2026-12-28 | 0.1 | draft → plan-review | Agent | Baseline recorded (§4); 11 tasks in 3 milestones; every AC and business rule has a test (§9); assumptions A1–A7 for Gate 3. |
| 2026-12-28 | 0.1 | plan-review → plan-approved | Devika | Gate 3 checklist and "Approved" ticked; `plan_approver` Devika, `release_approver` Shuthy; approver and date not written in the Gate 3 table. |
| 2026-12-28 | 0.1 | plan-approved → in-progress | Agent | Baseline re-checked and unchanged from §4; work starts at T1 on `feature/OV-01-order-volumes` (A6). |
| 2026-12-28 | 0.1 | — (in-progress) | Agent | §18 row 2: `BR1` scoped to the order-volume section; web tests 32 passed / 0 failed. Uncommitted. |
