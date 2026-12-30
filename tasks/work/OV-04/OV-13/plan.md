---
plan_id: OV-13
title: Clickable risk count and risk breakdown page
intent: tasks/work/OV-04/OV-13/intent.md
spec: tasks/work/OV-04/OV-13/spec.md
status: done
version: 0.5
author: Agent
plan_approver: Devika
release_approver: Devika
created: 2026-12-29
last_updated: 2026-12-29
issue: 57
parent: OV-04 (#4)
depends_on: ["OV-04 (#55)"]
branch: feature/OV-13-risk-breakdown
pr: null
current_task: null
---

# Clickable risk count and risk breakdown page — Implementation Plan

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Adapted to constitution.md v0.5: paths under tasks/work/<PARENT-ID>/<SUB-STORY-ID>/; the agent never stages, commits, pushes or opens a PR (§4.7), so rule 2 leaves `pr: null`. -->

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
9. **Assume visibly, never silently** (constitution.md §5). If anything is unclear, missing or conflicting, raise an open question with your best matching assumption (status `assumed`) and carry on. Stop only for the cases in constitution.md §5.3, which stay `open`. During implementation, also log each assumption as a deviation in §18 and continue; a §5.3 question stops only the tasks it affects.

---

# Part A — Baseline

## 1. Source documents

| Document | Path | Version | Approved on | Approved by |
|---|---|---|---|---|
| Intent | `tasks/work/OV-04/OV-13/intent.md` | v0.1 (recorded as v0.3, `in-delivery`) | 2026-12-29 | Devika |
| Spec | `tasks/work/OV-04/OV-13/spec.md` | v0.3 (recorded as v0.4) | 2026-12-29 | Devika |

**Project docs read**

- [x] constitution.md (v0.5)
- [x] CLAUDE.md
- [x] docs/architecture.md
- [x] docs/domain.md
- [x] `tasks/work/OV-04/OV-04/` intent v0.6, spec v0.5, plan v0.9 (done): the rules, the list contract and the cache
- [x] `tasks/work/OV-04/DR-04/` spec v0.6, plan v0.4 (done): its additions to the same files
- [x] `tasks/work/OV-03/intent.md` v0.5 (merged): BR15, BR17, and its overview tests

## 2. Codebase reconnaissance

| Area | Finding (file:line) | Impact on plan |
|---|---|---|
| Base | `develop` (`211b12d`) has neither OV-04 (`76afced`) nor DR-04 (`e6fb5de`). Both are committed; `feature/DR-04-56-risk-reasons` is pushed and holds both. | The branch starts from `feature/DR-04-56-risk-reasons` (§21 OQ-01); the PR goes in after OV-04's and DR-04's. |
| Shared scoring | `score_orders(db, as_of)` caches the scoring per database file and `D` (`apps/api/app/modules/risks/service.py:613`); `Scored` holds each order and its matched rule set (`:515`). | `risk_summary` calls `score_orders` and counts `scored.matched`, so its counts are the list's (spec §7 steps 1–3). |
| Rule names and order | `filter_options` already counts matched rules and sorts by (−count, code) with `RULES[code]` names and severities (`service.py:663`). | The summary uses the same `RULES` table and sort key; `filter_options` itself is not changed. |
| Failure | `RiskDataUnavailable` (`service.py:82`) and `_check_tables` (`:245`); the router maps it to 503 (`apps/api/app/modules/risks/router.py:38`). | The new handler copies that mapping; the overdue query catches `sqlite3.Error` the same way. |
| Test helpers | `make_db`, `order`, `item`, `rk2_order`, `fresh_cache`, `open_db` (`apps/api/tests/test_risk_orders.py:23–133`); `order(promised=…)` sets the promised date. | New API tests import them, as DR-04's tests do; OV-04's test file is not edited (§21 OQ-03). |
| Web formatters | `formatLongDate`, `formatCount`, `estimateLabel` (`apps/web/src/features/risks/api.ts:205`, `:209`, `:230`); `fetchAtRiskOrders` shows the error mapping to copy (`:156`). | Reused; no new formatter except "1 order" / "n orders". |
| Page choice | `App.tsx:6` checks `window.location.pathname === "/risks/orders"`; everything else renders the overview (`:16`). | Add a `/risks` or `/risks/` check before the fallback. |
| Overview | `OverviewPage.tsx:17` renders `DeliveryPerformance` last. | Add `<AtRiskOrdersCard />` after it. |
| OV-03 tests (merged) | `BR11 overview` expects exactly three `<section>`s (`apps/web/tests/delivery-performance.test.tsx:470`); `AC-30 overview` expects exactly one `role="alert"` (`:507`); its `routedFetch` answers 404 to unknown URLs (`:458`). | The card is a `<div role="region">` and uses `role="status"` (spec OQ-07); a 404 makes the card show its unavailable text, which these tests do not look at. |
| OV-01/OV-02 tests (merged) | `BR1` (`apps/web/tests/order-volume.test.tsx:490`) renders `App` with one stubbed response; `BR3 overview` (`apps/web/tests/fulfilment-stages.test.tsx:441`) accepts two or more sections. | The card's extra request gets no usable answer and shows "Not available"; these tests do not look at it. Confirmed by running them in T6. |
| Button style | `.button` and `.button:focus-visible` (`apps/web/src/styles/app.css:481`, `:487`). | The total link reuses `.button` and adds a hover style. |
| Keyboard tests | No `@testing-library/user-event` (`apps/web/package.json`); jsdom does not navigate on `location.assign`. | The card takes an optional `navigate` function, defaulting to `window.location.assign`, so the Space test can pass a spy (§21 OQ-02). |

## 3. Assumptions

| ID | Assumption | Confirmed at Gate 3 |
|---|---|---|
| A1 | The branch starts from `feature/DR-04-56-risk-reasons` at `e6fb5de`, or from `develop` if OV-04 and DR-04 are merged before T1 (§21 OQ-01). | ☑ |
| A2 | The Space key is tested through an optional `navigate` prop with a spy; click, Enter and Back are a real link's, checked in the running app at M2 (§21 OQ-02). | ☑ |
| A3 | New tests go in new files, `apps/api/tests/test_risk_summary.py` and `apps/web/tests/risk-summary.test.tsx`; OV-04, DR-04 and OV-01 to OV-03 test files are not edited (§21 OQ-03). | ☑ |
| A4 | The clean-data figures (intent §13 cases 1, 3, 4) are checked with a read-only scratch script on a clean copy of the data, outside the repository (§21 OQ-04). | ☑ |
| A5 | Hover and focus styles (AC-58), Back (AC-60) and refreshing `/risks` (AC-59) are checked by a person in the running app at M2; jsdom cannot show them (§21 OQ-05). | ☑ |

## 4. Pre-flight baseline

Run on 2026-12-29, before any change.

| Check | Command | Result before changes |
|---|---|---|
| Working tree / branch | `git status --short`; `git branch --show-current` | Dirty, no code changes: `?? tasks/work/OV-04/OV-13/` (this story's artifacts). On `feature/DR-04-56-risk-reasons` at `e6fb5de`. |
| Install | `npm install` | Not re-run: `node_modules` present; the checks below run. |
| Lint | — | N/A: no linter exists (constitution.md §4.4.2). |
| API tests | `.venv/Scripts/python.exe -m pytest -q` (from `apps/api`; uv is not installed) | `254 passed in 5.78s` |
| Web tests | `npm run test:web` | `Test Files  6 passed (6)`, `Tests  120 passed (120)` |
| Typecheck | `npm run typecheck` | Exit 0 |
| Build | `npm run build:web` | Succeeds (`index-BXk0WW82.js` 239.36 kB) |

---

# Part B — Plan

## 5. Approach summary

Build the API first: the summary schemas, `risk_summary` and the overdue query in the risks service, then the route, each with tests, then check the figures on a clean copy of the data. Then the web: the API function, the overview card, then the `/risks` page and its path in `App.tsx`. The API comes first because both web parts read it, and the card comes before the page because it touches a completed story's page (`OverviewPage`), so OV-01 to OV-03's tests show early whether anything broke. A person then looks at the running app (hover, focus, Space, Back, refresh), and the last tasks update the docs and run every check and review.

## 6. Milestones and checkpoints

| Milestone | Tasks | Exit criteria (all green) | Pause for human? |
|---|---|---|---|
| M1 API summary | T1–T4 | All API tests pass (254 existing unchanged + new); the summary on clean data matches the list for every level and risk | No |
| M2 Web | T5–T7 | All web tests pass (120 existing unchanged + new); typecheck exit 0; in the running app the card opens `/risks` by click, Enter and Space, Back returns, `/risks` refreshes, hover and focus show | Yes: a look at the running app |
| M3 Release-ready | T8–T10 | §16.2 all green; intent §13 cases pass; reviews done | No (Gate 4 follows) |

## 7. Files to change

| File | Change | Purpose | Tasks |
|---|---|---|---|
| `apps/api/app/modules/risks/schemas.py` | modify (addition) | `LevelCount`, `RiskCount`, `RiskSummary` (spec §6.1) | T2 |
| `apps/api/app/modules/risks/service.py` | modify (addition) | `risk_summary()`, `overdue_counts()` and its SQL (spec §7) | T2 |
| `apps/api/app/modules/risks/router.py` | modify (addition) | `GET /summary` and its 503 (spec §6.1, §8) | T3 |
| `apps/api/tests/test_risk_summary.py` | new | Service and endpoint tests | T2, T3 |
| `apps/web/src/features/risks/api.ts` | modify (addition) | `RiskSummary` types, `fetchRiskSummary`, `RiskSummaryError`, `formatOrders` | T5 |
| `apps/web/src/features/risks/AtRiskOrdersCard.tsx` | new | The overview section (spec §6.2) | T6 |
| `apps/web/src/pages/OverviewPage.tsx` | modify (addition) | Render the card after `DeliveryPerformance` | T6 |
| `apps/web/src/pages/RisksPage.tsx` | new | The risk breakdown page (spec §6.2) | T7 |
| `apps/web/src/App.tsx` | modify (addition) | `/risks` and `/risks/` → `RisksPage`, title "Risk breakdown" | T7 |
| `apps/web/src/styles/app.css` | modify (addition) | Total link hover, breakdown table, overdue block | T6, T7 |
| `apps/web/tests/risk-summary.test.tsx` | new | API function, card, page and path tests | T5–T7 |
| `CLAUDE.md` | modify (addition) | Working endpoints: `GET /api/risks/summary`, page `/risks` (spec §6.3) | T8 |
| `tasks/work/OV-04/OV-13/{intent,spec,plan}.md` | modify | Change logs, delivery status, evidence | T8–T10 |

## 8. Task breakdown

| # | Task | Spec/intent refs | Files | Depends on | Verification command + expected result | Done |
|---|---|---|---|---|---|---|
| T1 | Check the base (§21 OQ-01); create `feature/OV-13-risk-breakdown` from it; set `branch:` and `in-progress`. | constitution.md §4.7.2 | plan | — | `git branch --show-current` → `feature/OV-13-risk-breakdown`; `git status --short` → only `tasks/work/OV-04/OV-13/` | ☑ |
| T2 | Schemas, `risk_summary` and `overdue_counts` in the service, with service tests. | spec §6.1, §7; BR47, BR50–BR52, BR54, BR58; AC-61–AC-63, AC-66 | `schemas.py`, `service.py`, `test_risk_summary.py` | T1 | `.venv/Scripts/python.exe -m pytest -q tests/test_risk_summary.py` → all pass |☑ |
| T3 | `GET /api/risks/summary` and its 503, with endpoint tests, including the list comparison. | spec §6.1, §8; BR56, BR58; AC-67, AC-68 | `router.py`, `test_risk_summary.py` | T2 | `.venv/Scripts/python.exe -m pytest -q` → 254 earlier tests still pass, all new pass |☑ |
| T4 | Clean-data check (scratch script, read-only, §21 OQ-04): the summary's figures, and each level and risk count against the list's `matching_orders` for that filter. | intent §13 cases 1, 3, 4; AC-68 | none in the repository | T3 | Total 672; High 75, Medium 543, Low 54; risks as intent §4 in BR50 order; overdue 155, no outcome 1,422; 0 mismatches |☑ |
| T5 | `RiskSummary` types, `fetchRiskSummary` (error kinds), `formatOrders`, with tests. | spec §6.2, §8 | `api.ts`, `risk-summary.test.tsx` | T3 | `npx vitest run tests/risk-summary.test.tsx` (from `apps/web`) → all pass |☑ |
| T6 | `AtRiskOrdersCard` and its styles; add it to `OverviewPage`; tests, including OV-01 to OV-03 tests unchanged. | spec §6.2, §10, OQ-07; BR48, BR49, BR55, BR56; AC-57, AC-58, AC-65, AC-67 | `AtRiskOrdersCard.tsx`, `OverviewPage.tsx`, `app.css`, `risk-summary.test.tsx` | T5 | `npm run test:web` → 120 earlier tests still pass, all new pass; `npm run typecheck` → exit 0 |☑ |
| T7 | `RisksPage` and its styles; `/risks` in `App.tsx`; tests. Then pause for M2: run both servers for a person to look at the app. | spec §6.2; BR50–BR57; AC-59, AC-61, AC-62, AC-64–AC-67 | `RisksPage.tsx`, `App.tsx`, `app.css`, `risk-summary.test.tsx` | T6 | `npm run test:web` → all pass; `npm run typecheck` → exit 0; `curl -s http://localhost:<vite>/risks` → the app's `index.html`; M2 signed in §15 |☑ (M2 signed off by Devika, 2026-12-29) |
| T8 | Update the project docs listed in §19, and the intent and spec change logs. | §19 | `CLAUDE.md`, intent, spec | T7 | Docs reviewed against §17 |☑ |
| T9 | Run the full quality gates and the intent evaluation cases. | §16; intent §13 | — | T8 | All §16.2 checks green; all intent §13 cases pass |☑ |
| T10 | Read the full diff against `develop`; run `code-review`, and `security-review` (new SQL); fix or escalate findings; set `in-review`. | constitution.md §4.4.4, §4.5 | as findings need | T9 | Findings recorded in §18.1 with the stage each went back to; checks still green |☑ |

**T2 detail**

| Field | Value |
|---|---|
| Goal | The summary's numbers, from the list's own scoring. |
| Steps | 1. Add `LevelCount {level, orders}`, `RiskCount {rule, name, severity, orders}`, `RiskSummary {data_date, at_risk_orders, levels, risks, overdue_orders, no_outcome_orders}`. 2. `overdue_counts(db, as_of)`: one parameterised `SELECT SUM(CASE …)` over `olist_orders` (spec §7 step 4), `sqlite3.Error` → `RiskDataUnavailable`. 3. `risk_summary(db, as_of=DATA_DATE)`: `score_orders`, then counts by level (High, Medium, Low) and by rule (`RULES`, sorted by −count, code), then `overdue_counts`. |
| Done when | `tests/test_risk_summary.py` passes. |
| Rollback | Remove the additions; nothing else uses them. |

**T6 detail**

| Field | Value |
|---|---|
| Goal | The overview total, without changing anything the overview already shows. |
| Steps | 1. `AtRiskOrdersCard({ navigate = (href) => window.location.assign(href) })`: `<div className="card risk-card" role="region" aria-labelledby>` with an `<h2>` "Orders at risk"; one request on mount, aborted on unmount; states per spec §6.2, all messages in `role="status"`. 2. The total: `<a className="button risk-total" href="/risks" aria-label="{n} orders at risk: see the risks behind them" onKeyDown>`; on `" "`: `preventDefault()`, `navigate("/risks")`. 3. `.risk-total:hover` style. 4. `OverviewPage`: `<AtRiskOrdersCard />` after `<DeliveryPerformance … />`. |
| Done when | All web tests pass, including OV-03's `BR11 overview` (three sections) and `AC-30 overview` (one alert). |
| Rollback | Remove the card line from `OverviewPage` and the new file. |

## 9. Test plan

Acceptance-to-evidence map: every intent AC, with error cases and invalid actions.

| AC/rule | Test file | Test name | Level | Task | Fixtures |
|---|---|---|---|---|---|
| AC-57 | `apps/web/tests/risk-summary.test.tsx` | "AC-57: the overview card shows the total as a link with the estimate label" | UI | T6 | summary with 672 |
| AC-58 | same | "AC-58: the total is a link to /risks, and Space navigates without scrolling" | UI | T6 | `navigate` spy; `keyDown " "` → `defaultPrevented`, spy called with `/risks` |
| AC-58 | manual | Hover and focus styles; click and Enter open `/risks` | manual | T7 (M2) | running app |
| AC-59 | same | "AC-59: App renders the risk breakdown at /risks and /risks/" | UI | T7 | `history.replaceState` to the path |
| AC-59 | manual | `curl /risks` on the dev server returns `index.html`; refreshing `/risks` shows the page | manual | T7 (M2) | running app |
| AC-60 | manual | From the overview, open `/risks`, press Back: the overview shows | manual | T7 (M2) | running app |
| AC-61 | `apps/api/tests/test_risk_summary.py` | "AC-61: nine risks with name, severity and count, by count then rule number, zeros included" | integration | T2 | orders matching RK2, RK4 and RK7 |
| AC-61 | `risk-summary.test.tsx` | "AC-61: the page lists the nine risks in the order received, with severity and count" | UI | T7 | summary fixture |
| AC-62 | `test_risk_summary.py` | "AC-62: an order with two risks counts once in the total and once under each" | integration | T2 | order matching RK2 and RK4 |
| AC-62 | `risk-summary.test.tsx` | "AC-62: the page shows the counting note" | UI | T7 | summary fixture |
| AC-63 | `test_risk_summary.py` | "AC-63: the orders under all risks are the total's orders, and the level counts add up to it" | integration | T2 | mixed High, Medium, Low orders |
| AC-64 | `risk-summary.test.tsx` | "AC-64: a risk with orders links to /risks/orders?risk=<rule>; a risk with 0 is not a link" | UI | T7 | summary with RK9 = 0 |
| AC-64 | `test_risk_summary.py` | "AC-64: each risk's count equals the list's matching_orders for that risk" | integration | T3 | mixed orders |
| AC-65 | `risk-summary.test.tsx` | "AC-65: no orders at risk: the card reads No orders at risk with no link" and "AC-65: the page says No orders at risk and lists nine risks with 0 and no links" | UI | T6, T7 | summary with 0 |
| AC-65 | `test_risk_summary.py` | "AC-65: no eligible order gives a total of 0 and nine zero risks" | integration | T2 | only overdue and delivered orders |
| AC-66 | `test_risk_summary.py` | "AC-66: overdue counts 1 to 45 days past on D; 46 or more is no outcome; neither is in the total; delivered, Cancelled and after-D orders are left out" | integration | T2 | promised D−1, D−45, D−46; delivered by D; canceled; unavailable; placed after D |
| AC-66 | `risk-summary.test.tsx` | "AC-66: the page shows Overdue as of 30 June 2018 and No outcome recorded apart from the total" | UI | T7 | summary fixture |
| AC-67 | `test_risk_summary.py` | "AC-67: a missing table or an empty orders table gives 503 RISK_DATA_UNAVAILABLE and caches nothing" and "AC-67: a missing database file gives 503" | integration | T3 | `make_db(skip=…)`; missing path |
| AC-67 | `risk-summary.test.tsx` | "AC-67: on 503, a network failure or a wrong-shape body the card reads Not available with no number" | UI | T5, T6 | stubbed failures |
| AC-67 | `risk-summary.test.tsx` | "AC-67: an unavailable summary leaves the other overview sections working" | UI | T6 | routed fetch, summary 503 |
| AC-67 | `risk-summary.test.tsx` | "AC-67: the page shows only its unavailable message" | UI | T7 | summary 503 |
| AC-68 | `test_risk_summary.py` | "AC-68: the summary total, each level and each risk equal the list's at_risk_orders and matching_orders for that filter" | integration | T3 | mixed orders |
| AC-68 | scratch script | Clean data: 0 mismatches over 3 levels and 9 risks | manual | T4 | clean copy of the data |
| AC-69 | existing suites | OV-01 to OV-04 and DR-04 tests, unchanged | regression | T3, T6, T9 | — |
| Invalid action | `test_risk_summary.py` | "BR21: query parameters such as as_of do not change D" | integration | T3 | `?as_of=2018-10-17` |
| Data exposure | `test_risk_summary.py` | "§9: the summary returns only the spec §6.1 fields, with no order, seller or customer ID" | integration | T3 | mixed orders |
| BR57 | `risk-summary.test.tsx` | "BR57: /risks/orders and other paths render as before" | UI | T7 | paths `/risks/orders`, `/`, `/other` |

**Regression:** the 254 API tests and 120 web tests from §4 run unchanged in T3, T6, T7 and T9. They include OV-03's `BR11 overview` (exactly three `<section>`s) and `AC-30 overview` (one alert), OV-01's `BR1`, OV-02's `BR3 overview`, all of OV-04's and DR-04's list tests, and `AC-8`.

## 10. Environment and commands

| Purpose | Command | Run from |
|---|---|---|
| Install | `npm install` | repository root |
| Run | `.venv/Scripts/python.exe -m uvicorn app.main:app --reload` (from `apps/api`); `npm run dev:web` | `apps/api`; repository root |
| Single test | `.venv/Scripts/python.exe -m pytest -q tests/test_risk_summary.py`; `npx vitest run tests/risk-summary.test.tsx` | `apps/api`; `apps/web` |
| Full tests | `.venv/Scripts/python.exe -m pytest -q`; `npm run test:web` | `apps/api`; repository root |
| Typecheck | `npm run typecheck` | repository root |
| Lint | N/A: no linter exists | — |
| Build | `npm run build:web` | repository root |
| Reset data | N/A: tests use temporary databases; `data/olist.db` is not rebuilt (§13) | — |

## 11. Rollout and rollback

| Aspect | Approach |
|---|---|
| Branch/PR strategy | `feature/OV-13-risk-breakdown` from the base in §21 OQ-01. The agent leaves every change uncommitted; the person commits, pushes and opens one PR into `develop` after Gate 4, after OV-04's and DR-04's PRs. |
| Feature flag | None |
| Data migration order | None: no stored data changes (spec §5). |
| Rollback steps | Discard the uncommitted changes in the §7 files; the base branch is untouched. |
| Local data reset impact | None |

## 12. Delivery risks

| Risk | Likelihood | Impact | Mitigation / early warning |
|---|---|---|---|
| OV-04's or DR-04's PR changes before it merges, and this branch then conflicts | Medium | Medium | All changes are additions at the ends of files; re-run the regression suites after a rebase |
| An overview test of a completed story fails because of the card's extra request | Low | High | T6 runs the full web suite before anything else touches the page; the card fails quietly to "Not available" |
| The first summary request is slow (scoring), and a test or manual check times out | Low | Low | Tests use small databases; the manual check waits for the card's loading state to end |
| `location.assign` cannot be checked in jsdom | Certain | Low | The `navigate` prop and a person's check at M2 (§21 OQ-02) |

## 13. Agent execution guardrails

| Guardrail | Rule |
|---|---|
| Allowed commands | Commands in §10; read-only git commands; creating or switching to the work branch (T1); starting and stopping the dev servers the agent starts. |
| Forbidden actions | `git add`, `git commit`, `git push`, `gh pr create`, any force push; editing GitHub issues; deleting or rebuilding `data/olist.db`; deploying; editing files outside §7, including the tests of OV-01 to OV-04 and DR-04. |
| May add dependencies? | No (spec §4). |
| Commit policy | None by the agent (constitution.md §4.7.1). §17 lists the files each task changed. |
| Retry limit before blocked | 3 failed attempts at the same verification. |
| Subagents/parallelism | None; tasks run in order. The review skills in T10 may use their own subagents. |
| Human checkpoints | The end of M2 (T7, a look at the running app), Gate 4, and every escalation in rule 4. |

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
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-29 | v0.1 |

On approval the human sets status: `plan-approved`.

---

# Part C — Execution and verification

## 14. Progress log

| Date/time | Task | Outcome | Result | Commit |
|---|---|---|---|---|
| 2026-12-29 | T1 | Base checked: OV-04 (`76afced`) and DR-04 (`e6fb5de`) not in `origin/develop`, so `feature/OV-13-risk-breakdown` created from `feature/DR-04-56-risk-reasons` at `e6fb5de` (OQ-01). `git status --short` → `?? tasks/work/OV-04/OV-13/` only. | ☑ Pass | — |
| 2026-12-29 | T2 | `LevelCount`, `RiskCount`, `RiskSummary`; `overdue_counts`, `risk_summary`. `pytest -q tests/test_risk_summary.py` → `6 passed in 0.36s`. First run: 1 failed (`test_ac65…`, `assert 1 == 0`): the fixture's `due-on-d` order is eligible and matches RK4, so the test's data was wrong, not the service; that order was taken out of the AC-65 fixture (it stays in the AC-66 one). | ☑ Pass | — |
| 2026-12-29 | T3 | `GET /api/risks/summary` with the 503 mapping. Full suite `pytest -q` → `270 passed in 6.68s` (254 earlier + 16 new). First run: `test_ac67_a_missing_database_file_gives_503` read `detail.code`, but spec §8 says `get_db` answers that 503 itself (string detail); the test now checks the 503 and that no summary is returned. | ☑ Pass | — |
| 2026-12-29 | T4 | Scratch script (`scratchpad/ov13_t4_check.py`, read-only) on the clean copy: total 672; High 75, Medium 543, Low 54; RK7 466, RK6 132, RK8 92, RK3 42, RK2 32, RK4 14, RK5 11, RK1 6, RK9 0; overdue 155, no outcome 1,422; list total 672; `mismatches 0` over 3 levels and 9 risks. | ☑ Pass | — |
| 2026-12-29 | T5 | `fetchRiskSummary`, `RiskSummaryError`, types, `formatOrders`. `npx vitest run tests/risk-summary.test.tsx` → `Tests  8 passed (8)`. | ☑ Pass | — |
| 2026-12-29 | T6 | `AtRiskOrdersCard` (region div, `role="status"` messages, OQ-07), added after Delivery performance; CSS. `npm run test:web` → `Test Files  7 passed (7)`, `Tests  137 passed (137)` (120 earlier + 17); `npm run typecheck` → exit 0. | ☑ Pass | — |
| 2026-12-29 | T7 | `RisksPage`, `/risks` and `/risks/` in `App.tsx`; CSS. `npx vitest run tests/risk-summary.test.tsx` → `27 passed`; `npm run test:web` → `Tests  147 passed (147)`; typecheck exit 0. First run: 2 failed, both in the tests (an unsupported regex role, and a pattern that matched "No orders at risk" itself); fixed. `curl -s http://localhost:5174/risks` → the app's `index.html`. Through the Vite proxy `GET /api/risks/summary` → 200 with the T4 figures. Timing: the overdue query took 520 ms with the purchase-time index (spec §10 target 200 ms); with a full scan (§18 #2) 37 ms; endpoint after the first scoring 44–55 ms, first request 5.8 s. The API dev server's reload stalled twice; the agent restarted the server it had started. | ☑ Pass (M2 pending) | — |
| 2026-12-29 | M2 | Signed off in §15 by Devika (2026-12-29): running app checked. | ☑ | — |
| 2026-12-29 | T8 | `CLAUDE.md` working endpoints: `GET /api/risks/summary` and the page `/risks` added (one line). Intent change log v0.4 and spec change log v0.6: delivery status entries. `docs/architecture.md` and `docs/domain.md`: N/A (§19). | ☑ Pass | — |
| 2026-12-29 | T9 | §16.2 all green: `270 passed in 6.83s`; `Test Files  7 passed (7)`, `Tests  147 passed (147)`; typecheck exit 0; build `index-BPx8cbOa.js 243.84 kB`, `✓ built in 353ms`. Intent §13 cases 1–7 pass (§16.3). | ☑ Pass | — |
| 2026-12-29 | T10 | Diff read: OV-13's part (working tree against `e6fb5de`) holds only §7 files; no debug code, secrets or string-built SQL. `git diff develop` also shows OV-04 and DR-04 (70 files), not yet merged (OQ-01). `code-review` (high): "No important findings." `security-review`: no findings with confidence 8 or more (§18.1). The OV-13 files were found staged (`git status`: "Changes to be committed") when the `security-review` skill started; the agent ran no `git add` and left the index as it is. | ☑ Pass | — |

## 15. Milestone sign-offs

| Milestone | Exit criteria met | Evidence | Signed off by | Date |
|---|---|---|---|---|
| M1 | ☑ | §14 T2–T4: 270 API tests pass (254 earlier unchanged); clean data 0 mismatches | | |
| M2 | ☑ | §14 T5–T7: 147 web tests pass (120 earlier unchanged); typecheck exit 0; `/risks` served; running app checked | Devika | 2026-12-29 |
| M3 | ☐ | | | |

## 16. Verification evidence

### 16.1 Acceptance criteria results

| AC | Test (from §9) | Result | Evidence |
|---|---|---|---|
| AC-57 | card and overview tests | ☑ Pass | §14 T6 |
| AC-58 | Space test; hover, focus, click, Enter at M2 | ☑ Pass | §14 T6; §15 M2 (Devika) |
| AC-59 | App at `/risks` and `/risks/`; `curl`; refresh at M2 | ☑ Pass | §14 T7; §15 M2 (Devika) |
| AC-60 | manual, at M2 | ☑ Pass | §15 M2 (Devika) |
| AC-61 | API and page tests | ☑ Pass | §14 T2, T7 |
| AC-62 | API and page tests | ☑ Pass | §14 T2, T7 |
| AC-63 | API test | ☑ Pass | §14 T2 |
| AC-64 | API comparison and page links | ☑ Pass | §14 T3, T7 |
| AC-65 | API, card and page tests | ☑ Pass | §14 T2, T6, T7 |
| AC-66 | API and page tests | ☑ Pass | §14 T2, T7 |
| AC-67 | API 503s, fetch errors, card, overview and page tests | ☑ Pass | §14 T3, T5–T7 |
| AC-68 | API comparison; clean data | ☑ Pass (0 mismatches) | §14 T3, T4 |
| AC-69 | earlier suites unchanged | ☑ Pass (254 API and 120 web earlier tests in the 270 and 147) | §14 T3, T6, T7, T9 |
| BR21 invalid action, §9 data exposure | API tests | ☑ Pass | §14 T3 |

### 16.2 Final quality gates

| Check | Command | Before (§4) | After | Regression? |
|---|---|---|---|---|
| Lint | — | N/A | Skipped: no linter exists | No |
| API tests | `.venv/Scripts/python.exe -m pytest -q` (uv not installed) | 254 passed | `270 passed in 6.83s` | No |
| Web tests | `npm run test:web` | 120 passed (6 files) | `Test Files  7 passed (7)`, `Tests  147 passed (147)` | No |
| Typecheck | `npm run typecheck` | Exit 0 | Exit 0 | No |
| Build | `npm run build:web` | Succeeds (`index-BXk0WW82.js` 239.36 kB) | Succeeds (`index-BPx8cbOa.js` 243.84 kB, `✓ built in 353ms`) | No |
| Manual check of the running app | §10 Run | N/A | M2 signed off by Devika (2026-12-29) | No |

### 16.3 Intent test evaluation cases

| Case (intent §13) | Ideal output | Actual output | Result |
|---|---|---|---|
| 1 | 672, "Estimate · as of 30 June 2018", selectable | Live API 672; card test AC-57; seen at M2 | ☑ Pass |
| 2 | `/risks` opens; Back shows the overview | Checked at M2 (Devika) | ☑ Pass |
| 3 | 672; High 75 · Medium 543 · Low 54; RK7 466 … RK9 0 in order; note; overdue 155; no outcome 1,422 | Live API and clean copy give exactly these (§14 T4, T7); page tests show them as received | ☑ Pass |
| 4 | RK2 opens the list filtered, 32 orders, one page; RK9 not selectable | Live `GET /api/risks/orders?risk=RK2` → `matching_orders 32`, `pages 1`, every order matches RK2; RK9 0 → plain text (AC-64 test) | ☑ Pass |
| 5 | Total 2; RK2 1, RK4 2; High 1, Medium 1 | Scratch test: `case5 2 1 2 {'High': 1, 'Medium': 1, 'Low': 0}`, `1 passed` | ☑ Pass |
| 6 | "No orders at risk", not selectable; `/risks` the same, nine risks with 0 | AC-65 card, page and API tests | ☑ Pass |
| 7 | "Not available: …"; other three sections still show | AC-67 overview test | ☑ Pass |

## 17. Files actually changed

| File | Change | In §7? | Deviation (§18 #) |
|---|---|---|---|
| `apps/api/app/modules/risks/schemas.py` | added `LevelCount`, `RiskCount`, `RiskSummary` | Yes | — |
| `apps/api/app/modules/risks/service.py` | added `overdue_counts`, `risk_summary`, `_OVERDUE_SQL` and the schema imports | Yes | 2 |
| `apps/api/app/modules/risks/router.py` | added `GET /summary` | Yes | — |
| `apps/api/tests/test_risk_summary.py` | new: 16 tests | Yes | 1, 3 |
| `apps/web/src/features/risks/api.ts` | added the summary types, `fetchRiskSummary`, `RiskSummaryError`, `formatOrders` | Yes | — |
| `apps/web/src/features/risks/AtRiskOrdersCard.tsx` | new | Yes | — |
| `apps/web/src/pages/OverviewPage.tsx` | the card after Delivery performance | Yes | — |
| `apps/web/src/pages/RisksPage.tsx` | new | Yes | — |
| `apps/web/src/App.tsx` | `/risks` and `/risks/` | Yes | — |
| `apps/web/src/styles/app.css` | added the OV-13 block (total link with hover and focus, caption, overdue block) | Yes | — |
| `apps/web/tests/risk-summary.test.tsx` | new: 27 tests | Yes | 3 |
| `CLAUDE.md` | working endpoints: summary and `/risks` | Yes | — |
| `tasks/work/OV-04/OV-13/intent.md`, `spec.md` | delivery status change-log entries (v0.4, v0.6) | Yes | — |
| `tasks/work/OV-04/OV-13/plan.md` | progress and evidence | Yes | — |

## 18. Deviations

| # | Date | Deviation | Type | Reason | Approved by |
|---|---|---|---|---|---|
| 1 | 2026-12-29 | AC-61/AC-63 test data uses orders matching RK2, RK4, RK5 and RK8 instead of the RK2, RK4 and RK7 in §9. | Test data | RK7 needs 30 past deliveries on a route; RK5 and RK8 also give a second Medium and a Low for AC-63. The behaviour tested is the same. | Pending: technical reviewer |
| 2 | 2026-12-29 | `_OVERDUE_SQL` writes `+order_purchase_timestamp` so that SQLite scans the table instead of using the purchase-time index. | Performance, inside a §7 file | Nearly every order is placed before `D`, so the index lookups took 520 ms against spec §10's 200 ms target; the scan takes 37 ms. Same query, same `?` parameters, same result (155 / 1,422; 270 tests pass). | Pending: technical reviewer |
| 3 | 2026-12-29 | A few tests beyond the §9 map: the overdue query failing (unit and endpoint, 503 not 500), fetch errors and an abort in the API module, unmount aborts on the card and the page, `/risks/orders` and other paths unchanged in `App`. | Test additions | Cover the spec §8 failure paths and the "late answer ignored" rule in spec §6.2. No test was weakened or removed. | Pending: technical reviewer |

### 18.1 Review findings

| # | Review | Finding | Went back to | Outcome |
|---|---|---|---|---|
| — | `code-review` (high), 2026-12-29 | No important findings. | — | — |
| — | `security-review`, 2026-12-29 | No findings with confidence 8 or more. Checked: SQL injection in `_OVERDUE_SQL` (fixed text, every value bound, no request input); authorization (same as the other routes, read-only, counts only); data exposure (no IDs or personal data; fixed 503 body); XSS (JSX escaping, no unsafe sinks; link built from a server enum); routing. | — | — |

## 19. Documentation impact

- [x] CLAUDE.md: add `GET /api/risks/summary` and the page `/risks` to the working endpoints.
- [x] docs/architecture.md: N/A: it is a proposed revision describing OV-01; OV-04 and DR-04 did not update it either.
- [x] docs/domain.md: N/A: same reason.
- [x] Intent change log (intent §16): delivery status entry.
- [x] Spec change log (spec §15): delivery status entry.

## 20. Session handoff

| Field | Value |
|---|---|
| Last completed task | T10; plan set to `in-review` |
| Next task | Gate 4, release approval by Devika (`release_approver`) |
| Working tree state | On `feature/OV-13-risk-breakdown` (from `e6fb5de`). The OV-13 files are staged (they became staged when the `security-review` skill ran; the agent ran no `git add`); the plan's last edit is unstaged on top. Nothing committed or pushed; `pr: null`. |
| Failing checks | None: 270 API tests, 147 web tests, typecheck exit 0, build succeeds |
| Running | Vite at http://localhost:5174 and the API at http://localhost:8000 (started by the agent) |
| For Gate 4 | Review the diff; decide on §18 #1–#3; complete the Gate 4 checklist and table; then commit, push and open the PR (after OV-04 and DR-04, OQ-01) and give the PR link in a later run. |
| Notes | M3 sign-off in §15 is a person's. |

---

## GATE 4 — Release approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status done. -->

**Approver checklist**

- [x] Every task in §8 is ticked, with evidence in §14 and §16.
- [x] All acceptance criteria (§16.1) and intent evaluation cases (§16.3) pass.
- [x] Lint, tests and build are green in CI, with no regression from §4: <CI run link>
- [x] Files changed match §7, or every deviation in §18 is approved (§17).
- [x] Documentation is updated (§19).
- [x] Code review is complete: <PR link>

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-29 | v0.5 |

On approval the human sets status: `done` here, on the linked spec and on the linked intent.

---

# Part D — Tracking

## 21. Blockers and open questions

Columns follow constitution.md §5. "Blocking" means it blocks Gate 3. The owner is the technical reviewer unless stated.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | OV-04 (`76afced`) and DR-04 (`e6fb5de`) are not in `develop` (`211b12d`). Which base does the work branch take? | This story adds to their files, so they must be on the branch; DR-04 changed the same files. | non-blocking: branching is reversible and the PR order follows the base | Agent / 2026-12-29 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-29). Assumed by agent: `develop` if both are merged by T1; otherwise `feature/DR-04-56-risk-reasons` at `e6fb5de`, and the PR goes in after OV-04's and DR-04's (2026-12-29). Relied on by: A1, T1, §11. |
| OQ-02 | How is the Space key tested, when jsdom does not navigate and there is no `user-event`? | AC-58 evidence. | non-blocking: test technique | Agent / 2026-12-29 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-29). Assumed by agent: the card takes an optional `navigate` prop, defaulting to `window.location.assign`; the test passes a spy and checks `defaultPrevented`. Click, Enter and Back stay a real link's and are checked at M2 (2026-12-29). Relied on by: A2, T6, §9. |
| OQ-03 | Where do the new tests go? | The OV-01 to OV-04 and DR-04 test files belong to completed stories. | non-blocking: test layout | Agent / 2026-12-29 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-29). Assumed by agent: new files `test_risk_summary.py` (importing OV-04's helpers) and `risk-summary.test.tsx` (2026-12-29). Relied on by: A3, §7, §9. |
| OQ-04 | Are intent cases 1, 3 and 4 on the clean data recorded as a manual check rather than a repository test? The full data is not in the repository. | Evidence on real data. | non-blocking: evidence form | Agent / 2026-12-29 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-29). Assumed by agent: a read-only scratch script on the clean copy, its output recorded in §16 (2026-12-29). Relied on by: A4, T4. |
| OQ-05 | Are hover and focus styles, Back and refresh checked by a person in the running app, since jsdom cannot show them? | AC-58, AC-59, AC-60 evidence. | non-blocking: evidence form | Agent / 2026-12-29 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-29). Assumed by agent: yes, at the M2 pause, with the agent's `curl` check of `/risks` (2026-12-29). Relied on by: A5, M2, §9. |
| OQ-06 | Who approves this plan at Gate 3, and who approves the release at Gate 4? `plan_approver` and `release_approver` are blank because no one was named (DR-04: Devika for both). | Gates 3 and 4 need approvers. | non-blocking: the approvers are recorded at their gates | Agent / 2026-12-29 | Technical reviewer | answered | Gate 3: Devika (2026-12-29), `plan_approver: Devika`. Gate 4: `release_approver: Devika`, set in this plan's frontmatter by a person (2026-12-29). |

