---
plan_id: OV-07
title: View demand trends
intent: tasks/work/OV-07/intent.md
spec: tasks/work/OV-07/spec.md
status: in-review
version: 0.8
author: Agent
plan_approver: Devika
release_approver:
created: 2026-12-30
last_updated: 2026-12-30
issue: 7
parent: null
depends_on: []
branch: feature/OV-07-demand-trends
pr: null                     # Stays null until a person gives the PR link (constitution.md §4.7.5).
current_task: null   # all tasks done; waiting for Gate 4
---

# View demand trends — Implementation Plan

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Paths adapted to tasks/work/<STORY-ID>/ per constitution.md §4.1; commit and PR rules replaced per constitution.md §4.7. -->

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
2. **Stop at every gate.** After planning, set `plan-review`. After execution, set `in-review` and leave `pr: null`. In both cases, summarise and end the turn.
3. **Execute the approved plan, not a better idea.** Change only the files in §7. Log any deviation in §18 before making it.
4. **Escalation ladder.** Then stop working, in every case:
   - Scope, business rule or acceptance-criterion change → record it, set the intent to `intent-review`.
   - Contract change (spec §§4–8) → record it, set the spec to `spec-review`.
   - Task or file-list change → record it in §18, set this plan to `plan-review`.
   - Retry limit (§13) reached → record it in §21, set this plan to `blocked`.
5. **Verify before you tick.** A task is done only when its verification command gives the expected result. Never weaken, skip or delete a test to make it pass.
6. **Leave a resumable trail.** Keep `current_task` and §20 (Session handoff) current at the end of every session and task.
7. **Stay within the §13 guardrails.** No commit, push, pull request, force push, data deletion, publishing or deploying (constitution.md §4.7).
8. **Keep the change log** (§23) current on every status change and review round.
9. **Assume visibly, never silently** (constitution.md §5). If anything is unclear, missing or conflicting, raise an open question with your best matching assumption (status `assumed`) and carry on. Stop only for the cases in constitution.md §5.3, which stay `open`. During implementation, also log each assumption as a deviation in §18 and continue; a §5.3 question stops only the tasks it affects.

---

# Part A — Baseline

## 1. Source documents

| Document | Path | Version | Approved on | Approved by |
|---|---|---|---|---|
| Intent | tasks/work/OV-07/intent.md | v0.6 (approved as v0.1; re-approved as v0.4 for OQ-15; `in-delivery`) | 2026-12-30 | Devika |
| Spec | tasks/work/OV-07/spec.md | v0.8 (approved as v0.1; re-approved as v0.6 for OQ-10, OQ-11) | 2026-12-30 | Devika |

**Project docs read**

- [x] constitution.md (v0.5)
- [x] CLAUDE.md
- [x] docs/architecture.md
- [x] docs/domain.md

## 2. Codebase reconnaissance

| Area | Finding (file:line) | Impact on plan |
|---|---|---|
| Router wiring | Module routers are included on the `/api` router (`apps/api/app/main.py:13-24`) | T5 adds one `include_router` line |
| Router pattern | Thin handlers map service exceptions to `HTTPException(detail={"code","message"})` with 422 / 503 (`apps/api/app/modules/orders/router.py:14-35`) | T5 follows it exactly |
| Service pattern | Exceptions carry `code` and `message`; dates bounded as text (`>= start`, `< day after end`) to use the purchase-time index; `sqlite3.OperationalError` → unavailable (`apps/api/app/modules/orders/service.py:30-55, 121-142`) | T2 reuses the approach (not the code: OV-01 files are not edited, spec §13 OQ-07) |
| Data date | `DATA_DATE = date(2018, 6, 30)` (`apps/api/app/modules/risks/service.py:31`); already imported by `investigations/agent.py:41` | T2 imports it (spec §13 OQ-08) |
| Indexes | `olist_orders.order_purchase_timestamp`, `olist_order_items.product_id`, `olist_products.product_category_name` are indexed (`apps/api/app/db/olist.py:74, 89, 133`) | No index needed; spec §10 performance target holds |
| Test fixtures | API tests build temporary Olist-shaped databases from `app.db.olist.TABLES` and open them read-only like `get_db` (`apps/api/tests/test_order_volume.py:12-60`); `conftest.py` only provides `client` | T2–T5 add their own `make_db` with products and translations |
| Web routing | `App.tsx` matches `window.location.pathname` by hand (`apps/web/src/App.tsx:6-27`) | T10 adds a prefix match for `/demand/categories/` |
| Overview | `OverviewPage` keeps the order-volume period and passes it to later sections (`apps/web/src/pages/OverviewPage.tsx:10-23`) | T10 passes `period?.start` to `DemandTrend` |
| Stale responses | `OrderVolume` cancels older requests with an `AbortController` and dims old data while loading (`apps/web/src/features/orders/OrderVolume.tsx:33-63`) | T9 follows the same pattern |
| Chart | `DailyOrdersChart` is plain SVG with keyboard selection, typed on `orders` (`apps/web/src/features/orders/DailyOrdersChart.tsx:1-60`); no table view exists | T8 writes `DailyUnitsChart` and `UnitsTable` in `features/demand` |
| Web tests | Vitest + Testing Library, `fetch` stubbed with `vi.stubGlobal` (`apps/web/tests/order-volume.test.tsx:1-40`) | T7–T10 tests follow it |
| Branches | Local `develop` is stale (scaffold, `38c7e4a`); `origin/develop` holds OV-01 to OV-13 and has moved to `740a8c5` on the remote. The current branch `feature/DR-07-investigate-suggest-action` (`7699301`) is `origin/develop` plus 3 commits | T1 branches from an up-to-date `origin/develop` (§21 OQ-01) |
| Tooling | `uv` is not installed; `apps/api/.venv` exists | API tests run with `.venv/Scripts/python.exe -m pytest -q` (skill §4.5) |

## 3. Assumptions

| ID | Assumption | Confirmed at Gate 3 |
|---|---|---|
| A1 | T1 runs `git fetch origin` and creates `feature/OV-07-demand-trends` from `origin/develop`, because local `develop` is stale (§21 OQ-01). | ☑ |
| A2 | The §4 baseline was taken on the current branch. T1 re-runs it on the new branch and records it there (§21 OQ-02). | ☑ |
| A3 | The real-data figures (6,709 / 6,791 / "−1%", the category lists) are checked by a manual, read-only step in T6, not by a pytest. Tests use temporary databases, and `data/olist.db` is gitignored (§21 OQ-03). | ☑ |
| A4 | No milestone pauses for a person: the story uses no AI, and the gates are the checkpoints (§21 OQ-04). | ☑ |
| A5 | Accepted spec assumptions OQ-01 to OQ-09 (spec v0.2 §13) apply as written. | ☑ |

## 4. Pre-flight baseline

Run on 2026-12-30, before any change. Run from the repo root unless stated.

