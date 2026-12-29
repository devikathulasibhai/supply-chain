---
plan_id: OV-02
title: View fulfilment status
intent: tasks/work/OV-02/intent.md
spec: tasks/work/OV-02/spec.md
status: in-review
version: 0.12
author: Agent
plan_approver: Devika
release_approver: Shruthy
created: 2026-12-28
last_updated: 2026-12-28
branch: feature/OV-02-fulfilment-status
pr: null
current_task: null
---

# View fulfilment status — Implementation Plan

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
| Intent | [tasks/work/OV-02/intent.md](intent.md) | v0.2 approved; now v0.4 (§14 answers only) | 2026-12-28 | Devika (Gate 1 table) |
| Spec | [tasks/work/OV-02/spec.md](spec.md) | v0.2 approved; now v0.3 (§13 answers only) | 2026-12-28 | Devika (Gate 2 table) |

Spec §§6.2 and 9 still carry the v0.1 wording, because the editor save at Gate 2 replaced them. The decisions that apply are recorded in spec §13: the heading "Fulfilment status" (OQ-S1), and that the section is open to anyone until sign-in exists (OQ-12). This plan builds to those decisions (A1).

**Project docs read**

- [x] constitution.md
- [x] CLAUDE.md
- [x] docs/architecture.md (uncommitted proposed revision)
- [x] docs/domain.md (uncommitted proposed revision)
- [x] docs/templates/plan_template.md
- [x] tasks/work/OV-01/plan.md (patterns and commands)

## 2. Codebase reconnaissance

| Area | Finding (file:line) | Impact on plan |
|---|---|---|
| Period functions | `validate_period` (`apps/api/app/modules/orders/service.py:56`), `latest_order_date` (`:64`), `resolve_periods` (`:75`) and `_day_after` (`:95`) are plain functions. `count_by_day` (`:102`) filters with `order_purchase_timestamp >= ? AND < ?`. | T2 reuses them unchanged, with the same bounds, so the stage total equals the OV-01 total (spec §7 step 3). |
| Service errors | `PeriodIncomplete`, `PeriodStartAfterEnd` and `OrderDataUnavailable` subclass `OrderVolumeError` and carry `code` and `message` (`service.py:17-41`). | T2 raises the same classes; T3 maps them exactly as `/volume` does (`router.py:26-36`). |
| Router | `router = APIRouter(prefix="/orders", tags=["orders"])` (`router.py:11`); `GET /volume` with `response_model` and `Depends(get_db)` (`router.py:14-19`). The router is already included under `/api` (`apps/api/app/main.py`, `api.include_router(orders_router)`). | T3 adds `GET /stages` to the same router; `main.py` is not touched. |
| Schemas | `Period` (start, end, days) exists (`schemas.py:8`). | T1 reuses `Period` in the new response model. |
| Orders table | `olist_orders` has the four date columns and `order_status` (`apps/api/app/db/olist.py:61-75`); indexes on `order_status` and `order_purchase_timestamp` (`:74`). On `data/olist.db` every missing date is NULL (0 empty strings). The stage query gives 8 / 6,493 / 99,441 for intent cases 2, 3 and 8, in about 40 ms (28 days) and 650 ms (all data) warm. | The SQL in spec §7 step 4 is confirmed. Tests also cover empty strings as missing (spec §5). |
| Backend test fixtures | `make_db` in `apps/api/tests/test_order_volume.py:21-45` inserts only id, customer, status and purchase time. `_create` (`:14-17`) builds a table from `TABLE_DEFS`. | T2 adds its own fixture in the new test file, inserting all four dates. The OV-01 tests are not changed. |
| Frontend API module | `fetchOrderVolume` (`apps/web/src/features/orders/api.ts`) catches network and JSON errors, rethrows aborts by name, and maps status and `code` to error kinds. `formatCount` gives `en-GB` thousands separators. | T4 follows the same pattern for `fetchFulfilmentStages` and reuses `formatCount`. |
| Order-volume section | `OrderVolume()` takes no props (`apps/web/src/features/orders/OrderVolume.tsx:19`); its effect (`:26`) calls `setData(result)` on success (`:34`); a rejected period keeps the last data (`:38-42`). | T6 adds the optional `onPeriodShown` call next to `setData(result)` only. |
| Overview page | `OverviewPage` returns `<OrderVolume />` (`apps/web/src/pages/OverviewPage.tsx:4-5`). | T6 adds the period state and `FulfilmentStages`. |
| Styles | `.card` (`apps/web/src/styles/app.css:218`), `.stat` with `dt`/`dd` (`:241-256`), `.notice--error` (`:301`). | T5 reuses these classes and adds only list and note styles. |
| Web tests | `stubFetch(...responses)` resolves one call per response; extra calls get `undefined` (`apps/web/tests/order-volume.test.tsx:50-58`). `BR1` renders `App` and expects exactly 3 buttons (`:490-499`). The AC-8 smoke test renders `App` with the real `fetch` (`apps/web/tests/smoke.test.tsx:8-10`). | After T6 both App-level tests also mount `FulfilmentStages`. Its extra `fetch` gets `undefined` or a network error, and shows the unavailable state; no button is added, so the outcome of both tests is unchanged (§12). |
| Known failure | `BR1` fails today: 4 buttons, expected 3, because the layout in `488dc6a` adds a Menu button. | Recorded in §4; spec OQ-S3 (§21). |
| Branch | On `feature/OV-01-order-volumes` at `488dc6a` ("implement OV-01"), which `main` does not have yet. Uncommitted: `constitution.md`, `.claude/skills/sdd/SKILL.md`, `docs/architecture.md`, `docs/domain.md`, `tasks/work/OV-02/`. | OV-02 needs OV-01's code, so its branch starts from `488dc6a` (A2). |

## 3. Assumptions

| ID | Assumption | Confirmed at Gate 3 |
|---|---|---|
| A1 | The section heading is "Fulfilment status" (spec OQ-S1) and the visibility decision in spec OQ-12 applies, although spec §6.2 and §9 still carry the v0.1 wording (§1). | ☐ |
| A2 | Work happens on a new branch `feature/OV-02-fulfilment-status`, created from `488dc6a` (stacked on OV-01, not on `main`). The uncommitted files listed in §2 stay in the working tree, untouched. | ☐ |
| A3 | Nothing is committed, pushed or opened as a pull request by the agent. Every change stays uncommitted for human review (sdd skill rule 5), so §14's commit column reads "—" and §17 lists the files per task. | ☐ |
| A4 | Commands run with `apps/api/.venv` instead of `uv`, which is not installed. | ☐ |
| A5 | `data/olist.db` stays as checked on 2026-12-28 (99,441 orders, latest 2018-10-17), so intent §13 cases 2, 3 and 8 give the stated counts. | ☐ |
| A6 | The App-level tests `BR1` and the AC-8 smoke test are not changed. With OV-02 they also mount the fulfilment section, which shows its unavailable state there because their `fetch` stubs give it no answer. | ☐ |
| A7 | ~~`docs/architecture.md` and `docs/domain.md` are proposed revisions awaiting review. OV-02 does not edit them.~~ Superseded by OQ-P2 (v0.9): OV-02 updates them in T7. | ☐ |
| A8 | Before T1, `BR1` has been fixed in a separate OV-01 change (OQ-S3, OQ-P4), and the §4 web baseline is re-run and recorded here with 32 passed / 0 failed. If it is not, T1 does not start. | ☐ |

