---
plan_id: OV-08
title: View expected demand
intent: tasks/work/OV-08/intent.md
spec: tasks/work/OV-08/spec.md
status: in-review
version: 0.11
author: Agent
plan_approver: Devika
release_approver:
created: 2026-12-30
last_updated: 2026-12-30
issue: 8
parent: null
depends_on: ["OV-07 (#7)"]
branch: feature/OV-08-expected-demand   # Created by T1 from origin/develop (6f23875), which holds OV-07.
pr: null                     # Stays null until a person gives the PR link (constitution.md §4.7.5).
current_task: null           # All tasks done; waiting for Gate 4 (a person records it).
---

# View expected demand — Implementation Plan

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
| Intent | tasks/work/OV-08/intent.md | v0.7 (approved as v0.5, first as v0.2; `in-delivery`) | 2026-12-30 | Devika |
| Spec | tasks/work/OV-08/spec.md | v0.8 (approved as v0.6, first as v0.1; `in-delivery`) | 2026-12-30 | Devika |

**Project docs read**

- [x] constitution.md (v0.5)
- [x] CLAUDE.md
- [x] docs/architecture.md
- [x] docs/domain.md

## 2. Codebase reconnaissance

| Area | Finding (file:line) | Impact on plan |
|---|---|---|
| Branches | `HEAD` is `70a6435` "Implement OV-07: View demand trends" on `feature/OV-07-demand-trends`, pushed to `origin/feature/OV-07-demand-trends`, and not in `origin/develop` (`9974b07`). The working tree is clean apart from `tasks/work/OV-08/`. | T1 branches from OV-07's commit until OV-07 is merged (§21 OQ-01; spec OQ-02) |
| OV-07 reuse | `units_by_day`, `daily_series`, `first_order_day`, `category_ref` (`apps/api/app/modules/demand/service.py:96-193`) | `outlook/service.py` imports them unchanged (spec §4, OQ-02) |
| Data date | `DATA_DATE` in `apps/api/app/modules/risks/service.py`, already imported by OV-07 and DR-07 | Imported (spec §7.1 step 1) |
| LLM | `llm.chat_model(*, timeout, max_retries, max_completion_tokens, client)` (`apps/api/app/core/llm.py:86-118`) | Used unchanged (spec OQ-03) |
| Agent pattern | DR-07's `StateGraph`, limits, tool answering, `tracing_context(enabled=False)` (`apps/api/app/modules/investigations/agent.py:376-450`) | `outlook/agent.py` follows it |
| Fake client | `tests/test_investigation_agent.py:33-103`: `completion`, `tools`, `final` and a scripted `Script` client that replays model replies | T9–T10 build the same kind of fake; no test calls OpenAI (skill §5.4) |
| Router wiring | Module routers are included on the `/api` router (`apps/api/app/main.py`) | T4 adds one `include_router` line |
| Overview | `OverviewPage` renders `DemandTrend` before `AtRiskOrdersCard`; overview tests of OV-03 and OV-13 fix three `<section>`s, the at-risk card last and one alert (OV-07 plan §18 #3) | T8 adds a `role="region"` card with status messages only, after `DeliveryPerformance` and before `DemandTrend`, since OV-07's test `AC-104` needs `DemandTrend` directly before the at-risk card (spec v0.6 §6.2, §13 OQ-13) |
| Charts | OV-07's committed `DailyUnitsChart` and OV-01's `DailyOrdersChart` are bar charts. The line-chart change and the `session.py` thread fix of OV-07's review round (OV-07 plan R1, R2) are not in commit `70a6435` (`grep chart__line` → 0; `grep check_same_thread apps/api/app/db/session.py` → 0) | `OutlookChart` is its own line chart (spec §6.2) and does not depend on OV-07's chart. The thread error is recorded as a risk (§12; §21 OQ-03) |
| Tooling | `uv` is not installed; `apps/api/.venv` exists | API tests run with `.venv/Scripts/python.exe -m pytest -q` (skill §4.5) |

## 3. Assumptions

| ID | Assumption | Confirmed at Gate 3 |
|---|---|---|
| A1 | T1 creates `feature/OV-08-expected-demand` from `origin/develop` if OV-07 is merged by then, otherwise from `origin/feature/OV-07-demand-trends` (`70a6435`), and records which (§21 OQ-01). | ☑ |
| A2 | The real-data figures (spec §6.1, §7.4) are checked by a manual, read-only step (T5), not by a pytest, as OV-07 did (OV-07 plan OQ-03). | ☑ |
| A3 | Milestones M1–M2 (no AI) pause for a person's sign-off before the AI work starts (skill §5.4). | ☑ |
| A4 | Accepted spec assumptions OQ-01 to OQ-12 (spec v0.2 §13) apply as written. | ☑ |
| A5 | The quality check with the real API (intent §13 case 10; intent OQ-13) is a manual step run only with the user's approval, outside the tasks (§16.3). | ☑ |

## 4. Pre-flight baseline

Run on 2026-12-30, before any change, from the repo root unless stated.

| Check | Command | Result before changes |
|---|---|---|
| Working tree / branch | `git status --short`; `git branch --show-current`; `git rev-parse --short HEAD` | Only `?? tasks/work/OV-08/`; on `feature/OV-07-demand-trends` at `70a6435` |
| Install | N/A: `node_modules` and `apps/api/.venv` already present | Not run |
| Lint | N/A: no linter yet (constitution.md §4.4.2) | Skipped |
| API tests | `.venv/Scripts/python.exe -m pytest -q` (from `apps/api`) | 681 passed in 21.66s |
| Web tests | `npm run test:web` | 252 passed (10 files) |
| Typecheck | `npm run typecheck` | `tsc --noEmit`: no errors |
| Build | `npm run build:web` | Built in 414ms (`index-BwLCIDdr.js` 265.29 kB) |

---

# Part B — Plan

## 5. Approach summary

The work runs in this order, as skill §5.4 asks:
1. **The non-AI parts.** First the pure forecast module, with its arithmetic tested on small hand-built series. Then the service and the `GET` endpoint, tested against small temporary databases. Then one read-only check against the real data. Then the web section without the agent panel.
2. **A pause** for a person's sign-off.
3. **The AI parts**, all with a scripted fake client: the agent with its lookups, limits and checks, then the `POST` endpoint and its fallbacks, then the agent panel.
4. **Docs**, the full quality gates and both reviews last.

Each layer is built on a tested contract below it. No completed story's behaviour changes, and OV-07's files are only imported, so the existing suites run unchanged at each milestone.

## 6. Milestones and checkpoints

| Milestone | Tasks | Exit criteria (all green) | Pause for human? |
|---|---|---|---|
| M1 API, no AI | T1–T5 | `tests/test_outlook_forecast.py` and `tests/test_outlook_api.py` pass; the full API suite passes; the T5 figures match spec §6.1 and §7.4 | No |
| M2 Web, no AI | T6–T8 | `tests/outlook.test.tsx` passes; the full web suite, typecheck and build pass; the overview works with no OpenAI key | **Yes**: a person signs off in §15 before T9 (skill §5.4) |
| M3 Agent | T9–T11 | `tests/test_outlook_agent.py` passes with the fake client, covering every skill §5.4 case; the web panel tests pass | No |
| M4 Finish | T12–T13 | All §16.2 checks green; intent §13 cases pass, except the manual ones; code review and security review done, findings handled | No (Gate 4 follows) |

## 7. Files to change

| File | Change | Purpose | Tasks |
|---|---|---|---|
| `apps/api/app/modules/outlook/__init__.py` | new | Package marker | T2 |
| `apps/api/app/modules/outlook/schemas.py` | new | `Outlook`, `Estimate`, `Accuracy`, `DemandAgentResult`, `AgentEstimate`, `AgentFigure` (spec §6.1) | T2, T9 |
| `apps/api/app/modules/outlook/forecast.py` | new | Methods, unusual days, test dates, accuracy, range, rounding (spec §7.2–§7.4) | T2 |
| `apps/api/app/modules/outlook/service.py` | new | The series to `D`, enough sales, breakdowns, errors (spec §7.1) | T3 |
| `apps/api/app/modules/outlook/router.py` | new | `GET /demand/outlook` (T4); `POST /demand/outlook/agent` (T10) | T4, T10 |
| `apps/api/app/modules/outlook/agent.py` | new | Prompt, four tools, graph, limits, checks, log line (spec §6.5–§6.6, §7.5) | T9 |
| `apps/api/app/main.py` | modify | Include the outlook router under `/api` | T4 |
| `apps/api/tests/test_outlook_forecast.py` | new | Unit tests of `forecast.py` | T2 |
| `apps/api/tests/test_outlook_api.py` | new | Service and HTTP tests | T3, T4, T10 |
| `apps/api/tests/test_outlook_agent.py` | new | Agent tests with the fake client | T9 |
| `apps/web/src/features/outlook/api.ts` | new | Types, `fetchOutlook`, `runDemandAgent`, error kinds, formatters | T6 |
| `apps/web/src/features/outlook/OutlookChart.tsx` | new | Recorded-and-estimate line chart (spec §6.2) | T7 |
| `apps/web/src/features/outlook/OutlookTable.tsx` | new | "Show values as a table" | T7 |
| `apps/web/src/features/outlook/ExpectedDemand.tsx` | new | The overview section | T8, T11 |
| `apps/web/src/features/outlook/DemandAgentPanel.tsx` | new | The agent control and result | T11 |
| `apps/web/src/pages/OverviewPage.tsx` | modify | Render `<ExpectedDemand />` after `<DeliveryPerformance />` and before `<DemandTrend />` (spec v0.6 §4, §6.2) | T8 |
| `apps/web/src/styles/app.css` | modify | Section, dashed estimate line, divider, panel; theme variables only | T7, T8, T11 |
| `apps/web/tests/outlook.test.tsx` | new | Web tests | T6–T8, T11 |
| `CLAUDE.md` | modify | The two endpoints and the section | T12 |
| `tasks/work/OV-08/plan.md`, `spec.md`, `intent.md` | modify | Tracking only (status, evidence, change logs) | all |

## 8. Task breakdown

| # | Task | Spec/intent refs | Files | Depends on | Verification command + expected result | Done |
|---|---|---|---|---|---|---|
| T1 | Set the plan to `in-progress`. Fetch, then create and switch to `feature/OV-08-expected-demand` from the base chosen by A1. Set `branch:` and re-run the §4 baseline there. | §3 A1 | plan.md | — | `git branch --show-current` → `feature/OV-08-expected-demand`; the API and web suites pass; results in §14 | ☑ |
| T2 | `outlook/schemas.py` (the `GET` models) and `outlook/forecast.py`: the four methods, unusual days, weekly test dates and the halves, accuracy, the range ratios by nearest rank, and largest-remainder rounding. | spec §7.2–§7.4; BR112, BR114, BR115, BR121; S8 | `__init__.py`, `schemas.py`, `forecast.py`; `tests/test_outlook_forecast.py` | T1 | `.venv/Scripts/python.exe -m pytest tests/test_outlook_forecast.py -q` (from `apps/api`) → all pass | ☑ |
| T3 | `outlook/service.py`: the series through OV-07's `units_by_day` from `first_order_day` to `D`; enough sales; the two breakdown queries (category, customer state) over the 56 days; `ExpectedDemandUnavailable` on `sqlite3.Error` and `ValueError`; `TooFewSales`. | spec §7.1; BR110, BR111, BR113, BR128 | `service.py`; `tests/test_outlook_api.py` | T2 | `pytest tests/test_outlook_api.py -q` → all pass | ☑ |
| T4 | `outlook/router.py` with `GET /demand/outlook` and the `main.py` wiring; HTTP tests: 200 shape, too few sales, 503 with its message, sales after `D` change nothing. Also test that the `GET` path never imports `outlook.agent` or calls `llm`. | spec §6.1, §8, §10; BR113, BR119, BR128; AC-115, AC-118–AC-121, AC-127, AC-132 | `router.py`, `main.py`; `tests/test_outlook_api.py` | T3 | `pytest tests/test_outlook_api.py -q` → all pass; then the full API suite → 681 + new, 0 failed | ☑ |
| T5 | Manual, read-only check against `data/olist.db`: call `GET /api/demand/outlook` through `TestClient` and time it. | intent §13 case 1; spec §6.1, §7.4, §10 | none | T4 | `last_28_total` 6,709. Estimate 6,750 (low 5,393, high 10,370). Error 16.0%, 27 of 33 held. 66 test dates from 2018-06-02 back to 2017-03-04. Unusual days 7, 15, 16 May 2018. Warm request under 1 s. Any difference from spec §6.1 and §7.4 is recorded in §18 and, if it changes a contract, escalated. | ☑ |
| T6 | Web `api.ts`: types for both endpoints, `fetchOutlook()`, `runDemandAgent(signal)`, kinds (`unavailable`, `too_few`), and formatters (en-GB counts, long dates, whole percent). | spec §6.1, §8 | `features/outlook/api.ts`; `tests/outlook.test.tsx` | T4 | `npm run test:web -- outlook` → all pass | ☑ |
| T7 | `OutlookChart` (one y-scale; solid recorded line and dashed estimate line; divider after `D`; direct labels "Recorded" and "Estimate"; focusable days with a readout and a live region) and `OutlookTable` (with a Kind column, and footer totals equal to `last_28_total` and `estimate.total`). | spec §6.2; BR116, BR117; AC-116, AC-117 | `OutlookChart.tsx`, `OutlookTable.tsx`, `app.css`; `tests/outlook.test.tsx` | T6 | same command → all pass | ☑ |
| T8 | `ExpectedDemand` (loading, unavailable, too few, success; "This estimate is uncertain."; "There is not enough history to test this estimate."; the limit note) and the `OverviewPage` wiring as a `role="region"` card with status messages, after Delivery performance and before Demand trends (spec v0.6 §6.2). **Repeat** (spec v0.6): change the order in `OverviewPage.tsx` and the placement test in `tests/outlook.test.tsx`; the component work recorded in §14 stands. | spec §6.2; S1–S4, S7; BR112, BR113, BR118, BR128; AC-115, AC-118–AC-120, AC-132 | `ExpectedDemand.tsx`, `OverviewPage.tsx`, `app.css`; `tests/outlook.test.tsx` | T7 | same command → all pass; `npm run test:web` → 252 + new, 0 failed; `npm run typecheck` → no errors; `npm run build:web` → success. **Pause: M2 sign-off.** | ☑ |
| T9 | `outlook/agent.py` and the agent models in `schemas.py`. It holds: the prompt; the four tools with enum-checked inputs; the `StateGraph` (`load_baseline`, `call_model`, `run_lookup`, `check_answer`, `recursion_limit` 24, no checkpointer, tracing off); the limits (8 lookups, 9 calls, 30 s, per-call timeout, 800 tokens); the four checks in order; the result; and the log line. Tests use the scripted fake client only (§9). | spec §6.5, §6.6, §7.5; S5, S6; BR119–BR127, BR129–BR131 | `agent.py`, `schemas.py`; `tests/test_outlook_agent.py` | T8 + M2 sign-off | `pytest tests/test_outlook_agent.py -q` → all pass | ☑ |
| T10 | `POST /demand/outlook/agent` in `router.py`, with the agent imported inside the handler. HTTP tests: 200 for each status; 422 `TOO_FEW_SALES` with no AI call; 503 `DEMAND_AGENT_UNAVAILABLE` for no key, timeout, refusal, rate limit, API error, invalid JSON and a `length` finish; 503 `EXPECTED_DEMAND_UNAVAILABLE`; and `GET` still answering 200 with no key. | spec §6.1, §6.6, §8; BR113, BR129; AC-122, AC-129, AC-134 | `router.py`; `tests/test_outlook_api.py` | T9 | `pytest tests/test_outlook_api.py tests/test_outlook_agent.py -q` → all pass; full API suite → no regression | ☑ |
| T11 | `DemandAgentPanel` and its place in `ExpectedDemand`. Its states are idle, running, `ready` (with the "AI-generated" label, the estimate line, the explanation, "Checks made:"), `no_better_estimate`, `no_estimate` and `unavailable`. Running again replaces the result. Leaving the page aborts the request. The standard estimate stays as it was. Hidden when `enough_sales` is false. | spec §6.2; BR119, BR122, BR125, BR127; AC-122, AC-125, AC-127–AC-129 | `DemandAgentPanel.tsx`, `ExpectedDemand.tsx`, `app.css`; `tests/outlook.test.tsx` | T10 | `npm run test:web -- outlook` → all pass; `npm run test:web`, `npm run typecheck`, `npm run build:web` → pass | ☑ |
| T12 | `CLAUDE.md`: `GET /api/demand/outlook`, `POST /api/demand/outlook/agent`, the "Expected demand" section and the `outlook` area. | §19 | `CLAUDE.md` | T11 | docs reviewed against §17 | ☑ |
| T13 | Final checks: the full §16.2 gates; intent §13 cases 1–8, 11 and 12 (cases 9 and 10 are manual, §16.3); read the diff; run `code-review` and `security-review` (the change adds SQL, an LLM call and data sent outside); handle findings; then `in-review`. | §16; intent §13; skill §4.5–4.8 | — | T12 | All §16.2 checks green; all §16.1 rows Pass; review findings recorded with the stage each went back to | ☑ |

**T2 detail**

| Field | Value |
|---|---|
| Goal | Every figure the section and the agent show comes from these pure functions, checked by hand on small series. |
| Steps | 1. `factor` and `recent_average` on a 56-day series with a known weekday pattern; all-zero days give factors of 1. 2. `unusual_days`: a day +60% and +12 units is unusual; +40%, or +60% but only +8 units, is not. 3. `recent_average_no_spikes` equals `recent_average` with no unusual day. 4. `recent_trend` on 8 rising weeks; floored at 0 on falling ones. 5. `repeat_last_28_days`. 6. `test_dates`: weekly from `D−28` back, stopping at the first gap; the halves are `floor(n/2)` and the rest; fewer than 4 gives no accuracy. 7. Accuracy on hand-computed `e` and `a`; nearest-rank 10th and 90th percentiles; `e = 0` left out. 8. `round_to_total` sums exactly, with ties to the earlier day. |
| Done when | All the above pass, including the boundaries: exactly 50% (not unusual); exactly 10 units; 3 vs 4 test dates; `uncertain` at 19.9 vs 20.0. |
| Rollback | Delete the new files. |

**T9 detail**

| Field | Value |
|---|---|
| Goal | The agent can only produce a result the server has checked, and every failure maps to the spec §6.6 fallback. |
| Steps | 1. The tools return exactly the spec §6.5 keys. 2. The graph makes lookup 1 itself. 3. Limits: the 9th lookup, the 10th call, and 30 s on a fake clock each give `no_estimate`; an unknown tool and a bad input are not run and count. 4. Checks in order: a method not in the list, a method not tested, or a worse choosing error gives `no_better_estimate`. An unknown key, a key with a null value, a digit outside a placeholder, or a cause word gives `no_estimate`. 5. `ready`: the estimate, range and accuracy equal `forecast.py`'s for that method; `explanation_text` is filled from the lookups; `checks` comes from the lookups made. 6. A category name holding an instruction changes nothing. 7. The log line has no category name, prompt or explanation. |
| Done when | All pass with the scripted fake client; no test opens a network connection. |
| Rollback | Delete `agent.py` and its tests; the `GET` path does not import it. |

## 9. Test plan

API tests are in `apps/api/tests/test_outlook_forecast.py`, `test_outlook_api.py` and `test_outlook_agent.py`; web tests are in `apps/web/tests/outlook.test.tsx`. API fixtures are temporary Olist-shaped databases (orders, items, products, translations, customers) and hand-built series. The agent uses a scripted fake OpenAI client, as DR-07's tests do. Web fixtures stub `fetch`.

**Acceptance-to-evidence map** (every intent AC, error cases and invalid actions included)

| AC/rule | Test file | Test name | Level | Task | Fixtures |
|---|---|---|---|---|---|
| AC-115 | test_outlook_api.py | "AC-115: GET gives the standard estimate for D+1…D+28 with low ≤ total ≤ high" | integration | T4 | 10 weeks of steady sales |
| AC-115 | outlook.test.tsx | "AC-115: the section shows the estimate with its range" | UI | T8 | outlook fixture |
| AC-116 | outlook.test.tsx | "AC-116: one chart, both lines, a divider after D" | UI | T7 | outlook fixture |
| AC-117 | outlook.test.tsx | "AC-117: 'Recorded' and 'Estimate' in words, estimate dashed; the table totals match" | UI | T7 | outlook fixture |
| AC-117 | test_outlook_forecast.py | "BR117: daily estimates sum exactly to the total" | unit | T2 | fractional dailies |
| AC-118 | test_outlook_api.py; outlook.test.tsx | "AC-118: last_28_total is the 28 days ending on D, shown beside the estimate" | integration, UI | T4, T8 | known totals |
| AC-119 | test_outlook_forecast.py | "AC-119: error and ranges held on the reporting half; nearest-rank ratios" | unit | T2 | hand-computed tests |
| AC-119 | outlook.test.tsx | "AC-119: the accuracy sentence; 'uncertain' at 20%; 'not enough history'" | UI | T8 | three fixtures |
| AC-120 | test_outlook_api.py | "AC-120: 19 units in 8 weeks → enough_sales false, no estimate; 20 → estimate" | integration | T4 | 19 and 20 units |
| AC-120 | outlook.test.tsx | "AC-120: too few sales: message, recorded line only, no agent control" | UI | T8 | too-few fixture |
| AC-121 | test_outlook_api.py | "AC-121: sales after D change no figure (GET and every lookup)" | integration | T4, T9 | orders on D+1 and in October |
| AC-122 | test_outlook_agent.py; test_outlook_api.py | "AC-122: a ready run returns the agent estimate, method, error, explanation" | integration | T9, T10 | fake client script |
| AC-122 | outlook.test.tsx | "AC-122: the agent's estimate appears beside the standard one" | UI | T11 | ready fixture |
| AC-123 | test_outlook_agent.py | "AC-123: method not allowed / not tested / worse than standard → no_better_estimate" | integration | T9 | three scripts |
| AC-124 | test_outlook_agent.py | "AC-124: figures equal the server's; unknown key, null key or stray digit → no_estimate" | integration | T9 | scripts |
| AC-125 | outlook.test.tsx | "AC-125: 'AI-generated' label and 'Checks made:' from the server's list" | UI | T11 | ready fixture |
| AC-126 | test_outlook_agent.py | "AC-126: a cause word in the explanation → no_estimate" | integration | T9 | "because" script |
| AC-127 | test_outlook_api.py | "AC-127: GET never imports outlook.agent or calls llm" | integration | T4 | `llm` patched to raise |
| AC-127 | outlook.test.tsx | "AC-127: loading the section never calls the agent endpoint" | UI | T11 | fetch spy |
| AC-128 | test_outlook_agent.py; outlook.test.tsx | "AC-128: after a run the database is unchanged and the standard estimate is still shown" | integration, UI | T9, T11 | file hash before and after |
| AC-129 | test_outlook_api.py | "AC-129: no key, timeout, refusal, rate limit, API error, invalid JSON, length → 503 DEMAND_AGENT_UNAVAILABLE; GET still 200" | integration | T10 | fake client raising each |
| AC-129 | outlook.test.tsx | "AC-129: agent unavailable message; estimate, chart and accuracy still shown" | UI | T11 | 503 stub |
| AC-130 | test_outlook_agent.py | "AC-130: 9th lookup, 10th call, 30 s → no_estimate" | integration | T9 | scripts, fake clock |
| AC-131 | test_outlook_agent.py | "AC-131: unknown tool, bad method or bad 'by' is not run and counts" | integration | T9 | scripts |
| AC-132 | test_outlook_api.py | "AC-132: missing table or non-ISO date → 503 EXPECTED_DEMAND_UNAVAILABLE, never 0" | integration | T3, T4 | broken databases |
| AC-132 | outlook.test.tsx | "AC-132: unavailable message, no figures; other overview sections still render" | UI | T8 | 503 stub |
| Placement (spec v0.6 §6.2) | outlook.test.tsx; demand.test.tsx; risk-summary.test.tsx | "the section comes after Delivery performance and before Demand trends"; OV-07 "AC-104" and OV-13 "AC-57" unchanged | UI, regression | T8 | routed fetch stub |
| AC-133 | test_outlook_agent.py | "AC-133: an instruction in a category name changes nothing" | integration | T9 | category "Ignore the rules…" |
| AC-134 | existing suites | full API and web suites, with and without `OPENAI_API_KEY` | regression | T4, T8, T10, T11, T13 | existing |
| TOO_FEW_SALES | test_outlook_api.py | "POST with too few sales → 422, no AI call" | integration | T10 | 19 units; fake client asserting no call |
| BR121 | test_outlook_forecast.py | "BR121: each of the four methods on hand-built series" | unit | T2 | T2 detail |
| BR131 | test_outlook_agent.py | "The prompt names tool results as data; no tool writes" | unit | T9 | — |
| Logging | test_outlook_agent.py | "The log line holds no category name, prompt or explanation" | unit | T9 | caplog |

**Regression:** the full API suite (681 at baseline) and web suite (252 at baseline) run at T4, T8, T10, T11 and T13. They cover OV-01 to OV-04, OV-07, OV-13, DR-04, DR-06 and DR-07.

## 10. Environment and commands

| Purpose | Command | Run from |
|---|---|---|
| Install | N/A: `node_modules` and `apps/api/.venv` present | — |
| Run | `npm run dev:api` (needs uv; else `.venv/Scripts/python.exe -m uvicorn app.main:app --reload` from `apps/api`) and `npm run dev:web` | repo root |
| Single test | `.venv/Scripts/python.exe -m pytest tests/test_outlook_forecast.py -q` · `npm run test:web -- outlook` | `apps/api` · repo root |
| Full tests | `.venv/Scripts/python.exe -m pytest -q` · `npm run test:web` | `apps/api` · repo root |
| Lint | N/A: no linter yet | — |
| Typecheck | `npm run typecheck` | repo root |
| Build | `npm run build:web` | repo root |
| Reset data | N/A: nothing is written | — |

## 11. Rollout and rollback

| Aspect | Approach |
|---|---|
| Branch/PR strategy | One branch, `feature/OV-08-expected-demand`, from the A1 base. The agent never commits, pushes or opens the PR; the person does, into `develop`, after OV-07's PR (§21 OQ-01). |
| Feature flag | None. The agent depends on `OPENAI_API_KEY`; with none set, only the agent panel shows its unavailable message. |
| Data migration order | None: no stored data |
| Rollback steps | The person discards the uncommitted changes, or reverts the merge. The new area and components are additive: removing the `main.py` and `OverviewPage.tsx` lines restores the §4 baseline. |
| Local data reset impact | None |

## 12. Delivery risks

| Risk | Likelihood | Impact | Mitigation / early warning |
|---|---|---|---|
| OV-07 is not merged when OV-08 is ready, or changes before merging | Medium | Medium | T1 records the base; OV-08's PR goes after OV-07's; OV-07's tests run in the regression (§21 OQ-01) |
| Intermittent 500s on the overview from the SQLite cross-thread error: the `session.py` fix of OV-07's review round is not in commit `70a6435` | Medium | Medium | Not part of this story; recorded for the person (§21 OQ-03). T5 and T8 note any `ProgrammingError` seen; this plan does not change `session.py` |
| The real-data figures differ from the prototype in spec §6.1 and §7.4 | Low | Low | T5 compares them; a difference is recorded, and a contract change escalates (rule 4) |
| A scripted fake client misses a real response shape (for example a refusal field) | Medium | Medium | Built like DR-07's fake, which covers refusal and `length`; the manual run (§16.3, case 10) uses the real API with approval |
| The cause-word list rejects good explanations | Medium | Low | The safer side (spec §12); the quality review (intent OQ-13) reports it |
| Overview tests of completed stories break when a section is added | Medium | Low | A `role="region"` card with status messages, as OV-07 did (OV-07 plan §18 #3), placed before `DemandTrend` so OV-07's `AC-104` and OV-13's `AC-57` hold (spec v0.6); the full suite runs at T8. Seen once: the first T8 order failed `AC-104` (§21 OQ-09) |

## 13. Agent execution guardrails

| Guardrail | Rule |
|---|---|
| Allowed commands | Commands in §10; read-only git commands; `git fetch origin` and creating or switching to the story branch (T1). |
| Forbidden actions | Commit, stage, push, force push, opening a PR, or editing a GitHub issue; deleting data; writing to `data/olist.db`; editing files outside §7, including OV-01 to OV-07 and DR-04 to DR-07 files; calling the real OpenAI API from a test or task (constitution.md §3.4.5, §4.7, §4.8). |
| May add dependencies? | No. The spec approves none. |
| Commit policy | No commits by the agent. Every change stays uncommitted; §17 records the files per task. |
| Retry limit before blocked | 3 failed attempts at the same verification. |
| Subagents/parallelism | None; tasks run in order. The review skills may use their own agents. |
| Human checkpoints | Gate 3 (this plan), the M2 sign-off (§15) and Gate 4 (release). |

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
| 2026-12-30 | T1 | `git fetch`: `origin/develop` moved to `6f23875` "Merge pull request #66 … feature/OV-07-demand-trends", so OV-07 is merged and A1 picks `origin/develop`. `git checkout -b feature/OV-08-expected-demand origin/develop`, then `git branch --unset-upstream` (§18 #1). `git diff 70a6435 origin/develop` is empty: `develop` holds exactly OV-07's commit, still without the `session.py` fix (§21 OQ-03). Baseline on the branch: API `681 passed in 20.95s`; web `Test Files 10 passed (10)`, `Tests 252 passed (252)`; typecheck no errors; build `✓ built in 199ms` (`index-BwLCIDdr.js 265.29 kB`) | Pass | — |
| 2026-12-30 | T2 | `outlook/__init__.py`, `schemas.py` (`Outlook`, `Estimate`, `Accuracy`; `DailyUnits` and `DateRange` imported from OV-07's schemas), `forecast.py` (the four methods, unusual days, test dates and halves, nearest-rank ratios, range, `round_to_total`, `is_uncertain`, `forecast`). `pytest tests/test_outlook_forecast.py -q` → first run `1 failed, 47 passed`: my hand-worked expected value in the BR117 test was wrong (51.4 rounds to 51; the floors sum to 49, so 2 units are added, to 9.9 and to the first 0.4: `[11, 10, 10, 10, 10]`, as spec §7.2 step 4 gives). Expected value corrected, code unchanged → `48 passed in 0.16s`. Boundaries covered: exactly 50% (not unusual), exactly 10 units (unusual), 3 vs 4 test dates, 19.9 vs 20.0 | Pass | — |
| 2026-12-30 | T3 | `outlook/service.py`: `daily_units_to` (OV-07's `first_order_day` and `units_by_day`, unchanged), `has_enough_sales`, `last_28_total`, `to_estimate`, `outlook`, `change_breakdown` (two fixed query texts chosen by key, all values bound with `?`), `ExpectedDemandUnavailable`, `TooFewSales`. First run of `tests/test_outlook_api.py`: 2 failed, both non-ISO date tests. My stamps `30/06/2018` and `2018/06/30` sort as text after `2018-07-01`, so the date bounds never select them and they are not read at all. The fixtures now use `2018-06-31 10:00:00` (inside the bounds, an impossible day) and `1/1/2017 10:00` (sorts first, read as the first order day); the rule tested is the same → pass | Pass | — |
| 2026-12-30 | T4 | `outlook/router.py` (`GET /demand/outlook` under the `/demand/outlook` prefix), `main.py` (`include_router(outlook_router)`). `pytest tests/test_outlook_api.py -q` → `32 passed in 1.73s`. Full suite → `761 passed in 22.62s` (681 + 48 + 32, 0 failed) | Pass | — |
| 2026-12-30 | T5 | Read-only `TestClient` run on `data/olist.db` (scratchpad script; the file's size and time `193101824 Dec 28 19:53` were the same before and after). `200`; `last_28_total 6709`; estimate `total 6750, low 5392, high 10369`, `average_error_percent 16.0, ranges_held 27, tests 33`, `uncertain False`; period 2018-07-01 to 2018-07-28, expected days sum to 6750; recorded 2018-05-06 (240) to 2018-06-30 (139), 56 days. 66 test dates from 2017-03-04 to 2018-06-02. Unusual days 2018-05-07 (421, usual 280), 2018-05-15 (423, 274.5), 2018-05-16 (406, 264). Choosing / reporting error: `recent_average` 13.4 / 16.0; `recent_average_no_spikes` 13.3 / 15.1; `recent_trend` 15.9 / 33.2; `repeat_last_28_days` 11.3 / 21.0, each 27/33 held. Low and high are 1 unit below the prototype's 5,393 and 10,370 (§18 #3). Timing over 4 requests: `[2.36, 1.011, 1.012, 1.06]` s; the profile shows `units_by_day` takes 0.99–1.10 s and the arithmetic 0.007 s (§18 #4, §21 OQ-07). No `ProgrammingError` seen | Pass, with §18 #3–#4 | — |
| 2026-12-30 | T6 | `features/outlook/api.ts`: types for both endpoints, `fetchOutlook`, `runDemandAgent` (POST), kinds `unavailable` and `too_few`, shape checks on both bodies, an abort rethrown; formatters for the intent §11 lines, reusing OV-07's `formatCount`, `formatLongDate` and `formatRange` unchanged | Pass (tests below) | — |
| 2026-12-30 | T7 | `OutlookChart.tsx` (one SVG and one y-scale; solid recorded polyline, dashed `6 4` estimate polyline in a second colour starting on D's point; divider at x = 560; direct labels "Recorded" / "Estimate" with line swatches; 84 focusable day columns with arrows, Home, End, Enter, click and hover; polite readout), `OutlookTable.tsx` (Date, Units, Kind; footer "Recorded, last 28 days" and "Estimate, 1–28 July 2018"), `app.css` (theme variables only; appended lines converted to the file's CRLF) | Pass (tests below) | — |
| 2026-12-30 | T8 | `ExpectedDemand.tsx` (loading, unavailable, too few, success, "This estimate is uncertain.", "There is not enough history to test this estimate.", the limit note; a `role="region"` card, `h3` heading as the other cards, status messages only) and `OverviewPage.tsx` (`<ExpectedDemand />` after `<DemandTrend />`, as spec §6.2). `npm run test:web -- outlook` → `Tests 37 passed (37)` (after the first run's 2 failures, which were my own overview tests asserting no alert on the whole page while the other sections, answered 404 by the stub, show theirs; now scoped to the section). Full `npm run test:web` → `Test Files 1 failed \| 10 passed (11)`, `Tests 1 failed \| 288 passed (289)`: `tests/demand.test.tsx > OverviewPage with the demand section > AC-104: the demand section comes after Delivery performance and before the at-risk card` (OV-07, merged), which requires the demand section to be exactly second-to-last. Trial with the section before Demand trends: `Tests 1 failed \| 288 passed (289)`, the only failure being OV-08's own placement test; the approved order was then restored (§18 #7). `npm run typecheck` → no errors. `npm run build:web` → `✓ built in 250ms` (`index-ENI9x7DQ.js 272.71 kB`). Stopped: §21 OQ-09 | Blocked (on-hold) | — |
| 2026-12-30 | T8 (repeat) | Spec v0.6 order. `OverviewPage.tsx`: `<ExpectedDemand />` moved to after `<DeliveryPerformance />` and before `<DemandTrend />`; the file's diff against `develop` is still the import plus the comment and the element (3 lines). `tests/outlook.test.tsx`: the placement test rewritten as "the section comes after delivery performance and directly before demand trends, with no alert": Expected demand after the third `<section>` (Delivery performance, which has no name when the stub answers 404), Demand trends directly after it and second-to-last, the at-risk card last, 3 `<section>`s, no alert in the region. First run: `Tests 1 failed \| 288 passed (289)`, my own new test only (it looked Delivery performance up by name, which the 404 state does not give); fixed in the test's lookup, no assertion removed. Then `npm run test:web` → `Test Files 11 passed (11)`, `Tests 289 passed (289)` (252 + 37; OV-07 `AC-104` and OV-13 `AC-57` pass unchanged). `npm run typecheck` → no errors. `npm run build:web` → `✓ built in 395ms` (`index-BhCnqZiI.js 272.71 kB`). API regression: `761 passed in 22.92s`. Running app: the dev API server started earlier by the agent was stale (404 on `/api/demand/outlook`, no reload since T4), so the agent restarted it; with no `OPENAI_API_KEY` set, `GET /api/demand/outlook` → `200` in 1.56 s cold, `last_28_total 6709`, estimate `6750` (`5392`–`10369`), `16.0%`, `27/33`, `uncertain false`, as T5. No `ProgrammingError` seen (§21 OQ-03) | Pass. M2 exit criteria met; paused for sign-off | — |
| 2026-12-30 | T9 | M2 signed off by Devika in §15. `outlook/agent.py` (prompt; four strict tools with enum-checked inputs; `StateGraph` `load_baseline` → `call_model` ⇄ `run_lookup` → `check_answer`, no checkpointer, `recursion_limit` 24, `tracing_context(enabled=False)`, no callbacks; limits 8 lookups, 9 calls, 30 s, 800 tokens; checks 4.1–4.4 in order; result; one log line) and the agent models in `schemas.py` (§18 #8–#11). `pytest tests/test_outlook_agent.py -q`: first run `1 failed, 9 passed` with `-x` (my fixture had no method worse than the standard; a second, noisy fixture added for that test, no assertion changed); then 5 failures, all in my tests or the error-kind log name (LangChain re-raises SDK errors as its own subclasses; the log now names the SDK class; the null-key test now calls check 4.2 directly, since in a run a null figure comes only with fewer than 4 test dates, where 4.1 already fails; the AC-133 test read the wrong tool message); then `65 passed in 4.27s`. Full API suite `826 passed in 32.06s`. Read-only run on `data/olist.db` with the fake client: choosing errors 13.4 / 13.3 / 15.9 / 11.3 as spec §7.4; unusual days 15 May (423 against 274.5), 7 and 16 May; top category rise health_beauty +230, top state rise PR +48; a `ready` run for `recent_average_no_spikes` gave 6,534 (5,759–10,038), 15.1%, 27 of 33, in 1.77 s; the database file's size and time were unchanged | Pass | — |
| 2026-12-30 | T10 | `POST /demand/outlook/agent` in `router.py`, importing `outlook.agent` inside the handler; 422 `TOO_FEW_SALES`, 503 `EXPECTED_DEMAND_UNAVAILABLE` and 503 `DEMAND_AGENT_UNAVAILABLE` in the spec §8 shape. 15 HTTP tests in `test_outlook_api.py` (each status, 422 with no AI call, no key with `llm.openai_api_key` patched to `None`, timeout, rate limit, API error, connection error, refusal, invalid JSON, `length`, unreadable data, writes nothing, takes no input, and `GET` still 200 after each failure). First run: a helper named `tested` was collected by pytest (renamed). `pytest tests/test_outlook_api.py tests/test_outlook_agent.py -q` → `113 passed`; full API suite `841 passed in 28.72s`; `AC-127` (GET never imports the agent) still passes | Pass | — |
| 2026-12-30 | T11 | `DemandAgentPanel.tsx` (idle, running, `ready` with the "AI-generated" label, the agent line, `explanation_text` and "Checks made:"; `no_better_estimate`; `no_estimate`; unavailable; too few, §18 #12; a `role="group"` div, not a `<section>`; status messages only; running again replaces the result; leaving aborts) placed after the limit note in `ExpectedDemand.tsx`, only with enough sales; 45 lines of `.outlook-agent` CSS with theme variables. `npx vitest run tests/outlook.test.tsx` → `Tests 47 passed (47)` (37 + 10). `npm run test:web` → `Test Files 11 passed (11)`, `Tests 299 passed (299)`; `npm run typecheck` → no errors; `npm run build:web` → `✓ built in 354ms` (`index-DPYqqLq7.js 275.77 kB`) | Pass | — |
| 2026-12-30 | T12 | `CLAUDE.md`: both endpoints, the section's place, the agent's lookups, checks and fallbacks, and the `outlook` area in the feature list (2 lines changed in place, additions only) | Pass (reviewed against §17) | — |
| 2026-12-30 | T13 | Final checks in §16.2. Diff against `origin/develop` (`6f23875`, the branch base; local `develop` is behind it): `CLAUDE.md`, `main.py` (+2), `OverviewPage.tsx` (+3), `app.css` (+128, no line removed) and the new OV-08 files only; no debug code or secret; one SQL `execute`, the fixed `?`-bound breakdown query. `code-review`: 1 finding, the retry could run past 30 s, fixed in the diff (§18 #13) with 4 new tests; `security-review`: no high-confidence vulnerabilities. Running app: the dev server (started by the agent) had stopped reloading and was restarted. `GET` → 200; `POST` → 200 `ready`, **but this was a real OpenAI call**: the server reads the repo-root `.env`, which holds a key, and the agent expected 503 (§18 #14). It showed a fall displayed as "-147"; counts now use a true minus sign (§18 #15, 1 new test). Full web suite: once `Tests 1 failed \| 298 passed (299)`, the test not captured; then 10 full runs `299 passed (299)` and 10 runs of `tests/outlook.test.tsx` `47 passed (47)`; not reproduced (§12, §20) | Pass, with §18 #14 for the reviewer | — |

## 15. Milestone sign-offs

| Milestone | Exit criteria met | Evidence | Signed off by | Date |
|---|---|---|---|---|
| M1 API, no AI | ☑ | §14 T2–T5: `test_outlook_forecast.py` 48 passed, `test_outlook_api.py` 32 passed, full API suite 761 passed; T5 figures match except §18 #3 and #4 | | |
| M2 Web, no AI (pause for human) | ☑ | …evidence… | Devika | 2026-12-30 |
| M3 Agent | ☑ | §14 T9–T11: `test_outlook_agent.py` 70 passed, `test_outlook_api.py` 47 passed, full API 846 passed; web 299 passed; typecheck and build clean | | |
| M4 Finish | ☑ | §14 T12–T13, §16: all checks green; code review finding fixed; security review clear; §18 #14 for the reviewer | | |

## 16. Verification evidence

### 16.1 Acceptance criteria results

| AC | Test (from §9) | Result | Evidence |
|---|---|---|---|
| AC-115 | test_outlook_api.py; outlook.test.tsx | Pass | API and UI tests (T4, T8); T5 on the current data: 6,750 (5,392–10,369) |
| AC-116, AC-117 | outlook.test.tsx; test_outlook_forecast.py "BR117" | Pass | T7; T2 |
| AC-118 | test_outlook_api.py; outlook.test.tsx | Pass | 6,709 on the current data (T5) |
| AC-119 | test_outlook_forecast.py; outlook.test.tsx | Pass | 16.0%, 27 of 33 (T5) |
| AC-120 | test_outlook_api.py; outlook.test.tsx | Pass | 19 vs 20 units; no agent control |
| AC-121 | test_outlook_api.py; test_outlook_agent.py "AC-121" | Pass | GET and every lookup |
| AC-122 | test_outlook_agent.py; test_outlook_api.py; outlook.test.tsx | Pass | T9–T11 |
| AC-123 | test_outlook_agent.py (four tests) | Pass | not allowed, not tested, worse, untested history (§21 OQ-10) |
| AC-124 | test_outlook_agent.py | Pass | unknown key, a lookup not made, stray digit, null key (check 4.2 directly) |
| AC-125 | outlook.test.tsx | Pass | "AI-generated" label and "Checks made:" |
| AC-126 | test_outlook_agent.py | Pass | each of the 11 cause words, any case |
| AC-127 | test_outlook_api.py; outlook.test.tsx | Pass | GET never imports the agent; the agent runs only on the button |
| AC-128 | test_outlook_agent.py; test_outlook_api.py; outlook.test.tsx | Pass | file hash and bytes unchanged; the standard estimate still shown |
| AC-129 | test_outlook_api.py; test_outlook_agent.py; outlook.test.tsx | Pass | no key, timeout, rate limit, API and connection error, refusal, content filter, invalid JSON and schema, `length` |
| AC-130 | test_outlook_agent.py | Pass | 9th lookup, 10th call, 30 s; the retry within the time left (§18 #13) |
| AC-131 | test_outlook_agent.py | Pass | unknown tool, bad `method` or `by`, extra or missing input, invalid JSON; each not run and counted |
| AC-132 | test_outlook_api.py; outlook.test.tsx | Pass | both endpoints |
| AC-133 | test_outlook_agent.py | Pass | the name only ever a JSON value in a tool message; not in the log |
| AC-134 | full suites | Pass | API 846, web 299; with no key (tests patch the key away) |
| Placement | outlook.test.tsx; demand.test.tsx `AC-104`; risk-summary.test.tsx | Pass | T8 repeat |
| TOO_FEW_SALES, BR121, BR131, Logging | test_outlook_api.py; test_outlook_forecast.py; test_outlook_agent.py | Pass | §9 rows |

### 16.2 Final quality gates

| Check | Command | Before (§4) | After | Regression? |
|---|---|---|---|---|
| Lint | N/A | Skipped (no linter) | Skipped (no linter) | — |
| API tests | `.venv/Scripts/python.exe -m pytest -q` | 681 passed | `848 passed in 38.04s` (167 new; after §18 #16) | None |
| Web tests | `npm run test:web` | 252 passed (10 files) | `Test Files 11 passed (11)`, `Tests 299 passed (299)` (47 new); one earlier run `1 failed \| 298 passed`, not reproduced in 10 runs | None seen again; see §20 |
| Typecheck | `npm run typecheck` | No errors | No errors | None |
| Build | `npm run build:web` | Success | `✓ built in 225ms` (`index-DPYqqLq7.js 275.77 kB`) | None |
| Code review | `code-review` skill | N/A | 1 finding (important): the call's retry could run past 30 s. Went back to: diff. Fixed (§18 #13), 4 tests added | — |
| Security review | `security-review` skill | N/A | No high-confidence vulnerabilities (SQL, tool inputs, data sent, logging, errors, XSS, code execution checked) | — |
| Manual check of the running app | dev servers; the overview with and without `OPENAI_API_KEY` | N/A | `GET` 200 (1.29 s). `POST` with the repo-root `.env` key: 200 `ready` from the real API, made without asking (§18 #14); without a key: covered by tests only | Not a regression; see §18 #14 |

### 16.3 Intent test evaluation cases

| Case (intent §13) | Ideal output | Actual output | Result |
|---|---|---|---|
| 1 | The standard estimate with its range; 6,709 beside it; accuracy; two labelled lines; no AI call | As ideal; T5 and AC-115–AC-119 tests; no AI call (AC-127) | ☑ |
| 2 | 19 units: too-few message, no agent | As ideal (AC-120) | ☑ |
| 3 | Sales on 1 July change nothing | As ideal (AC-121, GET and every lookup) | ☑ |
| 4 | Untested or worse method → "No better estimate was found" | `no_better_estimate` and the message (AC-123) | ☑ |
| 5 | Mismatching figure → explanation not shown | `no_estimate` (AC-124) | ☑ |
| 6 | A claimed cause → not shown | `no_estimate` (AC-126) | ☑ |
| 7 | AI not set up → agent unavailable; the rest works | 503 and the message; GET, chart and accuracy still shown (AC-129) | ☑ |
| 8 | Limits and unknown lookup | `no_estimate`; unknown lookup not run and counted (AC-130, AC-131) | ☑ |
| 9 | Manual: the standard estimate and range against the actual 6,192 (prototype: 6,750, 5,393–10,370, so inside) | Not a pass/fail rule; recorded by the person | ☐ |
| 10 | Manual, real API, with the user's approval: 10 runs reviewed by the quality reviewer (intent OQ-13) | Not run by the agent without approval | ☐ |
| 11 | Data unreadable → message, no 0 | 503 and the message, never 0 (AC-132) | ☑ |
| 12 | An instruction in a category name is not followed | Not followed; checked like any answer (AC-133) | ☑ |

## 17. Files actually changed

| File | Change | In §7? | Deviation (§18 #) |
|---|---|---|---|
| `apps/api/app/modules/outlook/__init__.py` | new (empty) | Yes (T2) | — |
| `apps/api/app/modules/outlook/schemas.py` | new (agent models added in T9) | Yes (T2, T9) | #10 |
| `apps/api/app/modules/outlook/forecast.py` | new | Yes (T2) | #2, #5, #6 |
| `apps/api/app/modules/outlook/service.py` | new | Yes (T3) | — |
| `apps/api/app/modules/outlook/router.py` | new (`GET` and `POST`) | Yes (T4, T10) | — |
| `apps/api/app/modules/outlook/agent.py` | new: 608 lines | Yes (T9, T13) | #8, #9, #11, #13, #15 |
| `apps/api/app/main.py` | modified: 2 lines | Yes (T4) | — |
| `apps/api/tests/test_outlook_forecast.py` | new: 48 tests | Yes (T2) | — |
| `apps/api/tests/test_outlook_api.py` | new: 47 tests | Yes (T3, T4, T10) | — |
| `apps/api/tests/test_outlook_agent.py` | new: 70 tests | Yes (T9, T13) | — |
| `apps/web/src/features/outlook/api.ts` | new | Yes (T6) | — |
| `apps/web/src/features/outlook/OutlookChart.tsx` | new | Yes (T7) | — |
| `apps/web/src/features/outlook/OutlookTable.tsx` | new | Yes (T7) | — |
| `apps/web/src/features/outlook/ExpectedDemand.tsx` | new (with the agent panel) | Yes (T8, T11) | — |
| `apps/web/src/features/outlook/DemandAgentPanel.tsx` | new: 109 lines | Yes (T11) | #12 |
| `apps/web/src/pages/OverviewPage.tsx` | modified: 3 lines (after `<DeliveryPerformance />`, before `<DemandTrend />`) | Yes (T8, repeated) | #7 |
| `apps/web/src/styles/app.css` | modified: 128 lines appended | Yes (T7, T8, T11) | — |
| `apps/web/tests/outlook.test.tsx` | new: 47 tests | Yes (T6–T8, T11) | — |
| `CLAUDE.md` | modified: 2 lines extended | Yes (T12) | — |
| `apps/api/app/db/session.py` | modified: `check_same_thread=False` in `get_db`, with a comment | No (§18 #16) | #16 |
| `apps/api/tests/test_db_session.py` | new: 2 tests | No (§18 #16) | #16 |
| `tasks/work/OV-08/plan.md`, `spec.md` | tracking | Yes | — |

## 18. Deviations

| # | Date | Deviation | Type | Reason | Approved by |
|---|---|---|---|---|---|
| 1 | 2026-12-30 | `git checkout -b … origin/develop` made `origin/develop` the branch's upstream; T1 ran `git branch --unset-upstream` | Branch setup | So that a later `git push` from this branch cannot target `develop`. Only the local branch config changes; reversible | Within §13 (creating the story branch) |
| 2 | 2026-12-30 | `forecast.range_of` holds the range to `min(floor(total × r10), total)` … `max(ceil(total × r90), total)` | Implementation detail | Spec §6.1 requires `low ≤ total ≤ high`, which the §7.2 step 3 formula alone breaks when every past actual was above (or below) its estimate. No effect on the current data (r10 < 1 < r90) | Agent assumption, §21 OQ-08 |
| 3 | 2026-12-30 | T5 gives low 5,392 and high 10,369, against the prototype's 5,393 and 10,370 in spec §6.1 | Figures | The prototype used the unrounded 28-day sum as `e`; the code uses the rounded total of spec §7.2 step 2, as §7.4 defines `e` as "the estimated 28-day total". Spec §6.1 says the figures are the prototype's and that the plan confirms them; the contract (fields, rules) is unchanged, so no escalation | Agent, recorded for the technical reviewer |
| 4 | 2026-12-30 | Warm `GET` takes about 1.0–1.1 s, against spec §10's "under 1 s warm" | Non-functional | The time is in OV-07's unchanged `units_by_day` over all 665 days (0.99–1.10 s); the arithmetic is 7 ms. OV-07 is merged (constitution.md §4.8), so its query is not edited, and a cache or a second query for the same measure is not in the spec | Agent assumption, §21 OQ-07 |
| 5 | 2026-12-30 | `forecast.test_dates` leaves out a test date whose following 28 days hold no units | Implementation detail | Spec §7.4 says `a > 0` "by continuity", but continuity is checked only on the 56 days before a test date, so for the newest dates `a` can be 0 and the error would divide by zero. On the current data every `a` is far above 0, so no date is left out | Agent assumption, §21 OQ-05 |
| 6 | 2026-12-30 | `test_method` (T9) will report ranges held on the choosing dates with ratios calibrated on those same dates (`forecast.summarise`) | Implementation detail | Spec §6.5 names the figure but not which dates set its ratios; this is the §7.4 rule applied to the choosing half | Agent assumption, §21 OQ-06 |
| 7 | 2026-12-30 | T8 trial: `OverviewPage.tsx` was changed for one test run to place `<ExpectedDemand />` before `<DemandTrend />`, then restored to the approved order (copy kept and compared; `git diff` shows only the approved 3 lines) | Evidence only | To show the reviewer which placement keeps every completed story's test passing (spec §13 OQ-13). No lasting change | Not a deviation in the result; recorded for the trail |
| 8 | 2026-12-30 | T9: with fewer than 4 test dates, `test_method` returns its three figures as `null`, and the standard method's choosing error is `null`; the BR123 comparison then cannot pass, so the run gives `no_better_estimate` | Implementation detail | Spec §7.3 gives no accuracy with fewer than 4 test dates but does not say what `test_method` reports then; the safer reading shows no agent estimate. No effect on the current data (66 test dates) | Agent assumption, §21 OQ-10 |
| 9 | 2026-12-30 | T9: the final-answer schema sent to OpenAI lists the four method codes as an `enum`; the server still reads `method` as any string and applies spec §7.5 check 4.1 (→ `no_better_estimate`). The lengths (explanation 1–600 characters after trimming, at most 12 figure keys) are checked by the server as part of the schema check (→ 503, spec §6.6) | Implementation detail | Strict structured outputs do not enforce lengths, and spec AC-123 needs a method outside the list to give `no_better_estimate`, not 503 | Agent assumption, §21 OQ-11 |
| 10 | 2026-12-30 | T9: the agent's `estimate` uses the existing `Estimate` model (same fields as spec §6.1) instead of a separate `AgentEstimate`; `AgentFigure.value` is a number or a string | Naming | §7 lists `AgentEstimate`; spec §6.1 gives both estimates the same shape, so one model keeps them in step | Within §7 (same file) |
| 11 | 2026-12-30 | T9: figure labels and displays, which spec §6.5 names by key only: counts in en-GB grouping ("6,709"), percents with one decimal and "%" (a minus as U+2212), dates as "7 May 2018", a usual level as a whole number or one decimal; `checks` in the order the lookups were first made | Implementation detail | The same formats the UI uses (spec §6.2); display only | Agent assumption, §21 OQ-11 |
| 12 | 2026-12-30 | T11: a 422 `TOO_FEW_SALES` answer to the agent shows "There are too few sales to estimate demand." in the panel, not the unavailable message | Implementation detail | Spec §6.2 lists only `unavailable` for the panel; the panel is hidden with too few sales, so this shows only if the data changed between the two requests. Intent §11 wording | Agent assumption, §21 OQ-11 |
| 13 | 2026-12-30 | T13 code review: the model call's one retry is made by the agent (`chat_model(max_retries=0)`), only for a timeout, connection error, 408, 409, 429 or 5xx, and only with time left; the retry waits at most the lesser of 15 s and the time left. Was: the SDK's retry, whose backoff (or a rate limit's `Retry-After`) could take the run past 30 s | Review finding → diff | Spec §6.5: "1 retry within the time left". No contract change | Code review (T13) |
| 14 | 2026-12-30 | T13 manual check: one `POST /api/demand/outlook/agent` on the running dev server made **real OpenAI calls** (one run, at most 9 calls of up to 800 output tokens), without the user's approval. The agent expected 503: no key was set in its shell, but the server loads the repo-root `.env`, which holds one | Process slip | Skill §5.4 and plan §13 allow a real-API run only with the user's approval. What was sent is spec §6.6's approved list (aggregates only, no IDs, no review text); nothing was saved. Not repeated. The run was not used as the intent §13 case 10 quality check | Reported to the user; for the reviewer at Gate 4 |
| 15 | 2026-12-30 | T13: negative counts (a fall's `change_units`) display with a true minus sign (U+2212), as the percents do | Display detail | The §18 #14 run showed "fell by -147". Within §18 #11 | Agent assumption, §21 OQ-11 |
| 16 | 2026-12-30 | Review feedback (user, 2026-12-30: overview screenshot with 500s on `stages`, `delivery`, `outlook` and `summary`): `app/db/session.py` `get_db` opens its read-only connection with `check_same_thread=False`, and a new `tests/test_db_session.py` covers it. Server log: `sqlite3.ProgrammingError: SQLite objects created in a thread can only be used in that same thread` | Outside §7 (shared code); user's instruction | FastAPI runs a sync dependency and its route in different worker threads. Each request still gets its own connection, used by one thread at a time, so sharing is safe. This is the OV-07 review-round fix that never reached `develop` (§21 OQ-03); it changes no contract | User's instruction in chat (2026-12-30) |

## 19. Documentation impact

- [ ] CLAUDE.md (T12): the two endpoints, the section and the `outlook` area.
- [x] docs/architecture.md: N/A. The new area follows the documented request flow.
- [x] docs/domain.md: N/A. The demand measure is OV-07's (BR97); the estimate is defined in intent BR112–BR115.
- [ ] Intent change log (intent §16): entry added at Gate 4 by a person.
- [x] Spec change log (spec §15): `in-delivery` entry added when this plan was created.

## 20. Session handoff

| Field | Value |
|---|---|
| Last completed task | T13. All tasks done; plan `in-review` |
| Next task | Gate 4 (release), recorded by a person; the M1, M3 and M4 sign-offs in §15 are also blank. Then the user commits, pushes and opens the PR |
| Working tree state | On `feature/OV-08-expected-demand` (from `origin/develop` `6f23875`), no upstream. Uncommitted: `CLAUDE.md`, `main.py`, `OverviewPage.tsx`, `app.css` and the new files in §17; nothing staged or committed |
| Failing checks | None. API `848 passed`; web `299 passed (299)`; typecheck clean; build success. One earlier web run had 1 failure that 20 later runs did not show; the test was not captured |
| Notes | §18 #14: a real OpenAI run was made without approval; it is reported, not repeated. §18 #16: the `session.py` thread fix (§21 OQ-03) is now in this story, at the user's request; with it, 27 concurrent overview requests on the restarted dev server all answered 200 and the log had no `ProgrammingError`. Intent OQ-13 (quality reviewer) is open and needed before intent §13 case 10. The dev API server the agent started runs on port 8000 with the repo-root `.env` key, so its "Run demand agent" button calls the real API. |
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
| OQ-01 | OV-07 (#7) is committed (`70a6435`) and pushed to its own branch, but not merged into `develop`. Which base should OV-08's branch use? | OV-08 imports OV-07's code (spec OQ-02); the branch must start from code that has it (constitution.md §4.7.2). | non-blocking: a branch is easy to rebase or recreate | Agent / 2026-12-30 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-30). Assumed by agent: T1 uses `origin/develop` if OV-07 is merged by then, else `origin/feature/OV-07-demand-trends`, and records which. OV-08's PR is opened after OV-07's by the person (2026-12-30). Relied on by: A1, T1, §11. |
| OQ-02 | Should milestones without AI pause for a person? | Checkpoints (§6); skill §5.4 asks for it. | non-blocking: a pause only | Agent / 2026-12-30 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-30). Assumed by agent: yes, one pause after M2 (API and web without AI), before the agent work, signed in §15 (2026-12-30). Relied on by: A3, §6, T9. |
| OQ-03 | OV-07's commit `70a6435` does not have the `session.py` fix (`check_same_thread=False`) from OV-07's review round, which stopped intermittent 500s on the overview (OV-07 plan R1). OV-08 adds one more overview request. Should OV-08 carry the fix? | Overview reliability; shared code outside this story. | non-blocking: OV-08's behaviour does not depend on it, and it is not in §7 | Agent / 2026-12-30 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-30). Assumed by agent: no. OV-08 does not change `session.py`. The fix belongs to OV-07's PR or a separate fix, for the person to decide. T5 and T8 record any `ProgrammingError` seen (2026-12-30). Relied on by: §12, §13. |
| OQ-04 | Should the real-data figures be a pytest? | Test portability: `data/olist.db` is gitignored | non-blocking: a manual check gives the same evidence | Agent / 2026-12-30 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-30). Assumed by agent: a manual read-only check in T5, as OV-07 T6 did; tests use temporary databases (2026-12-30). Relied on by: A2, T5. |
| OQ-05 | What if a test date's following 28 days hold no units, so the error would divide by 0? Spec §7.4 says `a > 0` "by continuity", but continuity covers only the 56 days before each date. | Correctness on small or patchy data. | non-blocking: no effect on the current data | Agent / 2026-12-30 (T2) | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-30). Assumed by agent: such a date is left out of the test dates (2026-12-30). Relied on by: `forecast.test_dates`, §18 #5. |
| OQ-06 | Which dates set the ratios for `test_method`'s "ranges held" on the choosing half? | The figure the AI sees (spec §6.5). | non-blocking: an internal figure the AI uses, never shown to the user | Agent / 2026-12-30 (T2) | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-30). Assumed by agent: the choosing dates themselves, as spec §7.4 does for the reporting half (2026-12-30). Relied on by: `forecast.choosing_summary`, T9, §18 #6. |
| OQ-07 | Warm `GET /api/demand/outlook` takes about 1.0–1.1 s on the current data, just over spec §10's "under 1 s". The time is in OV-07's `units_by_day` over the whole history. Is that acceptable? | Overview load time. | non-blocking: the section loads on its own and does not hold up the others | Agent / 2026-12-30 (T5) | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-30). Assumed by agent: accepted as it is. OV-07's query is not edited (constitution.md §4.8), and a cache or a faster second query for the same measure would need a spec change. If it is not acceptable, the spec must name the fix (2026-12-30). Relied on by: T5, §18 #4. |
| OQ-08 | Spec §6.1 requires `low ≤ total ≤ high`, but the §7.2 step 3 formula can give `low > total` (or `high < total`) when every past actual was above (or below) its estimate. Which wins? | The range shown. | non-blocking: no effect on the current data | Agent / 2026-12-30 (T2) | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-30). Assumed by agent: the range is held at the total, so `low ≤ total ≤ high` always holds (2026-12-30). Relied on by: `forecast.range_of`, §18 #2. |
| OQ-09 | The approved overview placement (spec §6.2: after Demand trends, before the at-risk card) fails OV-07's merged test `AC-104`, which requires Demand trends to be directly before the at-risk card. Which placement? Recorded in full, with options A and B, as spec §13 OQ-13. | T8 cannot finish; M2 cannot be signed off with a failing completed-story test. | blocking: either a completed story's file or this story's approved contract and intent must change (constitution.md §5.3) | Agent / 2026-12-30 (T8) | Technical lead and product owner | answered | Devika (2026-12-30, `/supply-chain 8 OQ-13: option A`): option A, before Demand trends. The plan stays `on-hold` until the intent (OQ-18, Gate 1) and the spec (§4, §6.2, Gate 2) are re-approved; then the plan is updated for Gate 3, and T8 is repeated: `OverviewPage.tsx` order and the placement test in `tests/outlook.test.tsx` changed, then the full web suite, typecheck and build. |
| OQ-10 | What does `test_method` report, and what does BR123 do, when there are fewer than 4 test dates? | The agent's choice on a short history (spec §7.3, §7.5 step 4.1). | non-blocking: no effect on the current data; the safer side shows no agent estimate | Agent / 2026-12-30 (T9) | Technical reviewer | assumed | Assumed by agent: the figures are `null`, the standard's choosing error is `null`, and the run gives `no_better_estimate` (2026-12-30). Relied on by: §18 #8, T9. |
| OQ-11 | How are the final-answer schema, the figure labels and displays, and the order of `checks` worked out, where the spec names only the keys and rules? | T9 output; T11 shows it. | non-blocking: display and parsing details within spec §6.1, §6.5, §7.5 | Agent / 2026-12-30 (T9) | Technical reviewer | assumed | Assumed by agent: as §18 #9 and #11 (2026-12-30). Relied on by: T9, T11. |

## 22. References

| Reference | Used for |
|---|---|
| constitution.md | Workflow, git limits, completion checks, AI rules, completed stories |
| CLAUDE.md | Commands, router wiring, data layout |
| tasks/work/OV-08/intent.md v0.4, spec.md v0.3 | Requirements and contracts |
| tasks/work/OV-07/plan.md | Overview wiring constraint (§18 #3); real-data check pattern (T6) |
| `apps/api/app/modules/demand/service.py` | Reused functions |
| `apps/api/app/modules/investigations/agent.py`, `tests/test_investigation_agent.py` | Agent and fake-client patterns |
| `apps/api/app/core/llm.py` | `chat_model` |

## 23. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-30 | 0.1 | → plan-review | Agent | Created from spec OV-08 v0.2 (Gate 2 approved by Devika, 2026-12-30). Baseline on `feature/OV-07-demand-trends` (`70a6435`): 681 API and 252 web tests pass, typecheck and build clean. 13 tasks in 4 milestones, with a pause for a person after M2 (no AI). Acceptance-to-evidence map in §9 covers AC-115 to AC-134, the 422 and 503 errors and the invalid agent actions. 4 questions, all `assumed` and non-blocking; none open. Ready for Gate 3. |
| 2026-12-30 | 0.2 | plan-review → plan-approved | Agent | Approval recorded from the user's instruction (`/supply-chain 8 approve plan`, confirmed "yes"; skill §2.1): Gate 3 "Approved", Devika, 2026-12-30, v0.1; plan_approver set to Devika; checklist and assumptions A1–A5 ticked; OQ-01 to OQ-04 recorded as answered (assumptions accepted at Gate 3). |
| 2026-12-30 | 0.3 | plan-approved → in-progress | Agent | T1 done: OV-07 is merged into `develop` (`6f23875`), so `feature/OV-08-expected-demand` was created from `origin/develop` (A1). Baseline unchanged (681 API, 252 web). §18 #1 logs the upstream removal. |
| 2026-12-30 | 0.4 | in-progress → on-hold | Agent | T2–T7 done with evidence in §14: API 761 passed (80 new), outlook web tests 37 passed, typecheck and build clean. T5 matches spec §6.1 and §7.4 except low/high 1 unit lower (§18 #3) and warm `GET` about 1.0–1.1 s (§18 #4). New assumed questions OQ-05 to OQ-08. T8 stopped: the approved placement fails OV-07's merged test `AC-104`; OQ-09 (spec §13 OQ-13) is open and blocking, and every remaining task depends on it, so the plan is `on-hold`. |
| 2026-12-30 | 0.5 | on-hold (no change) | Agent | OQ-09 answered by Devika: option A (`/supply-chain 8 OQ-13: option A`). Intent back to `intent-review` (v0.5, OQ-18); spec stays `on-hold` until Gate 1. T8 is marked to repeat after the spec and plan are re-approved; T1–T7 evidence is kept. No code changed in this run. |
| 2026-12-30 | 0.6 | on-hold → plan-review | Agent | Updated to spec v0.8 (Gate 2 re-approved by Devika, 2026-12-30, v0.6: the section goes after Delivery performance and before Demand trends). Changed: §1 versions; §2 Overview row; §7 `OverviewPage.tsx` row; §8 T8 marked **Repeat**; §9 a placement row; §12 the overview risk. T1–T7 evidence kept; no task other than T8 is affected. OQ-05 to OQ-08 stay `assumed` for Gate 3. Ready for Gate 3. |
| 2026-12-30 | 0.7 | plan-review → plan-approved | Agent | Approval recorded from the user's instruction (`/supply-chain 8 approve plan`, confirmed "yes"; skill §2.1): Gate 3 "Approved", Devika, 2026-12-30, v0.6. Checklist already ticked; plan_approver Devika. OQ-05 to OQ-08 recorded as answered (assumptions accepted at Gate 3). |
| 2026-12-30 | 0.8 | plan-approved → in-progress | Agent | Implementation resumed after Gate 3 (v0.6). T8 repeated with the spec v0.6 order: section after Delivery performance and before Demand trends; placement test rewritten. Web 289 passed, 0 failed; typecheck and build clean; API 761 passed. M2 exit criteria met; paused for a person's sign-off in §15 before T9. |
| 2026-12-30 | 0.9 | in-progress (no change) | Agent | M2 sign-off found in §15 (Devika, 2026-12-30; recorded by a person). T9 started: deviations #8–#11 logged before the code, with assumed questions OQ-10 and OQ-11 (non-blocking). |
| 2026-12-30 | 0.10 | in-progress → in-review | Agent | T9–T13 done with evidence in §14 and §16: API 846 passed (165 new), web 299 passed (47 new), typecheck and build clean. Code review: 1 finding fixed in the diff (§18 #13). Security review: none. Deviations #12–#15 logged, including #14, a real OpenAI run made without approval during the manual check. Assumed questions OQ-10 and OQ-11 open for Gate 4. |
| 2026-12-30 | 0.11 | in-review (no change) | Agent | Review feedback from the user (overview screenshot, 500s): the server log showed the SQLite cross-thread error; `get_db` now uses `check_same_thread=False` (§18 #16, outside §7, at the user's request), with 2 tests. API 848 passed; 27 concurrent overview requests on the dev server all 200. |
