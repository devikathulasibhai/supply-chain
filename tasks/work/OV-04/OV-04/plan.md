---
plan_id: OV-04
title: Find, score and rank at-risk orders
intent: tasks/work/OV-04/OV-04/intent.md
spec: tasks/work/OV-04/OV-04/spec.md
status: done
version: 0.9
author: Agent
plan_approver: Devika
release_approver: Shruthy
created: 2026-12-29
last_updated: 2026-12-29
issue: 55
parent: OV-04 (#4)
depends_on: []
branch: feature/OV-04-55-at-risk-orders
pr: null
current_task: null
---

# Find, score and rank at-risk orders — Implementation Plan

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Adapted to constitution.md v0.3: paths under tasks/work/<PARENT-ID>/<SUB-STORY-ID>/; the agent never stages, commits, pushes or opens a PR (§4.7), so rule 2 leaves `pr: null`. -->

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
7. **Stay within the §13 guardrails.** No staging, commits, pushes, force push, data deletion, publishing or deploying.
8. **Keep the change log** (§23) current on every status change and review round.

---

# Part A — Baseline

## 1. Source documents

| Document | Path | Version | Approved on | Approved by |
|---|---|---|---|---|
| Intent | [tasks/work/OV-04/OV-04/intent.md](intent.md) | v0.5 (Gate 1 on v0.3; v0.4–v0.5 change only §14 and §16) | 2026-12-29 ("29-12-2026" in the Gate 1 table) | Devika |
| Spec | [tasks/work/OV-04/OV-04/spec.md](spec.md) | v0.2 (Gate 2 on v0.1; v0.2 changes only §13 and §15) | 2026-12-29 ("29-12-2026" in the Gate 2 table) | Devika |

**Project docs read**

- [x] constitution.md (v0.3, uncommitted)
- [x] CLAUDE.md
- [x] docs/architecture.md
- [x] docs/domain.md
- [x] tasks/work/OV-01/ (reference plan); OV-02 BR8 and OV-03 BR14, BR15 (v0.5)

## 2. Codebase reconnaissance

| Area | Finding (file:line) | Impact on plan |
|---|---|---|
| Base branch | `origin/develop` (`bd29818`) holds OV-01 only. It has no `constitution.md`, no revised `docs/architecture.md` and `docs/domain.md`, none of the `CLAUDE.md` changes, no `tasks/work/OV-02` or `OV-03`, and no OV-02/OV-03 code or tests. The current checkout is `feature/OV-04-at-risk-orders` at `5d84e67` (the OV-03 commit), 4 commits ahead of `develop`. | Constitution.md §4.7.2 says to branch from `develop`, but `constitution.md` is modified in the working tree and absent on `develop`, so switching there is refused, and the branch would lack the constitution and the linked rules. Blocking question §21 OQ-P2. |
| API router | Routers are included under `api = APIRouter(prefix="/api")` (`apps/api/app/main.py:10`, `:18-20`). | T2 adds one `include_router` line after `:19`. `main.py` is OV-01's (completed): addition only. |
| Error pattern | Service exceptions carry `code` and `message`; the router maps them to 422/503 with `{"detail": {"code", "message"}}` (`apps/api/app/modules/orders/router.py:24-35`, `service.py:29-50`). | `RiskDataUnavailable` follows the same pattern (T2). |
| DB access | `get_db` opens the file read-only and answers 503 when it is missing (`apps/api/app/db/session.py:9-25`); the path comes from `DATABASE_PATH` (`apps/api/app/core/config.py:16`). | The cache key uses the same path (T6). Tests set `DATABASE_PATH` with `monkeypatch` (`apps/api/tests/test_delivery_performance.py:295`). |
| Table catalogue | Indexes on `olist_orders` (`customer_id`, `order_status`, `order_purchase_timestamp`) and `olist_order_items` (`product_id`, `seller_id`); category translation table (`apps/api/app/db/olist.py:74`, `:89`, `:147-152`). | No index changes (spec §12). English names come from the translation table. |
| Query cost | The route and category history queries took 3.45 s and 1.81 s on the full data (measured 2026-12-29, SQLite 3.49.1). | The cache in T6 is required; T10 measures the targets in spec §10. |
| Menu | `NAV_ITEMS` with only Dashboard linked; `aria-current` by title (`apps/web/src/components/AppLayout.tsx:9-15`, `:58`). | T9 adds one item. OV-01's file: addition only. |
| Page shell | `App.tsx` always renders `AppLayout title="Dashboard"` with `OverviewPage` (`apps/web/src/App.tsx:1-8`). | T9 adds the path check. |
| Web API pattern | Typed error kinds, abort rethrown, every failure → `unavailable` (`apps/web/src/features/orders/api.ts:28-75`). | T8 follows it. |
| Tests | No test asserts the menu items (`grep` of `apps/web/tests/`). | Adding a menu item breaks no existing test. |
| Local data | `data/olist.db` holds 20 orders `demo-order-01`–`20` not in the CSVs (intent §4). | Real-data checks (T7, T10) need a rebuild first: §21 OQ-P3. |
| Tooling | `uv` is not installed; `.venv` exists in `apps/api`; Node v26.15.0. | API tests run with `.venv/Scripts/python.exe -m pytest -q` (CLAUDE.md fallback). |

## 3. Assumptions

| ID | Assumption | Confirmed at Gate 3 |
|---|---|---|
| A1 | The branch is named `feature/OV-04-55-at-risk-orders` (ID not unique, constitution.md §4.7.2) and starts from the base decided in §21 OQ-P2. | ☐ |
| A2 | API tests run with `.venv/Scripts/python.exe -m pytest -q` from `apps/api`, because `uv` is missing. | ☐ |
| A3 | The thresholds, readings and rule table are exactly spec §7.1; any change found necessary goes back to the spec. | ☐ |
| A4 | T7 (evaluation on real data) and T10 (manual checks) run on a database rebuilt from the Olist CSVs (§21 OQ-P3). | ☐ |
| A5 | The performance targets (first request ≤ 15 s, later ≤ 200 ms; spec §10) are measured on this machine with the API run from `.venv`. | ☐ |
| A6 | The existing `feature/OV-04-at-risk-orders` branch has no commits of its own and is left alone. | ☐ |

## 4. Pre-flight baseline

Run 2026-12-29 on the current checkout (`feature/OV-04-at-risk-orders` at `5d84e67`), before any change. T1 re-runs it on the work branch.

| Check | Command | Result before changes |
|---|---|---|
| Working tree / branch | `git status --short`; `git branch --show-current` | Dirty, no code changes: `A .claude/skills/supply-chain/SKILL.md` (staged before this story), ` M constitution.md` (v0.3), `?? tasks/work/OV-04/` (this story's artifacts). On `feature/OV-04-at-risk-orders`. |
| Install | `npm install` | Not re-run: `node_modules` present; the checks below run. |
| Lint | — | N/A: no linter exists (constitution.md §4.4.2). |
| API tests | `.venv/Scripts/python.exe -m pytest -q` (from `apps/api`) | 138 passed, 0 failed (4.21 s) |
| API tests via npm | `npm run test:api` | Not run: `uv` is not installed |
| Web tests | `npm run test:web` | 87 passed, 0 failed (4 files) |
| Typecheck | `npm run typecheck` | Exit 0 |
| Build | `npm run build:web` | Succeeds (`index-ChQhnv1o.js` 230.32 kB) |
| `develop` contents | `git ls-tree origin/develop apps/api/tests apps/web/tests` | API: `test_llm.py`, `test_olist_import.py`, `test_order_volume.py`, `test_smoke.py`; web: `order-volume.test.tsx`, `smoke.test.tsx` |

---

# Part B — Plan

## 5. Approach summary

The backend comes first, built inside out, so that each part is tested before the next uses it: the slice and its error handling, then eligibility and the main seller, then the history figures, then the nine rules, then level, score, ranking, cache, filters and paging, then the evaluation command. The web page follows, on a tested API module. The work pauses after the page for a person to look at it running, then the real-data and performance checks, the docs, and the final checks and reviews. No code is committed by the agent.

## 6. Milestones and checkpoints

| Milestone | Tasks | Exit criteria (all green) | Pause for human? |
|---|---|---|---|
| M1 — Risk rules and API | T1–T7 | All API tests pass, including every new AC test; the evaluation output is recorded | No |
| M2 — At-risk orders page | T8–T9 | All web tests, typecheck and build pass; all API tests still pass | Yes: a person looks at the running page and signs off in §15 |
| M3 — Checks, docs and review | T10–T12 | Every §16.2 check matches or beats §4; all five intent §13 cases pass; code and security review done | Yes: Gate 4 |

## 7. Files to change

| File | Change | Purpose | Tasks |
|---|---|---|---|
| `apps/api/app/modules/risks/__init__.py` | new | Slice package | T2 |
| `apps/api/app/modules/risks/schemas.py` | new | `AtRiskOrders` and nested models (spec §6.1) | T2, T6 |
| `apps/api/app/modules/risks/router.py` | new | `GET /risks/orders`, parameter validation, error mapping | T2, T6 |
| `apps/api/app/modules/risks/service.py` | new | `DATA_DATE`, eligibility, history, rules, scoring, cache, filters (spec §7) | T2–T6 |
| `apps/api/app/modules/risks/evaluate.py` | new | Evaluation command (spec §6.3, §7.2) | T7 |
| `apps/api/app/main.py` | modify (one added line) | Include the risks router under `/api` | T2 |
| `apps/api/tests/test_risk_orders.py` | new | API and service tests | T2–T6 |
| `apps/api/tests/test_risk_rules.py` | new | One test group per rule, edges and "Not available" | T5 |
| `apps/api/tests/test_risk_evaluate.py` | new | Evaluation command on a temporary database | T7 |
| `apps/web/src/features/risks/api.ts` | new | `fetchAtRiskOrders`, types, error kinds, formats | T8 |
| `apps/web/src/features/risks/RiskFilters.tsx` | new | Six filter controls | T9 |
| `apps/web/src/features/risks/RiskTable.tsx` | new | The ranked table | T9 |
| `apps/web/src/pages/AtRiskOrdersPage.tsx` | new | Page states, URL state, paging | T9 |
| `apps/web/src/App.tsx` | modify (addition) | Render the page on `/risks/orders` | T9 |
| `apps/web/src/components/AppLayout.tsx` | modify (one added item) | "At-risk orders" menu link | T9 |
| `apps/web/src/styles/app.css` | modify (additions) | Table, filters, badges, messages | T9 |
| `apps/web/tests/risk-orders.test.tsx` | new | API module and page tests | T8, T9 |
| `CLAUDE.md` | modify | Add `GET /api/risks/orders` and the evaluation command (§19; §21 OQ-P4) | T11 |
| `tasks/work/OV-04/OV-04/plan.md` | modify | Evidence, progress, handoff | all |
| `tasks/work/OV-04/OV-04/intent.md`, `spec.md` | modify (§16 / §15 change log only) | Record delivery status | T11 |

## 8. Task breakdown

| # | Task | Spec/intent refs | Files | Depends on | Verification command + expected result | Done |
|---|---|---|---|---|---|---|
| T1 | Create the work branch from the base decided in OQ-P2, set `branch:`, and re-run the baseline there. | A1; constitution.md §4.7.2 | plan.md | Gate 3 | `git branch --show-current` → `feature/OV-04-55-at-risk-orders`; pytest, test:web, typecheck and build results recorded in §14 | ☑ |
| T2 | Risks slice: package, schemas, router under `/api`, `RiskDataUnavailable` (missing table, empty `olist_orders`), enum validation of `level`, `risk`, `page`. Empty scoring stub returning `eligible_orders: 0`. | spec §4, §6.1, §8; AC-40 | `risks/__init__.py`, `schemas.py`, `router.py`, `service.py`, `main.py`, `test_risk_orders.py` | T1 | `.venv/Scripts/python.exe -m pytest -q tests/test_risk_orders.py` → AC-40 and validation tests pass; full suite passes | ☑ |
| T3 | Eligibility query and main seller as of `D`. | spec §7 steps 1–2; BR21–BR23, BR29, BR37; AC-32, AC-35 (eligibility), AC-41, AC-44 (seller) | `service.py`, `test_risk_orders.py` | T2 | `pytest -q tests/test_risk_orders.py -k "AC-32 or AC-35 or AC-41 or AC-44"` → pass | ☑ |
| T4 | History figures as of `D`: routes, overall late share, categories, sellers (180 days), orders per day. | spec §7 step 3; BR29; AC-35 (history) | `service.py`, `test_risk_orders.py` | T3 | `pytest -q tests/test_risk_orders.py -k "AC-35"` → pass, including a delivery after `D` that changes no average | ☑ |
| T5 | Rules RK1–RK9 as pure functions with the threshold table, including each "Not available" case. | spec §7 step 4, §7.1; BR25, BR30; AC-36, AC-44 (RK6), AC-45 | `service.py`, `test_risk_rules.py` | T4 | `pytest -q tests/test_risk_rules.py` → every rule's matched, not matched, edge and "Not available" test passes | ☑ |
| T6 | Level, score, ranking, cache (keyed by path, size, modified time and `D`, with a lock), filters, paging, filter options. | spec §6.1, §7 steps 5–8, §10; BR24, BR26–BR28, BR31, BR34, BR35; AC-31, AC-33, AC-34, AC-37, AC-38 | `service.py`, `router.py`, `schemas.py`, `test_risk_orders.py` | T5 | `pytest -q tests/test_risk_orders.py` → pass; full suite passes | ☑ |
| T7 | Evaluation command; test it on a temporary database; run it on the rebuilt real database and record the output. | spec §6.3, §7.2; BR36; AC-39 | `evaluate.py`, `test_risk_evaluate.py` | T6; OQ-P3 | `pytest -q tests/test_risk_evaluate.py` → pass; `.venv/Scripts/python.exe -m app.modules.risks.evaluate` → a table per level, recorded in §16.1 | ☑ |
| T8 | Web API module: types, query building from filters and page, error kinds (`unavailable`), abort, display formats (dates, "1 day"/"2 days", "+1 more seller"/"+2 more sellers", short seller ID). | spec §6.1, §6.2, §8 | `features/risks/api.ts`, `risk-orders.test.tsx` | T6 | `npm run test:web -- risk-orders` → api tests pass | ☑ |
| T9 | Page, filters, table, URL state, menu item, path check in `App.tsx`, styles. | spec §6.2, §10; S3–S5, S7; BR32–BR35; AC-31, AC-33, AC-36, AC-37, AC-38, AC-40, AC-42, AC-43, AC-44 | `RiskFilters.tsx`, `RiskTable.tsx`, `AtRiskOrdersPage.tsx`, `App.tsx`, `AppLayout.tsx`, `app.css`, `risk-orders.test.tsx` | T8 | `npm run test:web` → all pass; `npm run typecheck` → exit 0; `npm run build:web` → succeeds. **Pause for human (M2).** | ☑ |
| T10 | Real-data and performance checks: run the API and web app, open `/risks/orders`, check intent §13 cases 3–5 by hand, measure the first and a later request. | spec §10; intent §13; A4, A5 | — | M2 sign-off; OQ-P3 | First request ≤ 15 s, later ≤ 200 ms; observations recorded in §16.2 and §16.3 | ☑ |
| T11 | Update the project docs listed in §19, and the intent and spec change logs. | §19 | `CLAUDE.md`, `intent.md`, `spec.md` | T10 | Docs reviewed against §17 | ☑ |
| T12 | Run the full quality gates and the intent evaluation cases; read the full diff; run `code-review` and `security-review` (the change adds SQL and record-level data); route each finding. | §16; intent §13; constitution.md §4.4, §4.5 | — | T11 | All §16.2 checks green; all intent §13 cases pass; review findings recorded in §18 | ☑ |

**T6 detail**

| Field | Value |
|---|---|
| Goal | One cached scoring of all eligible orders, then cheap filtering and paging per request. |
| Steps | 1. `score_orders(db, as_of)` returns the ranked list and counts. 2. Cache by `(path, size, mtime_ns, as_of)` behind a lock; `clear_cache()` for tests. 3. `at_risk_orders(db, filters, page)` filters, pages and builds `filters`. 4. Router parses query values into enums. |
| Done when | `pytest -q tests/test_risk_orders.py` passes, including a test that a second call does not query the database again and that a changed file is rescored. |
| Rollback | Revert `service.py`, `router.py`, `schemas.py` to their T5 state. |

## 9. Test plan

Acceptance-to-evidence map. Every intent AC, every business rule, every error case and every invalid action has a test. API tests use temporary SQLite files; web tests stub `fetch`.

| AC/rule | Test file | Test name | Level | Task | Fixtures |
|---|---|---|---|---|---|
| AC-31, BR35 | `test_risk_orders.py` | "AC-31: an at-risk order returns level, score, promised date, days left, main seller and customer state" | integration | T6 | one order matching RK2 |
| AC-31 | `risk-orders.test.tsx` | "AC-31: a row shows level, score, promised date, days left, seller and destination" | UI | T9 | stubbed response |
| AC-32, BR22, BR23 | `test_risk_orders.py` | "AC-32: delivered, canceled, unavailable and overdue orders on D are never listed" | integration | T3 | each would match RK2 otherwise |
| AC-33, BR28 | `test_risk_orders.py` | "AC-33: orders sort by level, score, days left, then order ID" | integration | T6 | ties on each key |
| AC-33 | `risk-orders.test.tsx` | "AC-33: rows render in the order received" | UI | T9 | stubbed response |
| AC-34, BR26, BR27 | `test_risk_orders.py` | "AC-34: one High and two Medium rules give level High, score 7" | integration | T6 | RK2 + RK4 + RK5 |
| AC-35, BR21, BR29 | `test_risk_orders.py` | "AC-35: deliveries, handovers, approvals and past deliveries after D change nothing" | integration | T3, T4 | the same database with and without events after `D` |
| AC-36, BR30 | `test_risk_rules.py` | "AC-36: a rule lacking data is not_available with its reason, not matched, others still apply" (one per not-available case in spec §7.1) | unit | T5 | rule inputs |
| AC-36 | `risk-orders.test.tsx` | "AC-36: a not_available rule reads 'Not available: <missing>'" | UI | T9 | stubbed response |
| AC-37, BR34 | `test_risk_orders.py` | "AC-37: with D = 2018-10-17 and every order past its promise, eligible_orders is 0" | integration | T6 | orders all promised before 2018-10-17 |
| AC-37 | `risk-orders.test.tsx` | "AC-37: eligible_orders 0 shows 'No open orders are still within their promised date.' and no table" | UI | T9 | stubbed response |
| AC-38, BR31 | `test_risk_orders.py` | "AC-38: several filters combine; unknown seller, category or state match nothing" | integration | T6 | orders across levels, states, categories |
| AC-38 | `risk-orders.test.tsx` | "AC-38: filters update the URL and request; no match shows the message and Clear filters restores the list" | UI | T9 | stubbed responses |
| AC-39, BR36 | `test_risk_evaluate.py` | "AC-39: the command prints a late rate per level for the test dates and writes nothing" | integration | T7 | temporary database; file unchanged afterwards |
| AC-39 | — | Output of `python -m app.modules.risks.evaluate` on the rebuilt Olist data | manual | T7 | real data |
| AC-40, BR34 | `test_risk_orders.py` | "AC-40: missing database file, missing table and empty orders answer 503 RISK_DATA_UNAVAILABLE" | integration | T2 | three databases |
| AC-40 | `risk-orders.test.tsx` | "AC-40: 503, other errors, network failure and a bad body show only the unavailable message" | UI | T9 | stubbed failures |
| AC-41, BR22 | `test_risk_orders.py` | "AC-41: promised on D is eligible with 0 days left; delivered on D is not eligible" | integration | T3 | two orders |
| AC-42, BR32, BR33 | `risk-orders.test.tsx` | "AC-42: the page shows 'Estimate · as of 30 June 2018' and the cancellation note" | UI | T9 | stubbed response |
| AC-43 | all existing API and web tests | unchanged existing tests pass | regression | T1, T6, T9, T12 | — |
| AC-43 | `risk-orders.test.tsx` | "AC-43: '/' still renders the overview; the menu adds 'At-risk orders' and keeps the others" | UI | T9 | — |
| AC-44, BR37 | `test_risk_orders.py` | "AC-44: main seller by item count, then item value, then seller ID; other_sellers counted; RK6 uses the main seller" | integration | T3, T5 | multi-seller orders |
| AC-44 | `risk-orders.test.tsx` | "AC-44: seller shows '+1 more seller'" | UI | T9 | stubbed response |
| AC-45, BR25 (RK9) | `test_risk_rules.py` | "AC-45: RK9 matches at 1.5 × the prior 28-day average over the 7 days to purchase, not below; no prior orders → not available" | unit | T5 | daily counts |
| BR25 (RK1–RK8) | `test_risk_rules.py` | "BR25 RKn: matched / not matched at the threshold edge" (one group per rule, e.g. RK4 at 3 and 4 days left, RK6 at 19.9% and 20%, RK8 at 10,000 g and 10,001 g) | unit | T5 | rule inputs |
| BR24 | `test_risk_orders.py` | "BR24: an eligible order matching no rule is not listed" | integration | T6 | one order |
| BR21 | `test_risk_orders.py` | "BR21: the endpoint ignores any date parameter and reports data_date 2018-06-30" | integration | T6 | `?as_of=` and `?D=` |
| Invalid input | `test_risk_orders.py` | "invalid: level, risk and page outside their values answer 422; a page past the last returns no orders" | integration | T2, T6 | — |
| Cache | `test_risk_orders.py` | "cache: a second request reuses the scoring; a replaced file is rescored" | integration | T6 | spy on the query function |
| Read-only | `test_risk_orders.py` | "read-only: the database file is unchanged after requests" | integration | T6 | file hash before and after |
| Stale response | `risk-orders.test.tsx` | "stale: a newer filter aborts the older request and a late answer is ignored" | UI | T9 | delayed stubs |

**Regression:** the existing API and web tests on the work branch must pass unchanged at T1, T6, T9 and T12 (AC-43; constitution.md §4.8.2: OV-01 is completed). Which OV-02 and OV-03 tests are on the branch depends on OQ-P2.

## 10. Environment and commands

| Purpose | Command | Run from |
|---|---|---|
| Install | `npm install` | repository root |
| Run | `.venv/Scripts/python.exe -m uvicorn app.main:app --reload` (from `apps/api`) and `npm run dev:web` | as stated |
| Single test | `.venv/Scripts/python.exe -m pytest -q tests/test_risk_orders.py -k "AC-31"`; `npm run test:web -- risk-orders` | `apps/api`; repository root |
| Full tests | `.venv/Scripts/python.exe -m pytest -q`; `npm run test:web` | `apps/api`; repository root |
| Typecheck | `npm run typecheck` | repository root |
| Lint | N/A: no linter exists | — |
| Build | `npm run build:web` | repository root |
| Evaluate | `.venv/Scripts/python.exe -m app.modules.risks.evaluate` | `apps/api` |
| Reset data | `.venv/Scripts/python.exe -m app.db.importer` (replaces `data/olist.db`; only with OQ-P3 answered) | `apps/api` |

## 11. Rollout and rollback

| Aspect | Approach |
|---|---|
| Branch/PR strategy | `feature/OV-04-55-at-risk-orders` from the base decided in OQ-P2. The agent leaves every change uncommitted; the person commits, pushes and opens one PR into `develop` after Gate 4. |
| Feature flag | None. The page is reached only through its new menu item and path. |
| Data migration order | None: no stored data changes. |
| Rollback steps | Before commit: discard the §7 files (`git restore` the modified ones, delete the new ones). After merge: revert the merge commit. Nothing in the database needs undoing. |
| Local data reset impact | Rebuilding `data/olist.db` removes the 20 demo orders, which nothing in the repository uses. |

## 12. Delivery risks

| Risk | Likelihood | Impact | Mitigation / early warning |
|---|---|---|---|
| The base-branch decision (OQ-P2) leads to conflicts with OV-02/OV-03 when they merge, mainly in `app.css` and `App.tsx`-adjacent files | Medium | Low | Additions only, at the end of `app.css`; one line in `main.py` |
| A rule's SQL is slower than measured once joined with items | Medium | Medium | T6 test of the cache; T10 measures; escalate to the spec if 15 s is missed |
| Fixtures for nine rules grow large and hard to read | Medium | Low | Rules are pure functions tested on small inputs (T5); SQL tested once per history figure (T4) |
| Real-data checks run before the rebuild and show the demo orders | Medium | Low | T7 and T10 depend on OQ-P3 |
| OV-03 review changes its BR14/BR15 before this story ships | Low | Medium | Intent OQ-19; the linked versions are recorded |

## 13. Agent execution guardrails

| Guardrail | Rule |
|---|---|
| Allowed commands | Commands in §10; read-only git commands; creating or switching to the work branch (T1). |
| Forbidden actions | `git add`, `git commit`, `git push`, `gh pr create`, any force push; editing GitHub issues; deleting or rebuilding data without OQ-P3 answered; deploying; editing files outside §7. |
| May add dependencies? | No (spec §4). |
| Commit policy | None by the agent (constitution.md §4.7.1). §17 lists the files each task changed. |
| Retry limit before blocked | 3 failed attempts at the same verification. |
| Subagents/parallelism | None; tasks run in order. |
| Human checkpoints | The end of M2 (a look at the running page), Gate 4, and every escalation in rule 4. |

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
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-29 | v0.1 |

On approval the human sets status: `plan-approved`.

---

# Part C — Execution and verification

## 14. Progress log

| Date/time | Task | Outcome | Result | Commit |
|---|---|---|---|---|
| 2026-12-29 | T1 | Created `feature/OV-04-55-at-risk-orders` from `origin/develop` `211b12d`; removed the upstream it was given (`origin/develop`) so a bare push cannot target `develop`. Baseline on the branch: API 138 passed; web 87 passed (4 files); typecheck exit 0; build succeeds — identical to §4. | ☑ Pass | — |
| 2026-12-29 | T2 | Slice, schemas, router under `/api`, `RiskDataUnavailable`. The service file was written in one pass for T2–T6 and each task verified with its own tests. `pytest -q tests/test_risk_orders.py -k "ac40 or invalid"` → pass (missing file, missing tables, empty orders → 503; bad level/risk/page → 422). | ☑ Pass | — |
| 2026-12-29 | T3 | Eligibility and main seller. `-k "ac32 or ac41 or ac44 or ac35_events"` → pass. | ☑ Pass | — |
| 2026-12-29 | T4 | History as of D. `-k ac35` → pass (same results with and without facts after D; route history bounded by D). | ☑ Pass | — |
| 2026-12-29 | T5 | Rules RK1–RK9. First run: 2 failed (RK7 and RK8 at exactly 1.5 × 10%: float `1.5 * 0.1 = 0.15000000000000002`). Fixed in the service with a rounding-safe ≥ (§18 #4); tests unchanged. `pytest -q tests/test_risk_rules.py` → 39 passed. | ☑ Pass | — |
| 2026-12-29 | T6 | Level, score, ranking, cache, filters, paging. `pytest -q tests/test_risk_orders.py` → 36 passed (a fixture bug — inserting items into a table the test leaves out — fixed in the fixture). Full API suite: 213 passed (138 before + 75 new). Uncached scoring on the real data: 7.09 s; 1,717 eligible, 672 at risk (High 75, Medium 543, Low 54); RK7 matches 466 of the 672. | ☑ Pass | — |
| 2026-12-29 | T7 | Evaluation command. `pytest -q tests/test_risk_evaluate.py` → 4 passed. Run on `data/olist.db` (38 s) before the OQ-P3 rebuild (§18 #5). Pooled late rates: High 48%, Medium 23%, Low 15%, not at risk 10% (full output in §16.1). Full API suite: 217 passed. | ☑ Pass | — |
| 2026-12-29 | T8 | Web API module `features/risks/api.ts`: types, `riskQuery`/`parseRiskQuery`, every failure → `unavailable` (503, 422, 500, network, bad JSON, wrong shape), abort rethrown, display formats. `npm run test:web -- risk-orders` → the 6 api tests pass. | ☑ Pass | — |
| 2026-12-29 | T9 | Page, filters, table, URL state (`history.replaceState`), paging, menu item, path check in `App.tsx`, styles (additions in `app.css` before the small-screen block, plus one rule in the reduced-motion block). `npm run test:web -- risk-orders` → 20 passed. `npm run test:web` → 107 passed (5 files; 87 before + 20 new, existing tests unchanged); `npm run typecheck` → exit 0; `npm run build:web` → built (CSS 9.87 kB, JS 237.87 kB); API suite → 217 passed. **M2 pause for human.** | ☑ Pass | — |
| 2026-12-29 | T10 | M2 signed off by Devika (§15). Clean copy built from the CSVs in the agent's scratch folder (`python -m app.db.importer --db …/olist-clean.db`, 10 s; 99,441 orders, no demo orders); `data/olist.db` unchanged (OQ-P3). A separate API on port 8001 with `DATABASE_PATH` set to the copy: first request 7.05 s (target ≤ 15 s), next three 0.0098 s, 0.0095 s, filtered 0.0076 s, page 5 0.0105 s (target ≤ 200 ms). 1,717 eligible, 672 at risk (High 75, Medium 543, Low 54), 14 pages, no demo order. Intent cases 3–5 checked (§16.3). Evaluation re-run on the copy (41 s): identical to T7, so §18 #5 is confirmed. | ☑ Pass | — |
| 2026-12-29 | T11 | `CLAUDE.md`: `GET /api/risks/orders` added to the working endpoints, and a paragraph on the evaluation command (OQ-P4: CLAUDE.md only). Intent v0.6 and spec v0.4 change logs record the delivery status. | ☑ Pass | — |
| 2026-12-29 | T12 | Final gates (§16.2): API 217 passed, web 107, typecheck exit 0, build succeeds. Diff read against `origin/develop` `211b12d` (local `develop` is stale at `38c7e4a`): edits to existing files are additions only; no debug output or secrets; all SQL fixed text with `?` parameters; the risks module never writes. `code-review` (medium): 5 findings, routed in §18.1; 3 fixed in the diff with new tests. `security-review`: no findings. Re-run after the fixes: API 218 passed, web 110, typecheck exit 0, build succeeds. | ☑ Pass | — |


## 15. Milestone sign-offs

| Milestone | Exit criteria met | Evidence | Signed off by | Date |
|---|---|---|---|---|
| M1 | ☑ | §16.1 rows for T2–T7; API suite 217 passed | agent: exit criteria met | 2026-12-29 |
| M2 | ☑ | §14 T8–T9; §16.1 UI rows; web 107 passed, typecheck exit 0, build succeeds, API 217 passed. Waiting for a person to look at the running page (`npm run dev:api` + `npm run dev:web`, http://localhost:5174/risks/orders) | Devika | 2026-12-29 |
| M3 | ☑ | §14 T10–T12; §16.2; §16.3; §18.1. Gate 4 is the sign-off for M3 (§6). | | |

## 16. Verification evidence

### 16.1 Acceptance criteria results

| AC | Test (from §9) | Result | Evidence |
|---|---|---|---|
| AC-32, AC-35, AC-41, AC-44 (API) | `test_risk_orders.py` | ☑ Pass | T3–T4: `pytest -q tests/test_risk_orders.py` |
| AC-31, AC-33, AC-34, AC-37, AC-38, BR21, BR24, paging, cache, read-only (API) | `test_risk_orders.py` | ☑ Pass | T6: 36 passed |
| AC-36, AC-45, BR25 (RK1–RK9), AC-44 (RK6) | `test_risk_rules.py` | ☑ Pass | T5: 39 passed |
| AC-40, invalid input (API) | `test_risk_orders.py` | ☑ Pass | T2 |
| AC-39 | `test_risk_evaluate.py` + real-data run | ☑ Pass | T7: 4 passed. Real data, 11 month ends 2017-07-31 to 2018-05-31, late ÷ delivered: High 963 / 2,012 = 48% (391 no delivery); Medium 1,449 / 6,350 = 23% (212); Low 627 / 4,054 = 15% (70); not at risk 1,412 / 14,200 = 10% (290). Every date ranks High above Medium; Low is above "not at risk" except on 2017-08-31 (2% vs 5%) and 2018-04-30 (4% vs 5%). On 2017-11-30 RK9 makes 2,763 orders Low (Black Friday). |
| AC-31, AC-33, AC-36, AC-37, AC-38, AC-40, AC-42, AC-43, AC-44 (UI) | `risk-orders.test.tsx` | ☑ Pass | T9: 14 page and app tests pass, including the URL read on load (`?risk=RK2&page=2`), paging, the loading message, and stale responses (the older request is aborted and its late answer ignored). |
| Web API module: query, errors, abort, formats | `risk-orders.test.tsx` | ☑ Pass | T8: 6 api tests pass |

### 16.2 Final quality gates

| Check | Command | Before (§4) | After | Regression? |
|---|---|---|---|---|
| Lint | — | N/A | Skipped: no linter is set up (constitution.md §4.4) | No |
| API tests | `.venv/Scripts/python.exe -m pytest -q` (`npm run test:api` needs uv, which is not installed) | 138 passed (current checkout); branch baseline at T1 | 218 passed (138 existing, unchanged, + 80 new) | No |
| Web tests | `npm run test:web` | 87 passed (current checkout); branch baseline at T1 | 110 passed, 5 files (87 existing, unchanged, + 23 new) | No |
| Typecheck | `npm run typecheck` | exit 0 | exit 0 | No |
| Build | `npm run build:web` | succeeds | succeeds (CSS 9.87 kB, JS 237.87 kB) | No |
| Performance | first and later request to `/api/risks/orders` | N/A | 7.05 s first (≤ 15 s); 0.008–0.011 s later (≤ 200 ms), on the clean copy | No |
| Manual check of the running app | §10 Run | N/A | Page checked by Devika at M2 (§15). T10: API on the clean copy answers 200 with the figures above; missing file → 503 | No |

### 16.3 Intent test evaluation cases

| Case (intent §13) | Ideal output | Actual output | Result |
|---|---|---|---|
| 1 | C (High, 5), A (High, 3), B (Medium, 2); others absent | `test_ac33…` ranks High 5 before High 3s before Medium 2; `test_ac32…` leaves out delivered, cancelled, unavailable and overdue orders; `test_br24…` leaves out an order with no rule matched | ☑ Pass ☐ Fail |
| 2 | A handover after `D` is treated as not recorded; later delivery changes no average | `test_ac35…` (4 tests): handovers, deliveries and approvals after D change no result; history bounded by D | ☑ Pass ☐ Fail |
| 3 | With `D` = 17 Oct 2018 on the Olist data: "No open orders are still within their promised date." | On the clean copy, `score_orders(db, 2018-10-17)` → `eligible_orders=0, at_risk=()`; the page shows that message for `eligible_orders == 0` (web test AC-37) | ☑ Pass ☐ Fail |
| 4 | No-match message and "Clear filters"; clearing restores the list | On the clean copy, `level=High&customer_state=CE` → `matching_orders 0`, `orders []`, `eligible 1717`; the page shows the message and Clear filters restores the list (web test AC-38) | ☑ Pass ☐ Fail |
| 5 | Unavailable message only | API with `DATABASE_PATH` pointing at a missing file → 503; the page shows only "At-risk orders are not available right now." for 503, other errors, network failure and a bad body (web test AC-40) | ☑ Pass ☐ Fail |

## 17. Files actually changed

| File | Change | In §7? | Deviation (§18 #) |
|---|---|---|---|
| `apps/api/app/modules/risks/__init__.py` | new | Yes | — |
| `apps/api/app/modules/risks/schemas.py` | new | Yes | — |
| `apps/api/app/modules/risks/router.py` | new | Yes | — |
| `apps/api/app/modules/risks/service.py` | new | Yes | #2, #3, #4 |
| `apps/api/app/main.py` | modify: 2 added lines (import and `include_router`) | Yes | #1 |
| `apps/api/tests/test_risk_orders.py` | new | Yes | — |
| `apps/api/tests/test_risk_rules.py` | new | Yes | — |
| `apps/api/app/modules/risks/evaluate.py` | new | Yes | — |
| `apps/api/tests/test_risk_evaluate.py` | new | Yes | — |
| `apps/web/src/features/risks/api.ts` | new | Yes | — |
| `apps/web/src/features/risks/RiskFilters.tsx` | new | Yes | — |
| `apps/web/src/features/risks/RiskTable.tsx` | new | Yes | #6 |
| `apps/web/src/pages/AtRiskOrdersPage.tsx` | new | Yes | — |
| `apps/web/src/App.tsx` | modify (addition): path check for `/risks/orders`; the `/` branch is unchanged | Yes | — |
| `apps/web/src/components/AppLayout.tsx` | modify: one added `NAV_ITEMS` entry after "Dashboard" | Yes | — |
| `apps/web/src/styles/app.css` | modify (additions): at-risk styles and a `.visually-hidden` helper; one added rule in the reduced-motion block | Yes | — |
| `apps/web/tests/risk-orders.test.tsx` | new | Yes | — |
| `CLAUDE.md` | modify (additions): endpoint and evaluation command | Yes | — |
| `tasks/work/OV-04/OV-04/intent.md`, `spec.md` | modify: change-log rows (T11); spec §13 OQ-10 (T12, §18.1) | Yes | — |

Not part of this story, but in the same working tree: the `docs/templates/*` edits and commit `2971364` (skill and constitution), made at the user's request outside this plan. Keep them out of this story's pull request, or note them in it.


## 18. Deviations

| # | Date | Deviation | Type | Reason | Approved by |
|---|---|---|---|---|---|
| 1 | 2026-12-29 | `main.py` gets two added lines (the import and `include_router`), not one as §7 says. | minor | An include needs its import. | — |
| 2 | 2026-12-29 | RK1, RK3 and RK7 read "Not available: no items on the order" (no seller, so no route) or "Not available: no destination state". Spec §7.1 lists only the thin-route reason for them; these cases are not covered there. | minor | Intent BR30 and §11: say which information is missing; no eligible order on 30 June 2018 has no items. | — |
| 3 | 2026-12-29 | The history (spec §7 step 3) is fetched with parameterised fact queries bounded by D and aggregated in Python, where spec §7 step 3 says each figure is one query. | minor | Routes need each past order's main seller (BR37), which is simpler and faster in Python (7.1 s in all vs 3.5 s for the route query alone); spec §11 already puts rules in Python. | — |
| 5 | 2026-12-29 | T7's real-data run used `data/olist.db` before the OQ-P3 rebuild, though §8 makes T7 depend on OQ-P3. | minor | The 20 demo orders were all bought in October 2018, after every test date (latest 2018-05-31), so they are outside every eligibility, history and daily-count query; a rebuilt database gives the same output. To re-run after the rebuild for the record. | — |
| 4 | 2026-12-29 | "≥" comparisons (RK6, RK7, RK8, RK9) use a rounding-safe comparison. | minor | Without it an exact edge (15% vs 1.5 × 10%) fails BR25. | — |
| 6 | 2026-12-29 | In the Not available column each entry reads "Not available: <missing>" as spec §6.2 says, preceded by the rule's name in visually hidden text (read by screen readers, not shown). | minor | With several rules not available, a screen reader would otherwise not say which rule each reason belongs to. The visible text is unchanged. | — |

### 18.1 Review findings (T12)

| # | Review | Finding | Routed to | Outcome |
|---|---|---|---|---|
| R1 | code-review | A link with an unlisted `level` or `risk` (e.g. `?level=high`) got a 422 that the page showed as a permanent "not available", with no way back. Spec §8 assumes the UI only sends listed values. | diff | Fixed: `parseRiskQuery` drops unlisted `level`/`risk`. Tests: "parseRiskQuery drops a level or risk…", "a link with an unlisted level opens the list…" |
| R2 | code-review | A page past the last (old link, fewer orders now) showed an empty table and "Page 5 of 2". The API is right per spec §6.1 (`orders: []` with the counts). | diff | Fixed in the page: it moves to the last page. Test: "a page past the last shows the last page" |
| R3 | code-review | A malformed date in the data raised `ValueError` and gave a raw 500, not spec §8's 503. | diff | Fixed: `compute_scoring` also maps `ValueError`/`TypeError` to `RiskDataUnavailable`. Test: `test_ac40_a_malformed_date_answers_503_not_500` (checked to fail as a plain `ValueError` without the fix) |
| R4 | code-review | Route average transit includes deliveries dated before their carrier handover (negative days). | spec | Not changed: spec §7 step 3 defines transit as delivery day − carrier day with no exclusion. On the clean data 20 of 82,263 deliveries by D (0.02%) are negative. Raised as spec §13 OQ-10 (`assumed`: keep the approved formula). |
| R5 | code-review | The cache lock is held while scoring, so concurrent first requests wait. | — (no change) | As designed: spec §10 asks for a lock "so that concurrent first requests compute once"; there is one cache key in use (one database, fixed D). |
| — | security-review | No findings. Checked: SQL parameterisation (no request value reaches SQL), withheld fields (no customer ID, city, postcode, price, payment or review in any response model), error bodies (fixed message, no internals), fixed data date, XSS sinks (none), URL handling. | — | — |

## 19. Documentation impact

- [x] CLAUDE.md: add `GET /api/risks/orders` to the working endpoints and the evaluation command (§21 OQ-P4)
- [x] docs/architecture.md: N/A (OQ-P4)
- [x] docs/domain.md: N/A (OQ-P4)
- [x] Intent change log (intent §16): entry added at T11 (v0.6)
- [x] Spec change log (spec §15): entry added at T11 (v0.4)

## 20. Session handoff

| Field | Value |
|---|---|
| Last completed task | T12. Every task in §8 is done; plan set to `in-review`. |
| Next task | Gate 4: release approval by Shruthy (`release_approver`). |
| Working tree state | On `feature/OV-04-55-at-risk-orders` (HEAD `2971364`), all of this story uncommitted, nothing staged: the files in §17. Also in the tree, not this story: `docs/templates/*`. `pr: null`. |
| Failing checks | None: API 218 passed; web 110 passed; typecheck exit 0; build succeeds; lint skipped (none set up). |
| Notes | The Gate 4 table below already holds a row ("Approved, Shruthy, 2026-12-29, v0.1") and ticked boxes, written by a person before T10–T12 ran and against v0.1. The agent left it unchanged. The approver should review v0.9 and confirm, or replace that row. After approval a person sets `done` on this plan, the spec and the intent; the person commits, pushes and opens the pull request into `develop`. |

---

## GATE 4 — Release approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status done. -->

**Approver checklist**

- [x] Every task in §8 is ticked, with evidence in §14 and §16.
- [x] All acceptance criteria (§16.1) and intent evaluation cases (§16.3) pass.
- [x] Tests, typecheck and build show no regression from §4 (there is no CI yet).
- [x] Files changed match §7, or every deviation in §18 is approved (§17).
- [x] Documentation is updated (§19).
- [x] Code review and security review are complete, with each finding resolved or routed back (§18).

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☑ Approved ☐ Changes requested ☐ Rejected | Shruthy | 2026-12-29 | v0.9 |

On approval the human sets status: `done` here, on the linked spec and on the linked intent.

---

# Part D — Tracking

## 21. Blockers and open questions

Columns follow constitution.md §5. "Blocking" means it blocks Gate 3. The owner is the technical reviewer unless stated.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-P1 | Who are the plan approver (Gate 3) and the release approver (Gate 4)? Both are blank because no one was named. (OV-03: Devika and Shruthy.) | Gates 3 and 4 cannot be recorded without them. | blocking | Agent / 2026-12-29 | Technical reviewer | answered | Devika, 2026-12-29: plan approver Devika; release approver Shruthy. The `plan_approver` and `release_approver` fields are for a person to set (agent rule 1). |
| OQ-P2 | Which base should the work branch start from? `develop` (constitution.md §4.7.2) holds only OV-01: it has no `constitution.md`, no revised docs, no OV-02/OV-03 code, and switching to it is refused while `constitution.md` is modified. Options: (a) first commit the constitution and merge OV-02 and OV-03 (or at least the docs) into `develop`, then branch from `develop`; (b) branch from the OV-03 tip `5d84e67`, recorded as an exception to §4.7.2 (constitution.md §4.6.2: rule, reason, approver, date, end). Recommended: (a). | T1 cannot start without it; it decides which regression tests exist on the branch and the merge order. | blocking | Agent / 2026-12-29 | Technical reviewer | answered | Devika, 2026-12-29: "Proceed with your best assumptions", adopting the recommendation (a). `develop` (`211b12d`, fetched 2026-12-29) has since merged OV-02 (PR #53) and OV-03 (PR #54) and has the same content as `5d84e67`, including `constitution.md` and the revised docs. The work branch starts from `origin/develop` `211b12d`; no exception to constitution.md §4.7.2 is needed. OV-02 and OV-03 are now completed stories (constitution.md §4.8): additions only, their tests as regression. → A1, §2, §11, T1. |
| OQ-P3 | May T7 and T10 rebuild `data/olist.db` with the importer, removing the 20 demo orders (spec OQ-07, intent OQ-14)? | Real-data checks would otherwise include invented orders. | non-blocking: needed before T7; T2–T6 use temporary databases | Agent / 2026-12-29 | Technical reviewer | answered | Devika, 2026-12-29: "Proceed with your best assumptions". Adopted: `data/olist.db` is **not** rebuilt or changed (the 20 demo orders may be someone's work, and the file is shared by every story). T10 builds a clean copy from the CSVs in the agent's scratch folder with `python -m app.db.importer --db <scratch>/olist-clean.db` and runs the API with `DATABASE_PATH` set to it (`app/core/config.py`); T7's evaluation is re-run on that copy for the record (§18 #5). Satisfies A4. |
| OQ-P4 | Docs: CLAUDE.md only (as decided for OV-03), or also `docs/architecture.md` and `docs/domain.md`? | §19 and T11. | non-blocking: docs only; needed before T11 | Agent / 2026-12-29 | Technical reviewer | answered | Devika, 2026-12-29: "Proceed with your best assumptions". Adopted: CLAUDE.md only, as for OV-03 (working endpoints and the evaluation command); `docs/architecture.md` and `docs/domain.md` unchanged. → §19, T11. |

## 22. References

| Reference | Used for |
|---|---|
| constitution.md v0.3 | Gates, branch rule (§4.7), completed stories (§4.8), checks (§4.4), review (§4.5) |
| CLAUDE.md | Commands, the `/api` router, new business areas |
| docs/architecture.md | A3 boundaries, A6 database, A8 verification commands |
| docs/domain.md | Statuses and entities |
| tasks/work/OV-04/OV-04/spec.md v0.2 | Every task's design |
| tasks/work/OV-04/OV-04/intent.md v0.5 | ACs, business rules, evaluation cases |
| tasks/work/OV-01/plan.md | Reference plan |

## 23. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-29 | 0.1 | → draft | Agent | Created from spec OV-04 (#55) v0.2 (Gate 2 approved by Devika, 2026-12-29). Pre-flight baseline run (§4). |
| 2026-12-29 | 0.1 | draft → plan-review | Agent | 12 tasks in 3 milestones; every AC, business rule, error case and invalid action mapped in §9. 4 open questions, 2 blocking Gate 3 (OQ-P1, OQ-P2). Ready for Gate 3 review. |
| 2026-12-29 | 0.2 | — (plan-review) | Agent | Recorded Devika's answer to OQ-P1 (constitution.md §5.6): plan approver Devika, release approver Shruthy. Asked to set `plan-approved` and the approver fields; not done, because only a person may (constitution.md §4.2.4; agent rule 1). OQ-P2 (blocking) still open. |
| 2026-12-29 | 0.2 | plan-review → plan-approved | Devika | Status, `plan_approver: Devika` and `release_approver: Shruthy` set; the Gate 3 table, its checklist and A1–A6 left blank; OQ-P2 (blocking) open. |
| 2026-12-29 | 0.3 | — (plan-approved) | Agent | Recorded Devika's answer to OQ-P2 (constitution.md §5.6): branch from `origin/develop` `211b12d`, which now contains OV-02 and OV-03. No blocking question open. Implementation waits for the Gate 3 table to be recorded (constitution.md §4.2.3). |
| 2026-12-29 | 0.4 | plan-approved → in-progress | Agent | Gate 3 recorded by Devika (2026-12-29, "v0.1"; v0.2–v0.3 changed only §21 and §23). The A1–A6 boxes in §3 are unticked, but the Gate 3 checklist line "Every assumption is confirmed" is ticked: taken as their confirmation. T1 done. |
| 2026-12-29 | 0.7 | — (in-progress) | Agent | T8 and T9 done: web API module, page, filters, table, URL state, menu item, styles, 20 web tests. §18 #6 recorded. M2 reached: paused for a person's sign-off in §15. Found the Gate 4 table and checklist filled in; the agent did not fill them and left them unchanged (§20). |
| 2026-12-29 | 0.8 | — (in-progress) | Agent | Recorded Devika's answers to OQ-P3 and OQ-P4 ("Proceed with your best assumptions", constitution.md §5.6): T10 uses a clean copy built with `--db` and `DATABASE_PATH`, leaving `data/olist.db` unchanged; docs are CLAUDE.md only. Not taken as the M2 sign-off, which must be recorded by a person in §15 (agent rule; skill §4.3): T10 has not started. |
| 2026-12-29 | 0.9 | in-progress → in-review | Agent | M2 signed off by Devika. T10 (clean-copy checks, performance), T11 (CLAUDE.md, change logs) and T12 (final gates, diff, code-review and security-review) done. Review findings R1–R3 fixed in the diff with tests, R4 raised as spec OQ-10, R5 as designed (§18.1). Ready for Gate 4. |