## 4. Pre-flight baseline

Run on 2026-12-28, before any change, from the repository root.

| Check | Command | Result before changes |
|---|---|---|
| Working tree / branch | `git status --short`; `git branch --show-current` | Dirty: `constitution.md` and `.claude/skills/sdd/SKILL.md` staged as new; `docs/architecture.md` and `docs/domain.md` modified; `tasks/work/OV-02/intent.md` and `spec.md` new. On `feature/OV-01-order-volumes` at `488dc6a`. |
| Install | `npm ls --depth=0 --workspace apps/web`; `cd apps/api && .venv/Scripts/python.exe -m pip check` | Success: "No broken requirements found." Node v26.15.0, npm 11.21.3, Python 3.12.10. `npm run test:api` fails: "'uv' is not recognized as an internal or external command". |
| Lint | — | N/A — no linter is configured (constitution.md §4.4) |
| Tests (API) | `cd apps/api && .venv/Scripts/python.exe -m pytest -q` | 60 passed / 0 failed |
| Tests (web) | `npm run test:web` | 31 passed / 1 failed. The failure is `BR1: the overview page shows the order-volume section below the Supply Chain heading` (`tests/order-volume.test.tsx:499`: 4 buttons, expected 3). It is fixed separately before T1 (A8); the re-run result is recorded here then. **Re-run 2026-12-28 after the fix (OV-01 plan §18 row 2): 32 passed / 0 failed; typecheck exit 0.** |
| Typecheck | `npm run typecheck` | Success (exit 0) |
| Build | `npm run build:web` | Success: `dist/assets/index-*.js` 224.91 kB (gzip 70.60 kB), CSS 6.66 kB |
| Endpoint | `GET /api/orders/stages` | Does not exist (404) |

---

# Part B — Plan

## 5. Approach summary

The backend comes first, from the inside out:
- T1: the response models.
- T2: the stage rule and counting in the service, tested against small temporary databases. T2 also proves the stage total equals the OV-01 total.
- T3: the endpoint and its error mapping.

The frontend then follows the same order:
- T4: the request function.
- T5: the section component on its own.
- T6: the one-line hook in `OrderVolume`, and the page wiring.

The page is wired up last, so each piece passes its own tests before the overview mounts it. Docs (T7) and the full checks with the intent's evaluation cases (T8) come last. The backend goes first because every UI state depends on the contract in spec §6.1.

## 6. Milestones and checkpoints

| Milestone | Tasks | Exit criteria (all green) | Pause for human? |
|---|---|---|---|
| M1 — Backend endpoint | T1–T3 | `cd apps/api && .venv/Scripts/python.exe -m pytest -q` → 0 failed (60 baseline + the new tests); `GET /api/orders/stages` on `data/olist.db` gives intent case 2 | No |
| M2 — Overview UI | T4–T6 | `npm run test:web` → 0 failed, every new test passing; `npm run typecheck` → exit 0; `npm run build:web` → success | Yes: a human looks at the running overview before docs and final checks |
| M3 — Docs and release checks | T7–T8 | Every §16.2 check matches or beats §4; all nine intent §13 cases pass; the code review is done | Yes: Gate 4 |

## 7. Files to change

| File | Change | Purpose | Tasks |
|---|---|---|---|
| `apps/api/app/modules/orders/schemas.py` | modify | `StageCount`, `FulfilmentStages` (spec §6.1) | T1 |
| `apps/api/app/modules/orders/service.py` | modify | Stage constants and `stage_counts` (spec §7); existing functions unchanged | T2 |
| `apps/api/app/modules/orders/router.py` | modify | `GET /stages` and error mapping (spec §6.1, §8); `/volume` unchanged | T3 |
| `apps/api/tests/test_fulfilment_stages.py` | new | Service and API tests (§9) | T2, T3 |
| `apps/web/src/features/orders/api.ts` | modify | Types, labels, `fetchFulfilmentStages`, `FulfilmentStagesError`; existing exports unchanged | T4 |
| `apps/web/src/features/orders/FulfilmentStages.tsx` | new | The fulfilment section (spec §6.2) | T5 |
| `apps/web/src/styles/app.css` | modify | Stage list and note styles | T5 |
| `apps/web/src/features/orders/OrderVolume.tsx` | modify | Optional `onPeriodShown` prop | T6 |
| `apps/web/src/pages/OverviewPage.tsx` | modify | Shown-period state; render `FulfilmentStages` below `OrderVolume` | T6 |
| `apps/web/tests/fulfilment-stages.test.tsx` | new | UI tests (§9) | T4, T5, T6 |
| `CLAUDE.md` | modify | Working endpoints: add `GET /api/orders/volume` and `GET /api/orders/stages`; replace "plain JSX, no TypeScript" with TypeScript (OQ-P3) | T7 |
| `docs/architecture.md` | modify | Add `GET /api/orders/stages` beside `/api/orders/volume` (the registered paths, §A3/§A4) and the fulfilment section in §A2; update the test counts in §A8 (OQ-P2) | T7 |
| `docs/domain.md` | modify | Describe the fulfilment-status section and its stage rules (OV-02 BR6–BR10) as built; remove "Showing orders by stage" from §9 (OQ-P2) | T7 |
| `tasks/work/OV-02/plan.md` | modify | Part C evidence, `current_task`, handoff, change log | T1–T8 |
| `tasks/work/OV-02/spec.md` | modify | Change log entry (spec §15) | T7 |
| `tasks/work/OV-02/intent.md` | modify | Change log entry (intent §16) | T7 |

No dependency is added.

## 8. Task breakdown

All commands run in Git Bash. `apps/api` commands run from `apps/api`; all others from the repository root.