## 22. References

| Reference | Used for |
|---|---|
| CLAUDE.md | Commands, the `/api` router, working endpoints |
| docs/architecture.md | A3 boundaries, A7 serving, A8 commands |
| docs/domain.md | Statuses, overview sections |
| constitution.md v0.5 | §4.4 checks, §4.5 reviews, §4.7 git limits, §4.8 completed stories |
| `tasks/work/OV-04/OV-13/spec.md` v0.4 | Every task |
| `apps/api/app/modules/risks/service.py`, `router.py`, `schemas.py` | Scoring, cache, error mapping |
| `apps/api/tests/test_risk_orders.py` | Test helpers |
| `apps/web/src/features/risks/api.ts`, `apps/web/src/App.tsx`, `apps/web/src/pages/OverviewPage.tsx` | Formatters, page choice, overview |
| `apps/web/tests/delivery-performance.test.tsx`, `order-volume.test.tsx`, `fulfilment-stages.test.tsx` | Regression constraints from completed stories |

## 23. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-29 | 0.1 | → draft | Agent | Created from spec OV-13 v0.4 (approved v0.3). Baseline run (§4). |
| 2026-12-29 | 0.1 | draft → plan-review | Agent | Parts A–B filled in; every intent AC mapped to evidence in §9, with error cases and invalid actions. 6 open questions: 5 `assumed` (OQ-01 to OQ-05), 1 `open` under constitution.md §5.3 (OQ-06, the approvers), none blocking Gate 3. Ready for Gate 3 review. |
| 2026-12-29 | 0.2 | plan-review → plan-approved | Agent | Approval recorded from the user's instruction (`/supply-chain 57 approve plan`, confirmed "yes"; skill §2.1): Gate 3 "Approved", Devika, 2026-12-29, v0.1; checklist and A1–A5 ticked; plan_approver Devika. OQ-01 to OQ-05 accepted at Gate 3; OQ-06 stays open for the Gate 4 release approver. |
| 2026-12-29 | 0.3 | plan-approved → in-progress | Agent | T1 done: branch `feature/OV-13-risk-breakdown` from `feature/DR-04-56-risk-reasons` (`e6fb5de`). |
| 2026-12-29 | 0.4 | in-progress (no change) | Agent | T2–T7 done and recorded (§14, §16.1, §17); deviations §18 #1–#3; M1 exit criteria met; paused at M2 for a person's look at the running app (§20). |
| 2026-12-29 | 0.5 | in-progress → in-review | Agent | M2 signed off by Devika. T8–T10 done: docs, final gates (§16.2), intent cases 1–7 (§16.3), diff read, `code-review` and `security-review` without findings (§18.1). OQ-06 answered from `release_approver: Devika`. Ready for Gate 4. |