| Check | Command | Result before changes |
|---|---|---|
| Working tree / branch | `git status --short`; `git branch --show-current` | Dirty only with this story's untracked docs (`?? tasks/work/OV-07/`); on `feature/DR-07-investigate-suggest-action` (`7699301`) |
| Install | N/A: `node_modules` and `apps/api/.venv` already present | Not run |
| Lint | N/A: there is no linter yet (constitution.md §4.4.2) | Skipped |
| API tests | `.venv/Scripts/python.exe -m pytest -q` (from `apps/api`; `uv` not installed) | 627 passed in 22.49s |
| Web tests | `npm run test:web` | 221 passed (221) |
| Typecheck | `npm run typecheck` | `tsc --noEmit`: no errors |
| Build | `npm run build:web` | Built in 538ms (`index-CACYHIIl.js` 255.86 kB) |

---

# Part B — Plan

## 5. Approach summary

The backend comes first: the response schemas, then the daily units and periods (spec §7.1), then the label test (§7.2), then the category check (§7.3), then the router. Each step is tested against small temporary databases. With the API settled, one read-only check against the real data confirms the figures the intent quotes. The web app follows: the API module and formatters, the chart and table, the overview section with its category lists, and finally the category page, its route and the overview wiring. Docs and the full quality gates and reviews come last. This order means each layer is built on a tested contract below it. No existing story's behaviour changes, so the regression suites run unchanged at each milestone.

## 6. Milestones and checkpoints

| Milestone | Tasks | Exit criteria (all green) | Pause for human? |
|---|---|---|---|
| M1 API | T1–T6 | `tests/test_demand.py` passes; full API suite passes with no regression; T6 figures match | No (§21 OQ-04) |
| M2 Web | T7–T11 | `tests/demand.test.tsx` passes; full web suite, typecheck and build pass | No |
| M3 Rework (spec v0.7) | T14–T17 | `tests/test_demand.py` and `tests/demand.test.tsx` pass with the new tests; real-data check gives 665 days from `from=0001-01-01` | No |
| M4 Finish | T18 (T13 superseded) | All §16.2 checks green; intent §13 cases pass; code review and security review done, findings handled | No (Gate 4 follows) |

## 7. Files to change

| File | Change | Purpose | Tasks |
|---|---|---|---|
| `apps/api/app/modules/demand/__init__.py` | new | Package marker | T2 |
| `apps/api/app/modules/demand/schemas.py` | new | Response models (spec §6.1); `chart_start_limited` (spec v0.7) | T2, T14 |
| `apps/api/app/modules/demand/service.py` | new | Periods, daily units, labels, category check (spec §7); first order day `F` and the chart-start limit (spec §7.1 step 2) | T2, T3, T4, T14 |
| `apps/api/app/modules/demand/router.py` | new | `GET /demand/trend`, `GET /demand/categories/{key}` (spec §6.1, §8) | T5 |
| `apps/api/app/main.py` | modify | Include the demand router under `/api` | T5 |
| `apps/api/tests/test_demand.py` | new | API tests (§9) | T2–T5, T14 |
| `apps/web/src/features/demand/api.ts` | new | Types, fetch functions, error kinds, formatters (spec §6.1–6.2); `chart_start_limited` type | T7, T16 |
| `apps/web/src/features/demand/DailyUnitsChart.tsx` | new | SVG chart (spec §6.2) | T8 |
| `apps/web/src/features/demand/UnitsTable.tsx` | new | "Show values as a table" (spec §6.2) | T8 |
| `apps/web/src/features/demand/CategoryList.tsx` | new | Increasing and decreasing lists (spec §6.2) | T9 |
| `apps/web/src/features/demand/DemandTrend.tsx` | new | Overview section (spec §6.2); "chart start limited" message | T9, T16 |
| `apps/web/src/pages/CategoryDemandPage.tsx` | new | Category page (spec §6.2) | T10 |
| `apps/web/src/App.tsx` | modify | Route `/demand/categories/<key>` | T10 |
| `apps/web/src/pages/OverviewPage.tsx` | modify | Render `DemandTrend` after `DeliveryPerformance` | T10 |
| `apps/web/src/styles/app.css` | modify | Styles for the new section, lists and table | T11 |
| `apps/web/tests/demand.test.tsx` | new | Web tests (§9) | T7–T10, T16 |
| `CLAUDE.md` | modify | Add the two endpoints and the page to "Project state"; the chart-start limit | T12, T17 |
| `tasks/work/OV-07/plan.md`, `spec.md`, `intent.md` | modify | Tracking only (status, evidence, change logs) | all |

## 8. Task breakdown