| # | Task | Spec/intent refs | Files | Depends on | Verification command + expected result | Done |
|---|---|---|---|---|---|---|
| T1 | Add `StageCount` (`stage`: one of the five keys, `orders`: int) and `FulfilmentStages` (`period: Period`, `is_default_period`, `latest_order_date`, `total`, `stages`). | spec §6.1; S1, S2, BR6 | `schemas.py` | — | `.venv/Scripts/python.exe -c "from app.modules.orders.schemas import FulfilmentStages; print(sorted(FulfilmentStages.model_fields))"` → `['is_default_period', 'latest_order_date', 'period', 'stages', 'total']` |☑ |
| T2 | Write the service tests first, then add `STAGES` (the five keys in BR6 order) and `stage_counts(db, start, end)` per spec §7 steps 1–5. All values are bound, including the two status values; "recorded" means not NULL and not `''`. | spec §7; S1, S2, S4; BR5–BR10; AC-9–AC-11, AC-14, AC-18, AC-19 | `service.py`, `test_fulfilment_stages.py` | T1 | `.venv/Scripts/python.exe -m pytest tests/test_fulfilment_stages.py -q -k "service"` → all selected pass, 0 failed (at least 12 tests); `.venv/Scripts/python.exe -m pytest tests/test_order_volume.py -q` → unchanged, all pass |☑ |
| T3 | Write the API tests first, then add `GET /stages` with optional `start` and `end` dates, `get_db` and `response_model=FulfilmentStages`. Map `PeriodIncomplete` and `PeriodStartAfterEnd` to 422 and `OrderDataUnavailable` to 503, with `{"detail": {"code", "message"}}`, as `/volume` does. | spec §4, §6.1, §8; BR3, BR4 | `router.py`, `test_fulfilment_stages.py` | T2 | `.venv/Scripts/python.exe -m pytest -q` → 0 failed (60 baseline + new); `.venv/Scripts/python.exe -c "from fastapi.testclient import TestClient; from app.main import app; b = TestClient(app).get('/api/orders/stages').json(); print(b['period'], b['total'], [(s['stage'], s['orders']) for s in b['stages']])"` → `{'start': '2018-09-20', 'end': '2018-10-17', 'days': 28} 8 [('awaiting_approval', 0), ('with_seller', 0), ('with_carrier', 0), ('delivered', 0), ('cancelled', 8)]` |☑ |
| T4 | Write the tests first, then add to `api.ts`: the `FulfilmentStages` and `StageKey` types, `STAGE_LABELS` (BR6 names), `FulfilmentStagesError` (kind `"unavailable"`), and `fetchFulfilmentStages(period?, signal?)` calling the relative `/api/orders/stages`. Any non-2xx, network or JSON failure maps to `"unavailable"`; an abort is rethrown unchanged. | spec §6.1, §6.2, §8; BR6; AC-16 | `api.ts`, `fulfilment-stages.test.tsx` | T3 | `npm run test:web -- tests/fulfilment-stages.test.tsx -t "api"` → all selected pass, 0 failed; `npm run typecheck` → exit 0 |☑ |
| T5 | Write the tests first, then add `FulfilmentStages({ period })` and its styles. It covers: <br>• the request rules (default period when none is given; refetch only for a different period; abort older requests) <br>• loading (`aria-busy`, last counts kept and dimmed) <br>• error: only "Fulfilment status is not available right now.", with `role="alert"` <br>• success: heading "Fulfilment status", a `dl` of the five BR6 names and counts, then the note "Olist does not record when an order was cancelled, so cancelled and unavailable orders are counted as Cancelled by their status." <br>• no interactive elements | spec §6.2, §10; S1–S3; AC-9, AC-11, AC-12, AC-15, AC-16, AC-20 | `FulfilmentStages.tsx`, `app.css`, `fulfilment-stages.test.tsx` | T4 | `npm run test:web -- tests/fulfilment-stages.test.tsx -t "section"` → all selected pass, 0 failed |☑ |
| T6 | Add the optional `onPeriodShown` prop to `OrderVolume`, called with `data.period` after each successful response and never on a rejected period. Make `OverviewPage` hold the shown period and render `FulfilmentStages` below `OrderVolume`. Write the integration tests first. | spec §4, §6.2; BR3, BR5; AC-10, AC-17 | `OrderVolume.tsx`, `OverviewPage.tsx`, `fulfilment-stages.test.tsx` | T5 | `npm run test:web` → 0 failed (including `BR1` and the AC-8 smoke test, unchanged); `npm run typecheck` → exit 0; `npm run build:web` → success |☑ |
| T7 | Update the project docs listed in §19, as widened by OQ-P2 and OQ-P3. | §19 | `CLAUDE.md`, `docs/architecture.md`, `docs/domain.md`, `intent.md`, `spec.md`, `plan.md` | T6 | `grep -n "GET /api/orders/volume" CLAUDE.md` and `grep -n "GET /api/orders/stages" CLAUDE.md docs/architecture.md` → a match in each; `grep -n "plain JSX" CLAUDE.md` → none; `grep -n "Showing orders by stage" docs/domain.md` → none; §19 boxes ticked; docs reviewed against §17 | ☑ |
| T8 | Run the full quality gates and the intent evaluation cases, check the running app by hand, read the full diff, and run the `code-review` skill on it (`security-review` too, as the change adds SQL). | §16; intent §13; constitution.md §4.4–4.5 | — | T7 | All §16.2 checks match or beat §4; all intent §13 cases pass; review findings fixed or routed back (§18) | ☑ |

**T2 detail**

| Field | Value |
|---|---|
| Goal | One rule assigns every order exactly one stage, and the stage total always equals the OV-01 total. |
| Steps | 1. In the new test file, add a fixture that builds `olist_orders` from `TABLE_DEFS` with all four dates. 2. Write the service tests in §9 (names start `test_service_` and the AC or BR ID). 3. Add `STAGES` and `stage_counts`, reusing `validate_period`, `latest_order_date`, `resolve_periods` and `_day_after`. 4. Run both test files. |
| Done when | The two T2 commands give their expected results. |
| Rollback | Revert `service.py` to its baseline content and delete `test_fulfilment_stages.py`. |

**T5 detail**

| Field | Value |
|---|---|
| Goal | The section shows the right state for each response, with only the decided wording, and nothing in it can be clicked or focused. |
| Steps | 1. Write the UI tests in §9 with `stubFetch`-style mocks. 2. Build the component from `fetchFulfilmentStages`, `STAGE_LABELS` and `formatCount`. 3. Add `.fulfilment-stages` list and note styles in `app.css`, using existing theme tokens only. |
| Done when | The T5 command gives its expected result. |
| Rollback | Delete `FulfilmentStages.tsx` and revert `app.css`; nothing else uses them before T6. |

**T8 detail**

| Field | Value |
|---|---|
| Goal | Evidence for Gate 4. |
| Steps | 1. Run every §16.2 check and compare with §4. <br>2. Intent §13 cases: <br>• cases 1, 4 and 7 by the fixture tests <br>• case 2 by `/api/orders/stages` on `data/olist.db` (default period) <br>• case 3 by `?start=2018-08-01&end=2018-08-28` → 0 / 23 / 47 / 6,340 / 83, total 6,493, the same as `/api/orders/volume` <br>• case 8 by `?start=2016-09-04&end=2018-10-17` → 5 / 618 / 1,114 / 96,470 / 1,234, total 99,441 <br>• case 5 by the unavailable tests <br>• case 6 by the full suites <br>• case 9 by the AC-20 test and by hand <br>3. Run the app (`uvicorn` + `npm run dev:web`): look at the default period, change the period and see both sections follow, click a stage and see nothing happen. Then stop both servers. <br>4. `git diff` and `git status`: unrelated changes, secrets, debug code, unbound SQL. <br>5. Run the `code-review` and `security-review` skills on the uncommitted diff; record each finding and the stage it went back to. |
| Done when | §16.1–§16.3 are filled in with actual results, every row passes, and every review finding is resolved or routed back. |
| Rollback | N/A — no code changes, except fixes for review findings, each logged in §14. |

## 9. Test plan (Acceptance-to-evidence map)

Every intent AC, business rule and error case maps to a test. Pytest names start with `test_` plus the ID, with an `"AC-<n>: "` or `"BR<n>: "` docstring, as in `apps/api/tests/test_order_volume.py`. Vitest names start with the ID.

| AC/rule | Test file | Test name | Level | Task | Fixtures |
|---|---|---|---|---|---|
| AC-9 | `apps/api/tests/test_fulfilment_stages.py` | `test_service_ac9_counts_orders_placed_in_period_by_stage` — "AC-9: counts only the orders placed in the period, in their stage" | integration | T2 | Temporary DB: one order per stage inside the period, others just before and after |
| AC-9 | `apps/web/tests/fulfilment-stages.test.tsx` | "AC-9 section: shows each stage's count for the period" | UI | T5 | Stubbed `fetch`: the case 3 response |
| AC-10 | `apps/api/tests/test_fulfilment_stages.py` | `test_service_ac10_total_equals_order_volume_total` — "AC-10: for several periods, total = sum of stages = order_volume total" | integration | T2 | Same DB, default and three explicit periods, including one day and one with no orders |
| AC-10 | `apps/web/tests/fulfilment-stages.test.tsx` | "AC-10 overview: the stages follow the period shown by the order-volume section" | UI | T6 | `fetch` routed by URL; period changed through the date fields |
| AC-11 | `apps/api/tests/test_fulfilment_stages.py` | `test_service_ac11_every_stage_returned_with_zero` — "AC-11: all five stages are returned, 0 where there are none, also for an empty period" | integration | T2 | DB with orders in one stage only; a period with none |
| AC-11 | `apps/web/tests/fulfilment-stages.test.tsx` | "AC-11 section: a stage with no orders shows 0 and is not hidden" | UI | T5 | Response with four zeros (case 2) |
| AC-12 | `apps/web/tests/fulfilment-stages.test.tsx` | "AC-12 section: each stage shows its name and count as text, in BR6 order" | UI | T5 | Case 3 response |
| AC-14 | `apps/api/tests/test_fulfilment_stages.py` | `test_service_ac14_missing_later_date_stays_in_last_known_stage` — "AC-14: e.g. 'delivered' with a carrier date and no delivery date → with_carrier" | integration | T2 | Orders with partial dates (case 4) |
| AC-15 | `apps/web/tests/fulfilment-stages.test.tsx` | "AC-15 section: the cancellation note is shown with the counts" | UI | T5 | Any success response |
| AC-16 | `apps/web/tests/fulfilment-stages.test.tsx` | "AC-16 section: 503, other errors and network failure show only the unavailable message" | UI | T5 | 503 response; 500 response; rejected `fetch` |
| AC-16 | `apps/web/tests/fulfilment-stages.test.tsx` | "AC-16 api: non-2xx, network and JSON failures map to unavailable; abort is rethrown" | unit | T4 | Stubbed `fetch` |
| AC-16 | `apps/api/tests/test_fulfilment_stages.py` | `test_api_unavailable_when_database_missing`, `test_api_unavailable_when_table_missing`, `test_api_unavailable_when_no_orders` | integration | T3 | Missing path; DB without `olist_orders`; empty table |
| AC-17 | `apps/api/tests/test_order_volume.py`, `apps/api/tests/test_smoke.py`, `apps/web/tests/order-volume.test.tsx`, `apps/web/tests/smoke.test.tsx` | Existing tests, unchanged | integration / UI | T2, T3, T6, T8 | Existing |
| AC-17 | `apps/web/tests/fulfilment-stages.test.tsx` | "AC-17 order volume: onPeriodShown is called with the shown period, and not for a rejected period; without the prop nothing changes" | UI | T6 | Stubbed `fetch` |
| AC-18 | `apps/api/tests/test_fulfilment_stages.py` | `test_service_ac18_canceled_and_unavailable_are_cancelled_whatever_dates` — "AC-18: canceled with a delivery date, canceled with no dates, unavailable with an approval date → cancelled" | integration | T2 | Case 7 orders |
| AC-19 | `apps/api/tests/test_fulfilment_stages.py` | `test_service_ac19_furthest_recorded_stage_decides` — "AC-19: each BR9 branch; dates out of sequence; status ignored; '' counts as missing" | integration | T2 | Orders per branch, plus a carrier date earlier than the approval date |
| AC-20 | `apps/web/tests/fulfilment-stages.test.tsx` | "AC-20 section: no link, button or focusable element; clicking a stage changes nothing" | UI | T5 | Case 3 response |
| BR3 | `apps/web/tests/fulfilment-stages.test.tsx` | "BR3 overview: the overview shows the fulfilment section below the order-volume section" | UI | T6 | `fetch` routed by URL |
| BR4 | `apps/api/tests/test_fulfilment_stages.py` | `test_api_br4_unknown_query_parameters_do_not_filter` — "BR4: a status parameter is ignored; all five stages are returned" | integration | T3 | Temporary DB |
| BR6 | `apps/api/tests/test_fulfilment_stages.py` | `test_service_br6_stages_in_order` — "BR6: exactly the five keys, in order" | integration | T2 | Any DB |
| BR10 | `apps/api/tests/test_fulfilment_stages.py` | `test_service_br10_stage_at_end_of_data` — "BR10: an order delivered after the period's end counts as delivered" | integration | T2 | Order placed in the period, delivered later |
| spec §7 step 1, §8 | `apps/api/tests/test_fulfilment_stages.py` | `test_api_start_after_end_is_rejected`, `test_api_period_incomplete_is_rejected`, `test_api_invalid_date_is_rejected` | integration | T3 | Temporary DB |
| spec §6.1 | `apps/api/tests/test_fulfilment_stages.py` | `test_api_default_period_matches_volume`, `test_api_explicit_period` | integration | T3 | Temporary DB |
| spec §6.2 | `apps/web/tests/fulfilment-stages.test.tsx` | "section: loading marks busy and keeps the last counts"; "section: an older answer never replaces a newer one"; "section: the same period sends no new request" | UI | T5 | Pending and ordered promises |
| Intent §13 cases 2, 3, 8 | manual (TestClient on `data/olist.db`) | T3 command and T8 step 2 | manual | T3, T8 | `data/olist.db` (A5) |
| Intent §13 case 9 | running app | Click, tap and Enter on a stage | manual | T8 | Running app |

**Regression:** the 60 API tests and all 32 web tests, `BR1` included once fixed (A8), must still pass, unchanged. T6 and T8 rerun everything with typecheck and build, and compare with §4.

## 10. Environment and commands