| # | Task | Spec/intent refs | Files | Depends on | Verification command + expected result | Done |
|---|---|---|---|---|---|---|
| T1 | Set the plan to `in-progress`. Fetch, create and switch to `feature/OV-07-demand-trends` from `origin/develop`, set `branch:`, and re-run the §4 baseline there. | §3 A1, A2 | plan.md | — | `git branch --show-current` → `feature/OV-07-demand-trends`; the API and web suites pass; results recorded in §14 | ☑ |
| T2 | Schemas, plus the service for periods, the daily series, totals and the change (§7.1); `DemandDataUnavailable`. | spec §6.1, §7.1; S1, S2, S6, S7; BR97–BR100, BR104, BR107, BR109 | demand/`__init__.py`, `schemas.py`, `service.py`; `tests/test_demand.py` | T1 | `.venv/Scripts/python.exe -m pytest tests/test_demand.py -q` (from `apps/api`) → all pass | ☑ |
| T3 | Category units and the label test (§7.2): volume, size, exact binomial chance test, sort, cut to five, names and `uncategorised`. | spec §7.2; S3; BR101–BR103 | `service.py`; `tests/test_demand.py` | T2 | same command → all pass | ☑ |
| T4 | Category page service (§7.3): key check, per-category series, `CategoryNotFound`. | spec §7.3; S4; BR105 | `service.py`; `tests/test_demand.py` | T3 | same command → all pass | ☑ |
| T5 | Router and `main.py` wiring; HTTP tests for 200, 422 `CATEGORY_NOT_FOUND`, 503 `DEMAND_DATA_UNAVAILABLE` and both 503 messages. | spec §6.1, §8; BR105, BR108 | `router.py`, `main.py`; `tests/test_demand.py` | T4 | same command → all pass; then the full API suite → 627 + new, 0 failed | ☑ |
| T6 | Manual read-only check against `data/olist.db`: call both endpoints through `TestClient`. | intent §13 case 1; AC-104, AC-106, AC-107, AC-113 | none | T5 | `total` 6,709, `previous_total` 6,791, `change_percent` ≈ −1.21; `chart.days` 56 ending 2018-06-30; increasing headed by health_beauty (+230), decreasing by furniture_decor (−147), 5 each; recorded in §16.1 | ☑ |
| T7 | Web `api.ts`: types, `fetchDemandTrend(from?)`, `fetchCategoryDemand(key)`, error kinds (`unavailable`, `not-found`), `formatChange`, `formatCount`, period-line formatter. | spec §6.1–6.2; BR100 | `features/demand/api.ts`; `tests/demand.test.tsx` | T5 | `npm run test:web -- demand` → all pass | ☑ |
| T8 | `DailyUnitsChart` and `UnitsTable`. | spec §6.2; S5; BR107 | `DailyUnitsChart.tsx`, `UnitsTable.tsx`; `tests/demand.test.tsx` | T7 | same command → all pass | ☑ |
| T9 | `CategoryList` and `DemandTrend`: loading, error, stale-response, date range note and empty-list sentences. | spec §6.2; S1–S3, S6, S7; BR103, BR104, BR108 | `CategoryList.tsx`, `DemandTrend.tsx`; `tests/demand.test.tsx` | T8 | same command → all pass | ☑ |
| T10 | `CategoryDemandPage`, the `App.tsx` route and the `OverviewPage` wiring. | spec §6.2–6.3; S4; BR105, BR108 | `CategoryDemandPage.tsx`, `App.tsx`, `OverviewPage.tsx`; `tests/demand.test.tsx` | T9 | same command → all pass; `npm run test:web` → 221 + new, 0 failed; `npm run typecheck` → no errors | ☑ |
| T11 | Styles, using theme variables only. | spec §6.2, §10 accessibility | `styles/app.css` | T10 | `npm run build:web` → success; manual look at the overview and a category page in `npm run dev:web` + `npm run dev:api` | ☑ |
| T12 | Update the project docs listed in §19. | §19 | `CLAUDE.md`; intent and spec change logs | T11 | docs reviewed against §17 | ☑ |
| T13 | Run the full quality gates and the intent evaluation cases; read the diff; run `code-review` and `security-review` (the change adds SQL); handle findings. | §16; intent §13; skill §4.5–4.7 | — | T12 | All §16.2 checks green; all intent §13 cases pass; review findings recorded with the stage each went back to || ☐ superseded by T18 (spec v0.7 rework) |
| T14 | API rework for spec v0.7 §7.1 step 2: `first_order_day` (`MIN(order_purchase_timestamp)` in `olist_orders`, one bound-free indexed query), `floor`, `chart_start = max(requested, floor)`, `chart_start_limited` in `DemandTrend`; tests (§9 rows marked T14). `test_ac111_from_query_parameter_moves_the_chart` gets an order on 2018-01-01 in its fixture, because under BR104 v0.4 a database whose first order is on `D` no longer lets the chart reach 2018-01-01 (§18 #4). Repeats the `from` part of T2. | spec §6.1, §7.1 step 2, §13 OQ-10, OQ-11, OQ-12; intent BR104, AC-111 | `schemas.py`, `service.py`; `tests/test_demand.py` | T12 | `cd apps/api && .venv/Scripts/python.exe -m pytest tests/test_demand.py -q` → all pass; then the full API suite → no regression | ☑ |
| T15 | Real-data check, read-only, through `TestClient`: default (56 days, figures unchanged), `from=2018-01-01` (181 days, flag false), `from=2016-09-04` (665 days, flag false), `from=0001-01-01` (665 days from 2016-09-04, flag true), timing. Repeats T6 for `from`. | intent §13 cases 1, 4, 7; AC-111 | none | T14 | as stated; default request under 1 s warm | ☑ |
| T16 | Web rework: `chart_start_limited` in `api.ts`; `DemandTrend` shows "The chart starts on <chart.start long date>, the first day with recorded orders." when it is true; tests (§9 rows marked T16). Repeats part of T7 and T9. | spec §6.2; intent §11 | `api.ts`, `DemandTrend.tsx`; `tests/demand.test.tsx` | T15 | `npm run test:web -- demand` → all pass; `npm run test:web`, `npm run typecheck`, `npm run build:web` → pass | ☑ |
| T17 | `CLAUDE.md`: say that `from` never moves the chart before the first recorded order day. Repeats T12. | §19 | `CLAUDE.md` | T16 | docs reviewed against §17 | ☑ |
| T18 | Final checks (replaces T13): full §16.2 gates, intent §13 cases 1–7, diff read, `code-review` and `security-review` (SQL changed), findings handled; then `in-review`. | §16; intent §13; skill §4.5–4.8 | — | T17 | All §16.2 checks green; all §16.1 rows Pass; review findings handled | ☑ |

**Rework after spec v0.7 (2026-12-30).** Spec v0.6 (re-approved) limits the chart start to the first recorded order day `F`. Repeated: the `from` part of T2 and T6 (as T14, T15), part of T7 and T9 (as T16), T12 (as T17) and T13 (as T18). Evidence from T1–T12 stays; T3, T4, T5 (except one HTTP test fixture, §18 #4), T8, T10 and T11 are not affected.

**T3 detail**

| Field | Value |
|---|---|
| Goal | Label exactly the categories that meet intent BR101, with no floating-point edge cases. |
| Steps | 1. Query units per category for both periods in one grouped query. 2. For each category, apply volume (`n ≥ 20`), size (`b = 0` or `|a−b|·100 ≥ 15·b`) and chance (`2·Σ C(n,i) · 20 < 2ⁿ`, all in integers). 3. Split by direction, sort by `|a−b|` desc, then name casefold, then key; cut to 5. |
| Done when | Boundary tests pass: 19 vs 20 units; 14.9% vs 15.0%; p just below vs just above 0.05 (n = 27: 7 → 20 gives p ≈ 0.019, labelled; 8 → 19 gives p ≈ 0.052, not labelled; checked with `math.comb` on 2026-12-30); a = b; b = 0; ties in ordering; a sixth qualifying category dropped. |
| Rollback | Revert `service.py` and the T3 tests to their T2 state. |

## 9. Test plan

All API tests are in `apps/api/tests/test_demand.py`, and all web tests in `apps/web/tests/demand.test.tsx`. API fixtures are temporary Olist-shaped databases (orders, items, products, translations); web fixtures stub `fetch`.

| AC/rule | Test file | Test name | Level | Task | Fixtures |
|---|---|---|---|---|---|
| AC-104 | test_demand.py | "AC-104: default chart is the 56 days ending on D, zeros filled" | integration | T2 | sparse days around `D` |
| AC-104 | demand.test.tsx | "AC-104: section states D and draws 56 bars" | UI | T9 | trend fixture |
| AC-105 | test_demand.py | "AC-105: each item counts once on its purchase day, cancelled included, item-less orders add nothing" | integration | T2 | 2-unit cancelled order on `D`; order with no items |
| AC-106 | test_demand.py | "AC-106: totals and change use the fixed periods; null when previous is 0" | integration | T2 | known totals |
| AC-106 | demand.test.tsx | "AC-106: total and signed whole-percent change; 'No earlier units to compare'" | UI | T9 | −1.21 → "−1%"; null |
| AC-107 | test_demand.py | "AC-107: at most five per direction, sorted by change in units, then name" | integration | T3 | 6 qualifying increases; ties |
| AC-107 | demand.test.tsx | "AC-107: lists show both units, change and the label in words" | UI | T9 | lists fixture |
| AC-108 | test_demand.py | "AC-108: under 20 units, under 15%, or could-be-chance are never labelled" | unit | T3 | boundary cases (T3 detail) |
| AC-108 | test_demand.py | "AC-108: 3 → 9 units (+200%) is not labelled" | unit | T3 | intent §13 case 2 |
| AC-109 | test_demand.py | "AC-109: category endpoint gives that category's 56 days, totals and change" | integration | T4 | two categories |
| AC-109 | demand.test.tsx | "AC-109: selecting a listed category opens its page with a way back" | UI | T10 | category fixture |
| AC-110 | demand.test.tsx | "AC-110: the table lists every day and the period totals match" | UI | T8 | trend fixture |
| AC-111 | test_demand.py | "AC-111: from before D−55 moves only the chart start; from after D leaves 56 days" | integration | T2 | `from` = 2018-01-01, 2018-09-20 |
| AC-111 | test_demand.py | "AC-111: from before the first recorded order day starts the chart on that day, flag true" | integration | T14 | first order 2018-01-01; `from` 2017-06-01 and 0001-01-01 |
| AC-111 | test_demand.py | "AC-111: from on or after the first recorded order day is not limited" | integration | T14 | `from` = F and F+1 |
| AC-111 | test_demand.py | "OQ-11/OQ-12: first order inside the 56 days keeps 56 days, flag false; no orders keeps 56 days" | integration | T14 | first order on `D`; orders table empty |
| AC-111 | test_demand.py | "AC-111: GET from=0001-01-01 answers 200 with chart.start = F and chart_start_limited true" | integration | T14 | HTTP |
| AC-111 | demand.test.tsx | "AC-111: 'chart starts on …' message shown only when chart_start_limited is true" | UI | T16 | limited and not-limited fixtures |
| AC-111 | test_demand.py | "AC-111: unknown category answers 422 CATEGORY_NOT_FOUND" | integration | T5 | — |
| AC-111 | demand.test.tsx | "AC-111: date range note shown; 'This category was not found.' with back link" | UI | T9, T10 | 422 stub |
| AC-112 | test_demand.py | "AC-112: missing tables answer 503 DEMAND_DATA_UNAVAILABLE with each endpoint's message" | integration | T5 | database without `olist_order_items` |
| AC-112 | demand.test.tsx | "AC-112: unavailable message, no figures; other sections still render" | UI | T9, T10 | 503 stub |
| AC-113 | test_demand.py | "AC-113: sales after D change nothing" | integration | T2 | orders on `D+1` and 2018-10-11 |
| AC-114 | existing suites | full API and web suites | regression | T5, T10, T14, T16, T18 | existing |
| BR98 | test_demand.py | "BR98: D is OV-04's DATA_DATE" | unit | T2 | — |
| BR105 | test_demand.py | "BR105: uncategorised key and untranslated names" | integration | T4 | product with NULL category; category without translation |
| BR109 | test_demand.py | "BR109: retail store data is never read" | integration | T2 | database without `retail_store_inventory` still answers 200 |
| Stale responses | demand.test.tsx | "a newer from cancels the older request" | UI | T9 | two deferred stubs |

**Regression:** the full API suite (627 at baseline) and web suite (221 at baseline) run at T5, T10 and T13. They cover OV-01 to OV-04, DR-04, OV-13, DR-06 and DR-07.

## 10. Environment and commands

| Purpose | Command | Run from |
|---|---|---|
| Install | `npm install`; API venv already present (`apps/api/.venv`) | repo root |
| Run | `npm run dev:api` (needs uv; else `.venv/Scripts/python.exe -m uvicorn app.main:app --reload` from `apps/api`) and `npm run dev:web` | repo root |
| Single test | `.venv/Scripts/python.exe -m pytest tests/test_demand.py -q` · `npm run test:web -- demand` | `apps/api` · repo root |
| Full tests | `.venv/Scripts/python.exe -m pytest -q` · `npm run test:web` | `apps/api` · repo root |
| Lint | N/A: no linter yet | — |
| Typecheck | `npm run typecheck` | repo root |
| Build | `npm run build:web` | repo root |
| Reset data | N/A: nothing is written; tests use temporary databases | — |

## 11. Rollout and rollback

| Aspect | Approach |
|---|---|
| Branch/PR strategy | One branch, `feature/OV-07-demand-trends`, from `origin/develop`. The agent never commits, pushes or opens the PR; the person does, into `develop`. |
| Feature flag | None |
| Data migration order | None: no stored data |
| Rollback steps | Discard the uncommitted changes on the branch (by the person), or revert the merge. The new module and components are additive; removing the `main.py`, `App.tsx` and `OverviewPage.tsx` lines restores the §4 baseline. |
| Local data reset impact | None |

## 12. Delivery risks

| Risk | Likelihood | Impact | Mitigation / early warning |
|---|---|---|---|
| `origin/develop` has moved (740a8c5) and may conflict with this work or change the regression count | Medium | Low | T1 fetches and re-runs the baseline on the new branch |
| Off-by-one in the 28/56-day windows | Medium | Medium | Window tests with orders on `D−55`, `D−56`, `D−27`, `D−28` and `D+1` (T2) |
| Exact-test boundary misjudged by hand | Low | Medium | Integer-only comparison; boundary pairs computed in the test with `math.comb` and checked by hand (T3 detail) |
| Timestamps at 23:59:59 on `D` excluded by the text bound | Low | Medium | Test an order at `D 23:59:59` (T2) |
| Overview gets slower with one more section | Low | Low | T6 times the real request (target < 1 s, spec §10) |

## 13. Agent execution guardrails

| Guardrail | Rule |
|---|---|
| Allowed commands | Commands in §10; read-only git commands; `git fetch origin` and creating or switching to the story branch (T1). |
| Forbidden actions | Commit, stage, push, force push, opening a PR, editing a GitHub issue; deleting data; writing to `data/olist.db`; editing files outside §7, including OV-01 to OV-04 files (constitution.md §4.7, §4.8). |
| May add dependencies? | No. The spec approves none. |
| Commit policy | No commits by the agent. Every change stays uncommitted; §17 records the files per task. |
| Retry limit before blocked | 3 failed attempts at the same verification. |
| Subagents/parallelism | None; tasks run in order. The review skills may use their own agents. |
| Human checkpoints | Gate 3 (this plan) and Gate 4 (release). No milestone pause (§21 OQ-04). |

---

## GATE 3 — Plan approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status plan-approved. -->

**Approver checklist**

- [x] Every spec requirement is covered by a task (§8), and every intent AC has a test (§9).
- [x] Tasks are small and ordered, each with a concrete verification command (§8).
- [x] The file list is complete, with nothing out of scope (§7).
- [x] Every assumption is confirmed (§3).
- [x] No `open` blocking question in §21 (constitution.md §5.3); every `assumed` question in §21 is reviewed. Approving accepts each assumption unless it is overridden in Notes, and the agent then records it as `answered` ("Assumption accepted at Gate 3").
- [x] The baseline is recorded (§4).
- [x] Guardrails and checkpoints are acceptable (§§6, 13).
- [x] Rollback and risks are acceptable (§§11–12).

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-30 | v0.1 |
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-30 | v0.6 |

On approval the human sets status: `plan-approved`.

---

# Part C — Execution and verification

## 14. Progress log

| Date/time | Task | Outcome | Result | Commit |
|---|---|---|---|---|
| 2026-12-30 | — | Plan created; baseline recorded in §4 | — | — (no commits by the agent) |
| 2026-12-30 | T1 | `git fetch origin` (develop 6438e34 → 740a8c5); `git switch -c feature/OV-07-demand-trends origin/develop`; `git branch --unset-upstream` (§18 #1). Baseline on the new branch: API 380 passed in 11.39s; web 177 passed (8 files); typecheck no errors; build success. DR-07 is not in `develop`, so its tests are not in this branch (§18 #2). | ☑ Pass | —
| 2026-12-30 | T2 | `demand/__init__.py`, `schemas.py`, `service.py` (periods, daily series, totals, change); tests for AC-104, AC-105, AC-106, AC-111 (`from`), AC-113, BR98, BR109. First run: 4 failed, because the test fixture rebuilt the database at the same path (`table "olist_orders" already exists`); fixed the fixture to use one file per build. Then `pytest tests/test_demand.py -q -k "<T2 tests>"` → 10 passed | ☑ Pass | — |
| 2026-12-30 | T3 | Label test (`label_for`, `is_unlikely_chance`, exact integers via `math.comb`), category query, sort and cut; tests for AC-107, AC-108 (boundaries 20/7 vs 19/8, 15/5 vs 15/4, ±15% at 1,000, an exhaustive check against the binomial p for n = 20–59), BR105 names | ☑ Pass | 16 passed |
| 2026-12-30 | T4 | `find_category`, `category_demand`; tests for AC-109, BR105 (`uncategorised`), unknown keys including a quote-injection string → `CategoryNotFound` | ☑ Pass | 7 passed |
| 2026-12-30 | T5 | `router.py`; `main.py` includes `demand_router` under `/api`; HTTP tests: 200 shapes, `from`, 422 `CATEGORY_NOT_FOUND`, 503 `DEMAND_DATA_UNAVAILABLE` with each endpoint's message for three missing tables, missing file, aggregates only. `pytest tests/test_demand.py -q` → 44 passed in 2.16s; full suite → 424 passed in 13.71s (380 + 44, 0 failed) | ☑ Pass | — |
| 2026-12-30 | T6 | Read-only `TestClient` calls on `data/olist.db`: `/api/demand/trend` → 200, `data_date` 2018-06-30, chart 2018-05-06…2018-06-30 (56), total 6,709, previous 6,791, change −1.21%; increasing beleza_saude 623→853 (+230), pet_shop +50, papelaria +41, moveis_sala +16, sinalizacao_e_seguranca +12; decreasing moveis_decoracao 526→379 (−147), ferramentas_jardim −42, cool_stuff −36, moveis_escritorio −29, livros_tecnicos −20 (food_drink, the 6th, cut). `from=2018-01-01` → chart 181 days, total and lists unchanged. `/categories/beleza_saude` → name health_beauty, 56 days, 853 vs 623 (+36.92%), daily sum 1,476. `/categories/nope` → 422 CATEGORY_NOT_FOUND. Timing: first (cold) request 2,657 ms; warm, three runs 723–792 ms (daily query ~210 ms, category query ~520 ms), under the 1 s target; both queries use the purchase-time index | ☑ Pass | — |
| 2026-12-30 | T7 | `features/demand/api.ts`: types, `fetchDemandTrend`, `fetchCategoryDemand` (key encoded), error kinds, formatters; 6 tests | ☑ Pass | — |
| 2026-12-30 | T8 | `DailyUnitsChart.tsx`, `UnitsTable.tsx` (`<details>` "Show values as a table", own table classes); 3 tests | ☑ Pass | — |
| 2026-12-30 | T9 | `CategoryList.tsx`, `DemandTrend.tsx`; 7 tests. Three tests first failed on duplicate text (each total is in both the figure and the table footer) and one on two "group" roles (`<details>`); the tests were changed to read the figure by its label and the chart by its name. No product code changed for these | ☑ Pass | — |
| 2026-12-30 | T10 | `CategoryDemandPage.tsx`, `App.tsx` route, `OverviewPage.tsx` wiring. First wiring as a `<section>` with an alert broke 4 tests of completed stories (OV-03 BR11 overview, AC-30 overview; OV-13 AC-57, AC-67); undone, suite re-run green (177), then rebuilt as a labelled region with status messages, as OV-13 does (§18 #3). Overview tests then showed the two category lists were `<section>`s too (5 sections with real data); changed to labelled regions. `npm run test:web -- demand` → 28 passed; `npm run test:web` → 205 passed (9 files); `npm run typecheck` → no errors | ☑ Pass | — |
| 2026-12-30 | T11 | `app.css` demand styles (theme variables only); number cells right-aligned (specificity fixed). `npm run build:web` → built in 347ms. Running app: the person's own dev servers already held ports 8000 and 5173 (not started or stopped by the agent); the agent ran its API on port 8001: `/api/demand/trend` 200 (6,709 / 6,791), `/categories/nope` 422 CATEGORY_NOT_FOUND, `/categories/beleza_saude` 200, `/api/orders/volume` 200; then stopped that process (pid 30392). The pages were not viewed in a browser | ☑ Pass (visual check outstanding) | — |
| 2026-12-30 | T12 | `CLAUDE.md`: endpoints, page, measure and the `demand` area | ☑ Pass | — |
| 2026-12-30 | T13 | All gates green (§16.2). Diff read: only §7 files plus tracking docs; no debug code; SQL values all bound with `?`, the `.format` calls choose among fixed fragments only. `code-review`: 1 finding (unbounded `from`), sent back to the spec (§21 OQ-05). `security-review`: no findings. T13 left open until the spec decision | ☐ Waiting | — |
| 2026-12-30 | T14 | `first_order_day`, `ChartStart`, `chart_start(periods, from, first_day)`, `chart_start_limited`; 7 new tests (limited at F, any status counts, F and F+1 not limited, F inside the 56 days keeps 56 days and no flag (spec OQ-12), F on the 56th day, no orders, orders after D, HTTP `from=0001-01-01` → 665 days). `test_ac111_from_query_parameter_moves_the_chart` got an order on 2018-01-01 (§18 #4). First run: 1 failed, `test_ac104_get_trend_returns_the_spec_fields`, because the response has the new spec field; its expected field set now includes `chart_start_limited` (§18 #5). Then `pytest tests/test_demand.py` → 51 passed; full API suite → 431 passed in 11.48s | ☑ Pass | — |
| 2026-12-30 | T15 | Read-only `TestClient` on `data/olist.db`: default → 2018-05-06…06-30 (56), flag false, 6,709 / 6,791, −1.21%, 5 + 5 categories; `from=2018-01-01` → 181 days, limited false; `from=2016-09-04` → 665 days, limited false; `from=0001-01-01` → 2016-09-04…2018-06-30 (665), limited true, figures unchanged. Warm default request 429–438 ms; the first-day query 0.4 ms (`SEARCH olist_orders USING COVERING INDEX ix_olist_orders_order_purchase_timestamp`) | ☑ Pass | — |
| 2026-12-30 | T16 | `api.ts` type; `DemandTrend` shows "The chart starts on <date>, the first day with recorded orders." when `chart_start_limited`; 2 tests (shown at 665 days with the range note; absent at 181 days). An edit script first wrote LF into the CRLF file; fixed, file is CRLF only. `npm run test:web -- demand` → 30 passed; `npm run test:web` → 207 passed (9 files); typecheck clean; build in 343ms | ☑ Pass | — |
| 2026-12-30 | T17 | `CLAUDE.md`: `from` never moves the chart before the first recorded order day; `chart_start_limited` | ☑ Pass | — |
| 2026-12-30 | T18 | Diff read: only §7 files plus tracking docs; no debug code; every SQL value bound, `.format` picks fixed fragments only. `code-review`: 2 findings, both fixed in the diff: (1) a non-ISO purchase timestamp gave a bare 500, now 503 `DEMAND_DATA_UNAVAILABLE` on both endpoints (`ValueError` caught with `sqlite3.Error`; 3 parametrised tests; §18 #6; spec §13 OQ-13); (2) the chart kept the old Tab bar when `from` made it longer; `DailyUnitsChart` is keyed on `chart.start` in `DemandTrend`, with a test that fails without the fix (checked by removing the key) and passes with it. `security-review`: no findings. Final gates: API 434 passed in 11.26s; web 208 passed (9 files); typecheck exit 0; build in 307ms | ☑ Pass | — |

## 15. Milestone sign-offs

| Milestone | Exit criteria met | Evidence | Signed off by | Date |
|---|---|---|---|---|
| M1 API | ☑ | §14 T2–T6; 44 new tests, 424 passed | agent: exit criteria met | 2026-12-30 |
| M2 Web | ☑ | §14 T7–T11; 205 web tests, typecheck, build | agent: exit criteria met | 2026-12-30 |
| M3 Rework (spec v0.7) | ☑ | §14 T14–T17; 51 demand API tests, 30 demand web tests; real data 665 days | agent: exit criteria met | 2026-12-30 |
| M4 Finish | ☐ | §14 T18; §16 | | |

## 16. Verification evidence

### 16.1 Acceptance criteria results

| AC | Test (from §9) | Result | Evidence |
|---|---|---|---|
| AC-104 | AC-104 API and UI tests | ☑ Pass | API `test_ac104_default_chart…`, `test_ac104_get_trend…`; UI "AC-104…" (3); T6: 56 days ending 2018-06-30 |
| AC-105 | AC-105 API test | ☑ Pass | `test_ac105_each_item_counts_once…` (2-unit cancelled order adds 2; item-less order adds 0) |
| AC-106 | AC-106 API and UI tests; T6 | ☑ Pass | `test_ac106_totals…`, `…none_when…`; UI change/No earlier tests; T6: 6,709 vs 6,791, −1.21% → "−1%" |
| AC-107 | AC-107 API and UI tests; T6 | ☑ Pass | `test_ac107_at_most_five…`, `…ignore_the_date_range…`; UI lists test; T6: 5 each way, sixth decrease cut |
| AC-108 | AC-108 API tests | ☑ Pass | `test_ac108_*` (9 boundary cases, exhaustive p-value check n = 20–59, ±15% at 1,000, small/chance categories not listed); UI empty lists |
| AC-109 | AC-109 API and UI tests | ☑ Pass | `test_ac109_*` (3); UI page and route tests; T6 `/categories/beleza_saude` 200 |
| AC-110 | AC-110 UI test | ☑ Pass | UI "AC-110: the table lists every day and the period totals match" |
| AC-111 | AC-111 API and UI tests | ☑ Pass | `test_ac111_from_*` (3), `…unknown_category…` (4 keys, incl. a quote string), HTTP 422; UI note, `from` passing, not-found page, overview start-date change  Earlier evidence kept; the chart-start limit is not yet covered.  Rework (T14–T16): 7 API tests for the limit (`test_ac111_from_before_the_first_recorded_order_day…`, `…_is_not_limited`, `test_oq11_*`, `test_ac111_get_very_early_from…`), 2 UI tests for the message; T15 real data 665 days from 2016-09-04. |
| AC-112 | AC-112 API and UI tests | ☑ Pass | `test_ac112_missing_tables…` (6), `…missing_database_file…`; UI unavailable (section, page, overview others still working)  Plus `test_ac112_malformed_purchase_timestamp_answers_503_not_500` (3 cases, T18). |
| AC-113 | AC-113 API test; T6 | ☑ Pass | `test_ac113_sales_after_d_change_nothing` (23:59:59 on D counts; D+1 and October orders do not) |
| AC-114 | Full suites at T13 | ☑ Pass | Full suites: API 424 passed (380 before + 44), web 205 passed (177 before + 28); OV-01 to OV-04, DR-04, OV-13, DR-06 tests unchanged and passing  Before the rework.  After the rework (T18): API 434 passed (380 + 54), web 208 passed (177 + 31); no existing test changed except the two OV-07 tests in §18 #4, #5. |

### 16.2 Final quality gates

The "After" column below is from T18, after the spec v0.7 rework (T13's figures: API 424, web 205).

| Check | Command | Before (§4) | After | Regression? |
|---|---|---|---|---|
| Lint | N/A | Skipped (no linter) | Skipped (no linter) | No |
| API tests | `.venv/Scripts/python.exe -m pytest -q` | 380 passed (new branch, §18 #2) | 434 passed in 11.26s | No |
| Web tests | `npm run test:web` | 177 passed (new branch, §18 #2) | 208 passed (9 files) | No |
| Typecheck | `npm run typecheck` | No errors | No errors (exit 0) | No |
| Build | `npm run build:web` | Success | Built in 307ms | No |
| Code review | `code-review` skill | N/A | T13: 1 finding (unbounded `from`), went back to the intent and spec (OQ-15 / OQ-10), carried by T14–T16. T18: 2 findings, both fixed in the diff: non-ISO timestamp 500 → 503 (§18 #6); chart Tab bar after a longer chart (key on `chart.start`) | No |
| Security review | `security-review` skill | N/A | T13 and T18: no findings (SQL binding incl. the new first-day query, `from` handling, error bodies, path handling, URL encoding, rendered strings, response fields) | No |
| Manual check of the running app | Read-only `TestClient` on `data/olist.db` (T6, T15); the person's dev servers hold 8000 and 5173 | N/A | Endpoints answer as expected; pages not viewed in a browser: for the person | No |

### 16.3 Intent test evaluation cases

| Case (intent §13) | Ideal output | Actual output | Result |
|---|---|---|---|
| 1 | 56 daily values ending 30 June 2018; 6,709 units, "−1%" against 6,791; health & beauty increasing, furniture & decor decreasing | 56 values ending 30 June 2018; 6,709 vs 6,791, −1.21% ("−1%"); health_beauty first increase (+230), furniture_decor first decrease (−147) (T6) | ☑ Pass |
| 2 | 3 → 9 units: not labelled, not listed | `label_for(9, 3)` → None; not listed (`test_ac108_…` parametrised case) | ☑ Pass |
| 3 | 2-unit cancelled order on `D` adds 2 | 2-unit cancelled order on D adds 2 (`test_ac105_…`) | ☑ Pass |
| 4 | Range from 1 January 2018: chart 1 January–30 June; figures unchanged; note shown | from 2018-01-01: chart 1 January–30 June (181 days); total and lists unchanged; note shown (API, UI and T6) | ☑ Pass |
| 5 | Database unreadable: unavailable message; other sections load | Missing tables → 503 with the message; UI shows it and the other overview sections load (`test_ac112_…`, UI AC-112) | ☑ Pass |
| 6 | health & beauty page: its 56 values, total, change and table | beleza_saude page: 56 values, 853 vs 623 (+37%), table, way back (T6, UI AC-109) | ☑ Pass |
| 7 | Range from 1 January 2000: chart from 4 September 2016 to 30 June 2018; "chart starts on" message and the date range note; figures unchanged | Any `from` before 2016-09-04 (checked with 0001-01-01): chart 2016-09-04…2018-06-30, 665 days, `chart_start_limited` true, 6,709 / 6,791 unchanged (T15); UI shows "The chart starts on 4 September 2016, the first day with recorded orders." and the range note (T16) | ☑ Pass |

## 17. Files actually changed

| File | Change | In §7? | Deviation (§18 #) |
|---|---|---|---|
| `apps/api/app/modules/demand/__init__.py` | new (T2) | Yes | — |
| `apps/api/app/modules/demand/schemas.py` | new (T2) | Yes | — |
| `apps/api/app/modules/demand/service.py` | new (T2–T4) | Yes | — |
| `apps/api/app/modules/demand/router.py` | new (T5) | Yes | — |
| `apps/api/app/main.py` | modify (T5): import and include `demand_router` | Yes | — |
| `apps/api/tests/test_demand.py` | new (T2–T5) | Yes | — |
| `apps/web/src/features/demand/api.ts` | new (T7) | Yes | — |
| `apps/web/src/features/demand/DailyUnitsChart.tsx` | new (T8) | Yes | — |
| `apps/web/src/features/demand/UnitsTable.tsx` | new (T8) | Yes | — |
| `apps/web/src/features/demand/CategoryList.tsx` | new (T9, T10) | Yes | #3 |
| `apps/web/src/features/demand/DemandTrend.tsx` | new (T9, T10) | Yes | #3 |
| `apps/web/src/pages/CategoryDemandPage.tsx` | new (T10) | Yes | — |
| `apps/web/src/App.tsx` | modify (T10): route `/demand/categories/<key>` | Yes | — |
| `apps/web/src/pages/OverviewPage.tsx` | modify (T10): renders `DemandTrend` after `DeliveryPerformance` | Yes | #3 |
| `apps/web/src/styles/app.css` | modify (T11): demand styles appended | Yes | — |
| `apps/web/tests/demand.test.tsx` | new (T7–T10): 28 tests | Yes | — |
| `CLAUDE.md` | modify (T12) | Yes | — |
| Rework (T14–T18) | `demand/schemas.py`, `demand/service.py`, `tests/test_demand.py`, `features/demand/api.ts`, `DemandTrend.tsx`, `tests/demand.test.tsx`, `CLAUDE.md`, all already listed above | Yes | #4, #5, #6 |

## 18. Deviations

| # | Date | Deviation | Type | Reason | Approved by |
|---|---|---|---|---|---|
| 1 | 2026-12-30 | After creating the branch, removed its upstream (`git branch --unset-upstream`), which `git switch -c … origin/develop` had set to `origin/develop`. | minor | So that a later `git push` by the person cannot target `develop` by mistake; branch configuration only | — |
| 2 | 2026-12-30 | The §16.2 "Before" figures are the new-branch baseline (380 API, 177 web), not the §4 figures taken on the DR-07 branch (627, 221). DR-07 (#59) is not merged into `develop`, so AC-114's regression covers OV-01 to OV-04, DR-04, OV-13 and DR-06 here. | minor | As planned in §21 OQ-02 | — |
| 3 | 2026-12-30 | `DemandTrend` on the overview is a `<div class="card" role="region" aria-label="Demand trends">`, not a `<section>`, and shows its loading and unavailable messages with `role="status"`, not `role="alert"`. It sits after `DeliveryPerformance` and before `AtRiskOrdersCard`, as spec §4 says. | minor | Wiring it as a `<section>` with an alert broke four tests of completed stories: OV-03 (BR11 overview, AC-30 overview) and OV-13 (AC-57, AC-67). Those tests fix the overview at three `<section>`s, the at-risk card last and one alert. OV-13 met the same constraint this way (OV-13 spec v0.6 §6.2, §13 OQ-07). Spec OV-07 §6.2 fixes the content and states, not the element, so no contract changes and no completed file is edited (constitution.md §4.8). The wiring was undone and the suite re-run green (177 passed) before this change | — |
| 4 | 2026-12-30 | (Planned for T14.) `test_ac111_from_query_parameter_moves_the_chart` gets an order on 2018-01-01 in its fixture. | minor | Intent BR104 v0.4 changes the expected behaviour: with only an order on `D`, the chart can no longer start on 2018-01-01. The test keeps its assertions; only its data now reflects the approved rule. Not a weakened test. | Devika (Gate 3, 2026-12-30) |
| 5 | 2026-12-30 | `test_ac104_get_trend_returns_the_spec_fields` expects `chart_start_limited` in the response's field set. | minor | Spec v0.7 §6.1 adds the field; the test checks the exact set, so it follows the approved contract. Stricter, not weaker. | — (follows approved spec v0.7) |
| 6 | 2026-12-30 | Both endpoints also map `ValueError` (a purchase timestamp that is not an ISO date) to 503 `DEMAND_DATA_UNAVAILABLE`, beside `sqlite3.Error` (spec §7.1 step 6). | minor | Code-review finding: unreadable data gave a bare 500. Same code and message as BR108; recorded in spec §13 OQ-13 (assumed). | Pending: technical lead (spec OQ-13) |

## 19. Documentation impact

- [x] CLAUDE.md (T17): also note the chart-start limit. Done earlier (T12): add `GET /api/demand/trend`, `GET /api/demand/categories/{key}` and the page `/demand/categories/<key>` to "Project state"; note the new `demand` area.
- [x] docs/architecture.md: N/A. It describes OV-01's request flow as a proposed revision; the new module follows the same pattern.
- [x] docs/domain.md: N/A. Units and categories are already described (§4.1); the demand measure is defined in intent BR97.
- [ ] Intent change log (intent §16): entry added at Gate 4 by a person.
- [x] Spec change log (spec §15): `in-delivery` entry added when this plan was created; v0.4 entry for the code-review escalation.

## 20. Session handoff

| Field | Value |
|---|---|
| Last completed task | T18 (all tasks done) |
| Next task | None for the agent. Gate 4 (release) and the M4 sign-off are for a person. |
| Working tree state | Uncommitted on `feature/OV-07-demand-trends`: the §17 files and `tasks/work/OV-07/`; nothing staged |
| Failing checks | None. API 434, web 208, typecheck, build all pass. |
| Notes | Ports 8000 and 5173 are held by the person's own dev servers, which run older code; restart `npm run dev:api` to serve the demand routes, then check the overview (with an early start date) and a category page in a browser. Spec OQ-12 and OQ-13 are `assumed` (non-blocking). `pr: null`; nothing committed or staged. |

---

## GATE 4 — Release approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status done. -->

**Approver checklist**

- [ ] Every task in §8 is ticked, with evidence in §14 and §16.
- [ ] All acceptance criteria (§16.1) and intent evaluation cases (§16.3) pass.
- [ ] Tests, typecheck and build are green with no regression from §4 (no CI exists yet; constitution.md §1).
- [ ] Files changed match §7, or every deviation in §18 is approved (§17).
- [ ] Documentation is updated (§19).
- [ ] Code review is complete: <PR link, given by the person>

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☐ Approved ☐ Changes requested ☐ Rejected | | | |

On approval the human sets status: `done` here, on the linked spec and on the linked intent.

---

# Part D — Tracking

## 21. Blockers and open questions

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | Local `develop` holds only the scaffold (`38c7e4a`) and `origin/develop` has moved to `740a8c5`. Which base should the branch use? | The branch must start from current integration code (constitution.md §4.7.2) | non-blocking: `git fetch` only updates remote-tracking refs, and the branch is easy to recreate | Agent / 2026-12-30 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-30). Assumed by agent: T1 runs `git fetch origin` and creates `feature/OV-07-demand-trends` from `origin/develop`; local `develop` is left untouched (2026-12-30). |
| OQ-02 | The baseline was taken on `feature/DR-07-investigate-suggest-action`, not on the new branch. | §16.2 comparison | non-blocking: re-run in T1 | Agent / 2026-12-30 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-30). Assumed by agent: T1 re-runs the baseline on the new branch; that result becomes the §16.2 "Before" if it differs (2026-12-30). |
| OQ-03 | Should the real-data figures be a pytest? | Test portability: `data/olist.db` is gitignored and absent in a fresh clone | non-blocking: a manual check gives the same evidence | Agent / 2026-12-30 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-30). Assumed by agent: a manual read-only check in T6, recorded in §16.1; tests use temporary databases (2026-12-30). |
| OQ-04 | Should a milestone pause for a person's sign-off? | Checkpoints (§6) | non-blocking: the gates remain | Agent / 2026-12-30 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-30). Assumed by agent: no milestone pause; the story uses no AI, so skill §5.4 does not require one, and Gates 3 and 4 are the checkpoints (2026-12-30). |
| OQ-05 | Code review (T13) found that `GET /api/demand/trend` accepts any `from`, so `from=0001-01-01` builds about 737,000 daily entries (tens of MB), and OV-01's date fields can send such a date to the page. Spec §13 OQ-05 accepted "no limit" at Gate 2. Should `from` be limited, and how? | Response size and the chart's usability; the API contract (spec §6.1, §7.1) and possibly intent AC-111 | blocking: a contract change (plan rule 4); T13 and Gate 4 wait for the spec decision | Agent (code-review) / 2026-12-30 | Technical lead | answered | Devika (2026-12-30), spec §13 OQ-10: option (b), the chart never starts before the first recorded order day (4 September 2016), and the section says so. Intent v0.4 and spec v0.6 re-approved; carried by T14–T18. |

## 22. References

| Reference | Used for |
|---|---|
| constitution.md | Workflow, git limits, completion checks, completed-story protection |
| CLAUDE.md | Commands, router wiring, data layout |
| docs/architecture.md | Read-only request flow pattern |
| docs/domain.md | Order items, products and categories |
| tasks/work/OV-07/intent.md v0.6, spec.md v0.8 | Requirements and contracts |
| `apps/api/app/modules/orders/` | Router, service and test patterns |
| `apps/api/app/modules/risks/service.py:31` | `DATA_DATE` |
| `apps/web/src/features/orders/` | Section, chart and API-module patterns |

## 23. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-30 | 0.1 | → plan-review | Agent | Created from spec OV-07 v0.2 (Gate 2 approved by Devika, 2026-12-30). Baseline: 627 API and 221 web tests pass, typecheck and build clean. 13 tasks in 3 milestones; 4 questions, all `assumed` and non-blocking; none open. Ready for Gate 3. |
| 2026-12-30 | 0.2 | plan-review → plan-approved | Agent | Approval recorded from the user's instruction: Gate 3 approved by Devika (v0.1). plan_approver set to Devika; checklist and assumptions A1–A5 ticked; OQ-01 to OQ-04 recorded as answered (assumptions accepted at Gate 3). |
| 2026-12-30 | 0.3 | plan-approved → in-progress | Agent | T1 done: branch `feature/OV-07-demand-trends` from `origin/develop` (740a8c5); baseline re-run (380 API, 177 web); deviations §18 #1–#2 (minor). |
| 2026-12-30 | 0.4 | in-progress | Agent | M1 (API) done: T2–T6 evidence recorded; 424 API tests pass; real-data figures match the intent. |
| 2026-12-30 | 0.5 | in-progress (no change) | Agent | T7–T12 done; M2 exit criteria met; T13 checks green (API 424, web 205, typecheck, build); security review no findings; code review's one finding escalated to the spec (OQ-05); waiting on Gate 2 re-approval. |
| 2026-12-30 | 0.6 | in-progress → plan-review | Agent | Updated to spec v0.7 (Gate 2 re-approved for OQ-10, OQ-11). New tasks T14–T18 and milestone M3 Rework; T13 superseded by T18; repeated work marked (§8 note); §7, §9, §16.1 (AC-111, AC-114 to re-run), §16.3 case 7, §18 #4, §21 OQ-05 answered. Evidence from T1–T12 kept. Back to Gate 3. |
| 2026-12-30 | 0.7 | plan-review → plan-approved | Agent | Approval recorded from the user's instruction: Gate 3 re-approved by Devika (v0.6, rework tasks T14–T18). Checklist and A1–A5 stay ticked; §18 #4 approved; no assumed questions to accept. |
| 2026-12-30 | 0.8 | plan-approved → in-progress → in-review | Agent | T14–T18 done: chart-start limit (API, real data, web, docs); code-review's 2 findings fixed in the diff (§18 #6, chart key); security review no findings; all §16 rows Pass; API 434, web 208, typecheck, build green. M3 met; M4 and Gate 4 for a person. |