| Purpose | Command | Run from |
|---|---|---|
| Install | Nothing to install: the venv passes `pip check`, and the web packages are present (§4). `uv` is not available (A4). | — |
| Run | `.venv/Scripts/python.exe -m uvicorn app.main:app --reload` (API, port 8000); `npm run dev:web` (web, port 5173 or the next free one) | `apps/api`; repository root |
| Single test | `.venv/Scripts/python.exe -m pytest tests/test_fulfilment_stages.py -q -k ac18` (API); `npm run test:web -- tests/fulfilment-stages.test.tsx -t "AC-20"` (web) | `apps/api`; repository root |
| Full tests | `.venv/Scripts/python.exe -m pytest -q` (API); `npm run test:web`; `npm run typecheck` | `apps/api`; repository root |
| Lint | N/A — no linter is configured | — |
| Build | `npm run build:web` | repository root |
| Reset data | `.venv/Scripts/python.exe -m app.db.importer` (only with a human's go-ahead, §13) | `apps/api` |

## 11. Rollout and rollback

| Aspect | Approach |
|---|---|
| Branch/PR strategy | New branch `feature/OV-02-fulfilment-status` from `488dc6a` (A2). The agent leaves all changes uncommitted (A3). The human commits, pushes and opens the pull request after review. It should target `main` only after OV-01 is merged, or target the OV-01 branch. |
| Feature flag | None — the section is new, read-only and asked for on the overview. |
| Data migration order | None — no stored data changes (spec §5). |
| Rollback steps | Before commit: `git restore` the §7 files that were modified, and delete the new ones (`test_fulfilment_stages.py`, `FulfilmentStages.tsx`, `fulfilment-stages.test.tsx`). After commit: `git revert`. `data/olist.db` is never written. |
| Local data reset impact | None. |

## 12. Delivery risks

| Risk | Likelihood | Impact | Mitigation / early warning |
|---|---|---|---|
| The App-level tests (`BR1`, AC-8 smoke) now also mount `FulfilmentStages`, whose extra `fetch` call gets `undefined` or a network error. An unhandled rejection or a console error could fail the run. | Medium | Medium | `fetchFulfilmentStages` catches every non-abort failure (T4 tests it with an `undefined` response). T6 checks that the full run shows no unhandled error. If one appears, stop and log a deviation rather than change those tests (A6). |
| The `BR1` fix (A8) changes the OV-01 tests or files that OV-02 builds on. | Medium | Low | T1 starts only after the re-run baseline is recorded in §4; T6 compares with that baseline. |
| The fulfilment section requests the default period, then the OV-01 section reports the same period, so it requests again. | Medium | Low | The "same period sends no new request" test (§9) catches it: the period is compared by start and end. |
| `data/olist.db` changes before T8, so the case 2, 3 and 8 counts no longer match. | Low | Medium | §13 forbids rebuilding it; T8 checks the order count (99,441) first. |
| Being stacked on an unmerged OV-01 branch, OV-02 may need rebasing if OV-01 changes in review. | Medium | Low | The only shared file touched is `OrderVolume.tsx`, with one additive prop. |

## 13. Agent execution guardrails

| Guardrail | Rule | Example value |
|---|---|---|
| Allowed commands | The commands in §10; read-only `git` commands (`status`, `diff`, `log`, `show`); `git switch -c feature/OV-02-fulfilment-status` once, at the start of T1. | Commands listed in §10; read-only version-control commands. |
| Forbidden actions | `git add`, `git commit`, `git push`, `gh pr create`, or any other git write except the branch creation; rebuilding or editing `data/olist.db` or `data/raw/`; editing `.env`; calling the OpenAI API; publishing; deploying; editing files outside §7. | Force push; deleting data; publishing packages; deploying; editing files outside §7. |
| May add dependencies? | No. | No, unless listed in §7 and approved at Gate 3. |
| Commit policy | None: the agent never commits (A3). §17 records the files changed per task. | One commit per task, message prefixed with the task ID. |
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
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika  | 2026-12-28 | v0.2 |

On approval the human sets status: `plan-approved`.

---

# Part C — Execution and verification

## 14. Progress log

| Date/time | Task | Outcome | Result | Commit |
|---|---|---|---|---|
| 2026-12-28 | T1 | `StageCount`, `FulfilmentStages` and `StageKey` added to `schemas.py`. Verification printed `['is_default_period', 'latest_order_date', 'period', 'stages', 'total']`. | ☑ Pass ☐ Fail | — |
| 2026-12-28 | T2 | Tests written first: `test_fulfilment_stages.py -k service` → 34 failed (no `stage_counts`). Then `STAGES`, `CANCELLED_STATUSES` and `stage_counts` added; OV-01 functions unchanged. → 34 passed; `test_order_volume.py` → 38 passed (unchanged). | ☑ Pass ☐ Fail | — |
| 2026-12-28 | T3 | API tests written first: `-k api` → 11 failed (no route). Then `GET /stages` added. Full API run → 105 passed / 0 failed (60 baseline + 45 new). Live `data/olist.db`: `{'start': '2018-09-20', 'end': '2018-10-17', 'days': 28} 8 [('awaiting_approval', 0), ('with_seller', 0), ('with_carrier', 0), ('delivered', 0), ('cancelled', 8)]` — as expected. | ☑ Pass ☐ Fail | — |
| 2026-12-28 | T4 | Tests written first: `-t "api"` → 6 failed (`fetchFulfilmentStages is not a function`). Then types, `STAGE_LABELS`, `FulfilmentStagesError` and `fetchFulfilmentStages` added to `api.ts`; existing exports unchanged. → 6 passed; typecheck exit 0. | ☑ Pass ☐ Fail | — |
| 2026-12-28 | T5 | Tests written before the component, but not run against its absence (the import would fail the whole file). `FulfilmentStages.tsx` and `.fulfilment*` styles added. `-t "section"` → 13 passed; typecheck exit 0. | ☑ Pass ☐ Fail | — |
| 2026-12-28 | T6 | Tests written first: `-t "OverviewPage"` → 4 failed, 1 passed (the failure case already held). Then optional `onPeriodShown` (read through a ref) in `OrderVolume.tsx`, and `OverviewPage` wiring. Full web run → 56 passed / 0 failed (32 existing, `BR1` and AC-8 smoke unchanged, + 24 new), no warnings or unhandled errors; typecheck exit 0; build success (JS 227.05 kB, gzip 71.14 kB; CSS 7.02 kB). | ☑ Pass ☐ Fail | — |
| 2026-12-28 | T7 | M2 signed off by Devika. `GET /api/orders/stages` added to CLAUDE.md (`grep` → line 7); intent v0.5 and spec v0.6 change-log entries added; §19 ticked except the two N/A docs (OQ-P2 open). | ☑ Pass ☐ Fail | — |
| 2026-12-28 | T8 | Final checks: API 105 passed; web 56 passed; typecheck exit 0; build success. Intent cases 2, 3, 8 on `data/olist.db` match exactly and equal `/api/orders/volume` totals. Diff read: no debug code, secrets or unbound SQL. `code-review`: 3 findings (§18 rows 1–3). Rows 1–2 fixed test-first (2 new tests failed, then passed): web 58 passed / 0 failed; typecheck exit 0. Row 3 sent back to the spec (OQ-S6). `security-review`: no findings. | ☑ Pass ☐ Fail (after OQ-S6, below) | — |
| 2026-12-28 | T7 (widened) | OQ-P2, OQ-P3 answered; plan v0.9 approved by Devika. CLAUDE.md: `/api/orders/volume` and `/api/orders/stages` listed, "plain JSX" replaced with TypeScript. `docs/architecture.md`: four paths, the fulfilment section, the stages request flow, test counts 105 / 58. `docs/domain.md`: new §5a (fulfilment status), §1, §6, §7 updated, "Showing orders by stage" removed from §9. Verification greps: as expected. | ☑ Pass ☐ Fail | — |
| 2026-12-28 | T8 (re-run) | OQ-S6 answered (a): no code change. Re-run after T7: API 105 passed / 0 failed; web 58 passed / 0 failed; typecheck exit 0; build success (JS 227.04 kB, gzip 71.14 kB). Docs read against §17. | ☑ Pass ☐ Fail | — |

## 15. Milestone sign-offs

| Milestone | Exit criteria met | Evidence | Signed off by | Date |
|---|---|---|---|---|
| M1 | ☑ | §14 rows T1–T3: API 105 passed / 0 failed; intent case 2 on `data/olist.db` | agent: exit criteria met | 2026-12-28 |
| M2 | ☑ | §14 rows T4–T6: web 56 passed / 0 failed; typecheck exit 0; build success; running overview checked by Devika | Devika ("M2 ok", in session) | 2026-12-28 |
| M3 | ☑ | §14 T7–T8 rows; §16.1–16.3 all pass; code review (§18 rows 1–3) and security review (no findings) done | agent: exit criteria met; human sign-off is Gate 4 (Shruthy) | 2026-12-28 |

## 16. Verification evidence

### 16.1 Acceptance criteria results

| AC | Test (from §9) | Result | Evidence |
|---|---|---|---|
| AC-9 | §9 AC-9 rows | ☑ Pass ☐ Fail | `test_service_ac9…` and "AC-9 section" pass; cases 3 and 8 on `data/olist.db` |
| AC-10 | §9 AC-10 rows | ☑ Pass ☐ Fail | `test_service_ac10…` and "AC-10 overview" pass; totals 8 / 6,493 / 99,441 = `/api/orders/volume` |
| AC-11 | §9 AC-11 rows | ☑ Pass ☐ Fail | `test_service_ac11…` and "AC-11 section" pass; case 2 shows four zeros |
| AC-12 | §9 AC-12 row | ☑ Pass ☐ Fail | "AC-12 section" passes |
| AC-14 | §9 AC-14 row | ☑ Pass ☐ Fail | `test_service_ac14…` passes |
| AC-15 | §9 AC-15 row | ☑ Pass ☐ Fail | "AC-15 section" passes |
| AC-16 | §9 AC-16 rows | ☑ Pass ☐ Fail | API unavailable tests and "AC-16 section/api" pass |
| AC-17 | §9 AC-17 rows | ☑ Pass ☐ Fail | Existing suites pass unchanged (API 105, web 58 incl. `BR1` and AC-8) |
| AC-18 | §9 AC-18 row | ☑ Pass ☐ Fail | `test_service_ac18…` passes |
| AC-19 | §9 AC-19 row | ☑ Pass ☐ Fail | `test_service_ac19…` passes |
| AC-20 | §9 AC-20 row and manual check | ☑ Pass ☐ Fail | "AC-20 section" passes; clicking checked by Devika at M2 |

### 16.2 Final quality gates

| Check | Command | Before (§4) | After | Regression? |
|---|---|---|---|---|
| Lint | — | N/A | N/A | — |
| Tests (API) | `.venv/Scripts/python.exe -m pytest -q` | 60 passed / 0 failed | 105 passed / 0 failed | No |
| Tests (web) | `npm run test:web` | 32 passed / 0 failed (after the A8 fix; 31 / 1 before it) | 58 passed / 0 failed (after the review fixes) | No |
| Typecheck | `npm run typecheck` | exit 0 | exit 0 | No |
| Build | `npm run build:web` | success | success after the review fixes: JS 227.04 kB (gzip 71.14 kB), CSS 7.02 kB | No |
| Manual check of the running app | §10 Run | N/A | Devika checked the running overview at M2. Agent: through Vite (port 5174) `/api/orders/stages?start=2018-08-01&end=2018-08-28` → case 3 counts; `/api/health` ok | No |

### 16.3 Intent test evaluation cases

| Case (intent §13) | Ideal output | Actual output | Result |
|---|---|---|---|
| 1 | Awaiting approval 1, With seller 1, With carrier 1, Delivered 1, Cancelled 1; total 5 | `test_service` case-1 fixture test passes | ☑ Pass ☐ Fail |
| 2 | Cancelled 8, the other four 0 and visible; total 8 | default: [0, 0, 0, 0, 8], total 8 = volume 8 | ☑ Pass ☐ Fail |
| 3 | 0 / 23 / 47 / 6,340 / 83; total 6,493 = OV-01 total | [0, 23, 47, 6,340, 83], total 6,493 = volume 6,493 | ☑ Pass ☐ Fail |
| 4 | "delivered" with a carrier date and no delivery date → With carrier | `test_service_ac14…` passes | ☑ Pass ☐ Fail |
| 5 | The unavailable message, no counts | unavailable tests pass | ☑ Pass ☐ Fail |
| 6 | OV-01, health and dataset unchanged | existing suites pass; `/api/health` ok; `/api/dataset` 200 | ☑ Pass ☐ Fail |
| 7 | Cancelled 2, Delivered 1 | `test_service_ac18…`/`ac19…` pass | ☑ Pass ☐ Fail |
| 8 | 5 / 618 / 1,114 / 96,470 / 1,234; total 99,441 | [5, 618, 1,114, 96,470, 1,234], total 99,441 = volume | ☑ Pass ☐ Fail |
| 9 | Clicking, tapping or pressing Enter on a stage opens nothing | "AC-20 section" passes; checked by Devika at M2 | ☑ Pass ☐ Fail |

## 17. Files actually changed

| File | Change | In §7? | Deviation (§18 #) |
|---|---|---|---|
| `apps/api/app/modules/orders/schemas.py` | modify | Yes | — |
| `apps/api/app/modules/orders/service.py` | modify | Yes | — |
| `apps/api/app/modules/orders/router.py` | modify | Yes | — |
| `apps/api/tests/test_fulfilment_stages.py` | new | Yes | — |
| `apps/web/src/features/orders/api.ts` | modify | Yes | — |
| `apps/web/src/features/orders/FulfilmentStages.tsx` | new | Yes | — |
| `apps/web/src/styles/app.css` | modify | Yes | — |
| `apps/web/src/features/orders/OrderVolume.tsx` | modify | Yes | — |
| `apps/web/src/pages/OverviewPage.tsx` | modify | Yes | — |
| `apps/web/tests/fulfilment-stages.test.tsx` | new | Yes | — |
| `apps/web/tests/order-volume.test.tsx` | modify | No: OV-01's file, changed before T1 | OV-01 plan §18 row 2 (A8) |
| `CLAUDE.md` | modify (T7) | Yes | — |
| `tasks/work/OV-02/intent.md`, `spec.md` | modify (T7) | Yes | — |
| `apps/web/src/features/orders/FulfilmentStages.tsx`, `apps/web/tests/fulfilment-stages.test.tsx` | modify again (T8 review fixes) | Yes | §18 rows 1–2 |
| `docs/architecture.md`, `docs/domain.md` | modify (T7, widened) | Yes (from v0.9) | §18 row 4 |

## 18. Deviations

| # | Date | Deviation | Type | Reason | Approved by |
|---|---|---|---|---|---|
| 1 | 2026-12-28 | Code review (T8), finding 1: returning to the period already on screen while another request is in flight aborts that request and returns early, leaving the section `loading` (dimmed, `aria-busy`) for good. Fix: set `ready` in the early-return branch; regression test added. | minor (review finding → diff) | A defect in the code (constitution.md §4.5.2) | — |
| 2 | 2026-12-28 | Code review (T8), finding 2: after a failed request, the same period reported again by the order-volume section is not requested again (the effect depends on the start/end strings only), contrary to spec §6.2 ("a period that differs from the one it shows"). Fix: the effect depends on the reported `period` object; the `samePeriod` check still prevents repeat requests; regression test added. | minor (review finding → diff) | A defect in the code | — |
| 3 | 2026-12-28 | Code review (T8), finding 3: when the order-volume section fails for a new period, the fulfilment section keeps the previous period's counts, undimmed, with no period shown. Spec §6.2 defines only the rejected-period case. | behaviour → spec (spec §13 OQ-S6) | Unclear behaviour (constitution.md §4.5.2); not fixed in the diff. Answered (a): the behaviour stays and is written into spec §6.2 (v0.8). | Devika, 2026-12-28 |
| 4 | 2026-12-28 | T7 widened: CLAUDE.md also lists `/api/orders/volume` and drops "plain JSX"; `docs/architecture.md` and `docs/domain.md` are added to §7 and updated. A7 ("OV-02 does not edit them") no longer holds. | task change → plan-review | Devika's answers to OQ-P2 and OQ-P3 | Devika (answers), pending Gate 3 re-approval |
| 5 | 2026-12-28 | Made by OV-03 (plan OV-03 T6): in `apps/web/tests/fulfilment-stages.test.tsx`, the BR3 test checks that the first two sections are order volume then fulfilment instead of expecting exactly 2 sections, and `routedFetch` answers paths other than `/api/orders/volume` and `/api/orders/stages` with 404 instead of a stages body. OV-02's code is unchanged. | test change (another feature's tests, constitution.md §4.3.4) | OV-03 adds a third section to the overview (OV-03 BR11), so BR3's exact count no longer holds and `/api/orders/delivery` would receive a stages body | Devika, 2026-12-28 (OV-03 plan §21 OQ-P2) |

Review findings are recorded here too, with the stage each went back to: diff, plan, spec or intent (constitution.md §4.5).

## 19. Documentation impact

- [x] CLAUDE.md: `GET /api/orders/volume` and `GET /api/orders/stages` in "Working endpoints"; frontend described as TypeScript (OQ-P3).
- [x] docs/architecture.md: the stages endpoint (four paths), the fulfilment section, its request flow and the test counts 105 / 58 (OQ-P2).
- [x] docs/domain.md: new §5a (fulfilment status and its stage rules); §§1, 6, 7 updated; "Showing orders by stage" removed from §9 (OQ-P2).
- [x] Intent change log (intent §16): entry added (v0.5).
- [x] Spec change log (spec §15): entry added (v0.6).

## 20. Session handoff

| Field | Value |
|---|---|
| Last completed task | T8 |
| Next task | None: Gate 4 (release approver Shruthy) after the human commits, pushes and opens the pull request |
| Working tree state | Uncommitted on `feature/OV-02-fulfilment-status`: `CLAUDE.md`, `docs/architecture.md`, `docs/domain.md`, `FulfilmentStages.tsx`, `fulfilment-stages.test.tsx`, `tasks/work/OV-02/*` (some parts staged by the user); untracked `tasks/work/OV-03/`. The OV-02 code itself was committed by the user in `3bed91e`, together with `constitution.md`, the sdd skill and the docs revisions. |
| Failing checks | None (API 105, web 58, typecheck 0, build success) |
| Notes | `pr: null`: set it when the pull request link is given. OV-03 waits for this plan to be `in-review` (OV-03 plan §21 OQ-P3), which it now is. Open, non-blocking: OQ-S5 (versioning). |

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
| OQ-S3 (spec) | The web test `BR1` already fails (§4). Proposed: leave it unchanged and treat it as a known failure in OV-02. Fixing an OV-01 test is outside OV-02's scope (constitution.md §4.3.4). Or should it be fixed first, separately? | It decides the expected result of T6 and T8 and the regression rule in §9. | blocking | Agent / 2026-12-28 | Technical reviewer | answered | Devika, 2026-12-28: fix it first, separately. OV-02 stops at Gate 3 until `BR1` is fixed in a separate OV-01 change; OV-02 then expects every web test to pass. → A8, OQ-P4, §§6, 8, 9, 12. |
| OQ-P1 | Who are the plan approver (Gate 3, technical reviewer) and the release approver (Gate 4)? Both fields are blank because no one was named. | Gates 3 and 4 cannot be recorded without them. | blocking | Agent / 2026-12-28 | Technical reviewer | answered | Devika, 2026-12-28: plan approver Devika; release approver Shruthy (set in the front matter by Devika). |
| OQ-P2 | `docs/architecture.md` and `docs/domain.md` are uncommitted proposed revisions. Should OV-02 add its endpoint and stage rules to them, or leave them for the reviewers of those revisions? Proposed: leave them (A7). | §19 and T7. | non-blocking: does not change the code; needed before Gate 4 | Agent / 2026-12-28 | Technical reviewer | answered | Devika, 2026-12-28: yes, OV-02 adds its endpoint and stage rules to `docs/architecture.md` and `docs/domain.md`. → §7, T7, §19, §18 row 4; A7 superseded. |
| OQ-P3 | CLAUDE.md lists only `/api/health` and `/api/dataset` as working endpoints, and says the frontend is plain JSX. OV-01's own doc task (OV-01 plan T10) is unticked. Should T7 also add `/api/orders/volume` and fix the JSX line, or only add OV-02's endpoint? Proposed: only OV-02's endpoint. | The size of T7. | non-blocking: docs only; needed before Gate 4 | Agent / 2026-12-28 | Technical reviewer | answered | Devika, 2026-12-28: yes, T7 also adds `/api/orders/volume` and fixes the JSX line in CLAUDE.md. → §7, T7, §19, §18 row 4. |
| OQ-P4 | Blocker: `BR1` (`apps/web/tests/order-volume.test.tsx:490-499`) must be fixed in a separate OV-01 change, and the web baseline re-run with 32 passed / 0 failed (A8). Who makes that change, and under which OV-01 record (OV-01 plan §18)? | Gate 3 waits for it (OQ-S3). | blocking | Agent / 2026-12-28 | Technical lead | answered | Devika, 2026-12-28: the agent makes it, under OV-01 plan §18 row 2 (scoped to the order-volume section). Done; web tests 32 passed / 0 failed. |
| OQ-S6 (spec) | Review finding 3 (§18 row 3): when the order-volume section fails for a new period, should the fulfilment section keep the last counts (as today), show the unavailable message, or show its counts dimmed? See spec §13. | It decides T8's last fix; constitution.md §2.2 (truthful figures). | blocking | Agent / 2026-12-28 | Technical lead | answered | Devika, 2026-12-28: (a) keep the last counts, and write that into the spec. Recorded in spec §13 and §6.2. No code change; §18 row 3 closed. |
| OQ-S5 (spec) | Should approved artifacts move to version 1.0? | Version numbering only. | non-blocking: does not change the plan | Agent / 2026-12-28 | Product owner | open | |

## 22. References

| Reference | Used for |
|---|---|
| [intent.md](intent.md), [spec.md](spec.md) | Requirements, rules, contracts and decisions. |
| constitution.md | Stack, SQL, error shape, workflow, completion checks, open questions. |
| `.claude/skills/sdd/SKILL.md` | No commits or pushes; review steps; end-of-turn report. |
| CLAUDE.md | Commands and the `/api` router. |
| docs/architecture.md | Request flow (§A4) and verification commands (§A8). |
| [tasks/work/OV-01/plan.md](../OV-01/plan.md) | Task, test and command patterns. |
| `apps/api/app/modules/orders/`, `apps/web/src/features/orders/`, `apps/web/src/pages/OverviewPage.tsx` | The code that OV-02 extends (§2). |
| `apps/api/tests/test_order_volume.py`, `apps/web/tests/order-volume.test.tsx`, `apps/web/tests/smoke.test.tsx` | Test patterns and the regression suite. |
| `data/olist.db` | Counts and timings checked on 2026-12-28. |

## 23. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-28 | 0.1 | → draft | Agent | Created from spec OV-02 v0.2 (Gate 2 approved by Devika, 2026-12-28); pre-flight baseline run (§4). |
| 2026-12-28 | 0.1 | draft → plan-review | Agent | Parts A–B filled in: 8 tasks in 3 milestones; every AC, rule and error case mapped in §9. 5 open questions: 2 block Gate 3. Ready for Gate 3 review. |
| 2026-12-28 | 0.1 | plan-review → plan-approved | Devika | Status, `plan_approver` (Devika) and `release_approver` (Shruthy) set; checklist and "Approved" ticked. Approver and date not written in the Gate 3 table; A1–A7 unticked; OQ-S3 and OQ-P1 were open. |
| 2026-12-28 | 0.2 | plan-approved → plan-review | Agent | Recorded Devika's answers to OQ-S3 (fix `BR1` first, separately) and OQ-P1. Changed the expected web result to 0 failed (§§4, 6, 8 T6, 9, 12, 16.2, 20); added A8 and the blocker OQ-P4. Gate 3 waits for the `BR1` fix. The Gate 3 ticks above were made on v0.1. |
| 2026-12-28 | 0.2 | plan-review → plan-approved | Devika | Gate 3 checklist ticked; "Approved", Devika, 2026-12-28, v0.2 written in the Gate 3 table. The A1–A8 boxes in §3 were left unticked; the checklist item "Every assumption is confirmed (§3)" is taken as their confirmation. |
| 2026-12-28 | 0.3 | — (plan-approved) | Agent | OQ-P4 answered and the `BR1` fix made (OV-01 plan §18 row 2); A8's re-run recorded in §4 and §16.2: 32 passed / 0 failed. |
| 2026-12-28 | 0.4 | plan-approved → in-progress | Agent | Branch `feature/OV-02-fulfilment-status` created from `488dc6a`; baseline as in §4 after the A8 fix. Work starts at T1. |
| 2026-12-28 | 0.4 | — (in-progress) | Agent | T1–T3 done; M1 exit criteria met. Next: T4. |
| 2026-12-28 | 0.5 | — (in-progress) | Agent | T4–T6 done; M2 checks green. Paused for the M2 human check. |
| 2026-12-28 | 0.6 | plan-approved → in-progress | Agent | Devika set the status to `plan-approved` (Gate 3 still valid, v0.2) and confirmed "M2 ok" in session: M2 signed off (§15). Resumed at T7; status back to `in-progress`. |
| 2026-12-28 | 0.7 | in-progress → on-hold | Agent | T7 done; T8 checks run and recorded (§14, §16). Code review findings 1–2 fixed in the diff; finding 3 is unclear behaviour, sent back to the spec as OQ-S6 (blocking), so T8 stops (constitution.md §5.5). Security review: no findings. |
| 2026-12-28 | 0.8 | on-hold → in-progress | Agent | OQ-S6 answered by Devika (a): no code change; status restored to `in-progress` (as before the hold). T8 finishes once the spec (v0.8, `spec-review`) is re-approved, since the plan rules need the spec `spec-approved` or `in-delivery`. |
| 2026-12-28 | 0.9 | in-progress → plan-review | Agent | Recorded Devika's answers to OQ-P2 and OQ-P3 (both yes). They widen T7 and add `docs/architecture.md` and `docs/domain.md` to §7 (§18 row 4), a file-list change, so the plan returns to `plan-review` (rule 4) and T7 is reopened (`current_task: T7`). No docs edited yet. Gate 3 needs re-confirming on v0.9. |
| 2026-12-28 | 0.9 | plan-review → plan-approved | Devika | Status set to `plan-approved`. The Gate 3 row still reads v0.2; asked in session, Devika confirmed that her Gate 3 approval (Devika, 2026-12-28) covers v0.9, including §18 row 4. |
| 2026-12-28 | 0.10 | plan-approved → in-progress | Agent | Resumed at T7 (widened). |
| 2026-12-28 | 0.11 | in-progress → in-review | Agent | T7 (widened) and T8 done; all §16 evidence passes; M3 agent checks met. Left uncommitted with `pr: null` for the human to commit, push and open the pull request; Gate 4 is for the release approver. |
| 2026-12-28 | 0.12 | — (in-review) | Agent | §18 row 5: the OV-02 BR3 test and `routedFetch` changed by OV-03 T6, as approved in OV-03 plan §21 OQ-P2. |
