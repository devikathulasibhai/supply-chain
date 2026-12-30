---
plan_id: DR-07
title: Investigate and suggest an action
intent: tasks/work/OV-04/DR-07/intent.md
spec: tasks/work/OV-04/DR-07/spec.md
status: done
version: 0.10
author: Agent
plan_approver: Devika
release_approver: Devika
created: 2026-12-29
last_updated: 2026-12-29
branch: feature/DR-07-investigate-suggest-action
pr: null
current_task: null
issue: 59
parent: OV-04 (#4)
depends_on: ["OV-04 (#55)", "DR-04 (#56)"]
---

# Investigate and suggest an action — Implementation Plan

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Paths adapted to tasks/work/<PARENT-ID>/<SUB-STORY-ID>/ per constitution.md §4.1; commits and `pr:` follow constitution.md §4.7. -->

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
2. **Stop at every gate.** After planning, set `plan-review`. After execution, set `in-review`; `pr:` stays `null` until a person gives the link (constitution.md §4.7.5). In both cases, summarise and end the turn.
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
9. **Assume visibly, never silently** (constitution.md §5). If anything is unclear, missing or conflicting, raise an open question with your best matching assumption (status `assumed`) and carry on. Stop only for the cases in constitution.md §5.3, which stay `open`. During implementation, also log each assumption as a deviation in §18 and continue; a §5.3 question stops only the tasks it affects.

---

# Part A — Baseline

## 1. Source documents

| Document | Path | Version | Approved on | Approved by |
|---|---|---|---|---|
| Intent | [intent.md](intent.md) | v0.4 (approved at v0.2) | 2026-12-29 | Devika |
| Spec | [spec.md](spec.md) | v0.3 (approved at v0.1) | 2026-12-29 | Devika |

**Project docs read**

- [x] constitution.md (v0.5)
- [x] CLAUDE.md
- [x] docs/architecture.md
- [x] docs/domain.md
- [x] tasks/work/OV-04/OV-04/spec.md, DR-04/spec.md, DR-06/spec.md (linked contracts)

## 2. Codebase reconnaissance

| Area | Finding (file:line) | Impact on plan |
|---|---|---|
| AI client | `chat_completion` passes `tools` and `response_format` through and sets `reasoning_effort: "none"` when tools are given (`apps/api/app/core/llm.py:51`, `:69`) | No change to `llm.py` (spec OQ-08); the agent passes a fake client in tests |
| DR-04 AC-51 | The test reads every `risks/*.py` and fails on "llm" or "openai" (`apps/api/tests/test_risk_reasons.py:285-293`) | The agent and its imports stay in `investigations/`; `risks/service.py` only gains `order_facts`, whose text names neither (spec OQ-01) |
| OV-04 facts | `load_facts` returns `OrderFacts` and `History` (`apps/api/app/modules/risks/service.py:259`); `score_orders` caches only `Scoring` (`:616`); rule names and severities in `RULES` (`:55`) | T2 adds `order_facts`, which caches `(eligible, history)` beside `Scoring` under the same key so every figure matches the list; `RULES` gives `matched_rules` names |
| Read-only connection | `get_db` opens `olist.db` with `mode=ro` (`apps/api/app/db/session.py:9`) | Lookups use it; `get_decisions_db` is added beside it (spec OQ-02) |
| Routers | `main.py` includes three routers under `/api` (`apps/api/app/main.py:19-21`) | T7 adds the investigations router there |
| Expanded row | `RiskTable` renders `RiskReasonList` then `ReviewEvidence` in the expanded row (`apps/web/src/features/risks/RiskTable.tsx:107-108`); `order.level` is available (`:60`) | T10 adds `<InvestigationPanel>` after line 108 for High orders only |
| Web API module | `ReviewEvidenceError` and `fetchReviewEvidence` (`apps/web/src/features/risks/api.ts:353`, `:373`) | T9 adds the two new calls the same way |
| Migrations | `apps/api/migrations/` holds only `.gitkeep` | T4 adds `migrations/decisions/0001_create_decisions.sql` |
| Branches | DR-06 is committed on `feature/DR-06-review-evidence` (`41853ac`) with PR #64 open; `origin/develop` (`6438e34`) does not yet contain it; the local `develop` is far behind (`38c7e4a`) | T1 branches from `origin/develop` only after PR #64 is merged, since the panel goes below DR-06's `ReviewEvidence` (§21 OQ-01) |

## 3. Assumptions

| ID | Assumption | Confirmed at Gate 3 |
|---|---|---|
| A1 | Implementation starts after PR #64 (DR-06) is merged into `develop`; the branch `feature/DR-07-investigate-suggest-action` is created from the up-to-date `origin/develop` (§21 OQ-01). | ☑ |
| A2 | Tests point `DECISIONS_DB_PATH` at a temporary file and pass a fake OpenAI client, as the DR-06 tests do; no test touches `data/` or the network (§21 OQ-02). | ☑ |
| A3 | The 30-second limit is tested with an injectable clock, not by waiting (§21 OQ-03). | ☑ |
| A4 | AC-87's "no message has been sent" is evidenced by: the imported database file's hash and size unchanged; the only client called is the fake one; no module of `investigations/` imports an HTTP, mail or socket library other than through `llm.py` (§21 OQ-04). | ☑ |
| A5 | Intent cases 1, 2 and 13 need the real model to judge which action comes first; with the fake client the plan checks their plumbing on the clean data (figures equal to the data, labels, states). The real-model run is a manual step that needs the user's approval (§21 OQ-05). | ☑ |

## 4. Pre-flight baseline

Run on 2026-12-29, before any change, on the current tree.

| Check | Command | Result before changes |
|---|---|---|
| Working tree / branch | `git status -sb` | On `feature/DR-06-review-evidence`, 1 commit ahead of `origin/develop` (`41853ac`, DR-06, PR #64 open); untracked: `tasks/work/OV-04/DR-07/` only |
| Install | N/A — nothing installed; uv is missing, the API venv `apps/api/.venv` is used | — |
| Lint | N/A — no linter in the project | — |
| API tests | `.venv/Scripts/python.exe -m pytest -q` (from `apps/api`) | `380 passed in 10.22s` |
| Web tests | `npm run test:web` | `Test Files 8 passed (8)`, `Tests 177 passed (177)` |
| Typecheck | `npm run typecheck` | exit 0 |
| Build | `npm run build:web` | `dist/assets/index-XWv-B3mk.js 248.62 kB`, `✓ built in 373ms` |

---

# Part B — Plan

## 5. Approach summary

Build the non-AI parts first and prove them with tests: the facts hook in OV-04's service, the four lookups and their figures, and the decision store with its migration and the decisions route. A person then checks the figures against the at-risk list (M1). Next the agent: the tool loop, the limits and the output checks, all against a fake client (M2), then the investigation route and every fallback case (M3). Then the panel and its API calls, checked by a person in the running app (M4), and finally the docs, the full gates, the diff read and the two reviews (M5). This order keeps every figure and every write testable before any AI call exists, as skill §5.4 asks.

## 6. Milestones and checkpoints

| Milestone | Tasks | Exit criteria (all green) | Pause for human? |
|---|---|---|---|
| M1 Lookups and decisions (no AI) | T1–T5 | T2–T5 tests pass; OV-04, DR-04, OV-13, DR-06 tests unchanged and passing; a scratch run prints the lookups of 2 High orders on the clean data, their figures equal to the list's | **Yes**: a person compares the printed figures with `/risks/orders` and signs §15 |
| M2 The agent | T6 | `tests/test_investigation_agent.py` passes with the fake client | No |
| M3 Investigation route and fallback | T7–T8 | `tests/test_investigation_api.py` passes; full API suite passes with and without `OPENAI_API_KEY` | No |
| M4 The panel | T9–T10 | `tests/investigation.test.tsx` passes; web suite and typecheck green; the running app shows "Investigate" on High orders only, and "AI suggestions are not available right now" without a key | **Yes**: a person looks at the running app and signs §15 |
| M5 Finish | T11–T13 | §16.2 green; every §16.1 row passes; reviews run, findings resolved | No (then Gate 4) |

## 7. Files to change

| File | Change | Purpose | Tasks |
|---|---|---|---|
| `apps/api/app/core/config.py` | modify (addition) | `decisions_db_path()` (`DECISIONS_DB_PATH`) | T1 |
| `apps/api/app/modules/risks/service.py` | modify (addition) | `order_facts(db, order_id, as_of)` from the same cached load | T2 |
| `apps/api/app/modules/investigations/__init__.py` | new | Feature area | T3 |
| `apps/api/app/modules/investigations/service.py` | new | Four lookups, figure catalogue, review-count SQL | T3 |
| `apps/api/migrations/decisions/0001_create_decisions.sql` | new | The `decisions` table (spec §5) | T4 |
| `apps/api/app/modules/investigations/decisions.py` | new | `migrate`, `save_decision` | T4 |
| `apps/api/app/db/session.py` | modify (addition) | `get_decisions_db` | T4 |
| `apps/api/app/modules/investigations/schemas.py` | new | `Investigation`, `Suggestion`, `Figure`, `DecisionRequest`, `Decision` | T5, T7 |
| `apps/api/app/modules/investigations/agent.py` | new | Pending-suggestion store (T5); loop, prompt, tools, checks, log line (T6) | T5, T6 |
| `apps/api/app/modules/investigations/router.py` | new | Decisions route (T5); investigation route (T7) | T5, T7 |
| `apps/api/app/main.py` | modify (addition) | Include the investigations router under `/api` | T5 |
| `apps/api/tests/test_investigation_lookups.py` | new | T2–T3 tests | T2, T3 |
| `apps/api/tests/test_decisions.py` | new | T4–T5 tests | T4, T5 |
| `apps/api/tests/test_investigation_agent.py` | new | T6 tests | T6 |
| `apps/api/tests/test_investigation_api.py` | new | T7–T8 tests | T7, T8 |
| `apps/web/src/features/risks/api.ts` | modify (addition) | Types, `startInvestigation`, `saveDecision`, error kinds | T9 |
| `apps/web/src/features/risks/InvestigationPanel.tsx` | new | The panel | T10 |
| `apps/web/src/features/risks/RiskTable.tsx` | modify (addition) | `<InvestigationPanel>` in the expanded row of High orders | T10 |
| `apps/web/src/styles/app.css` | modify (addition) | `.investigation*` rules | T10 |
| `apps/web/tests/investigation.test.tsx` | new | T9–T10 tests | T9, T10 |
| `CLAUDE.md` | modify (addition) | The endpoints, the decision store, `DECISIONS_DB_PATH` | T11 |
| `tasks/work/OV-04/DR-07/*.md` | modify | Evidence, change logs | all |

Scratch scripts for M1 and the evaluation live in the session scratchpad, outside the repository. No file of a completed story is edited except the additions above (constitution.md §4.8.2), and no test of a completed story is changed.

## 8. Task breakdown

| # | Task | Spec/intent refs | Files | Depends on | Verification command + expected result | Done |
|---|---|---|---|---|---|---|
| T1 | Check PR #64 is merged; fetch; create `feature/DR-07-investigate-suggest-action` from `origin/develop`; set `branch:`; add `decisions_db_path()`. | spec §4, §6.3; A1 | `config.py` | — | `git merge-base --is-ancestor 41853ac origin/develop` → exit 0; `pytest -q` → 380 passed | ☑ |
| T2 | `risks.service.order_facts`: the order's `OrderFacts` and the `History`, cached with `Scoring` under the same key; tests that it agrees with `score_orders` and that the AC-51 test still passes. | spec §4, §7 step 2; BR78, BR91 | `risks/service.py`, `test_investigation_lookups.py` | T1 | `pytest -q tests/test_investigation_lookups.py tests/test_risk_reasons.py tests/test_risk_orders.py` → all pass | ☑ |
| T3 | `investigations/service.py`: the four lookups with their keys, labels and display rules (spec §6.1, §6.5); stage by the OV-02 date rule; RK6/route thresholds as OV-04; the review count SQL (DR-06 BR62 counting, `?` parameters); `null` → "Not available", 0 reviews → "No past reviews". | spec §6.5, §7 step 2; BR78, BR83; AC-93, AC-94 | `investigations/__init__.py`, `investigations/service.py`, `test_investigation_lookups.py` | T2 | `pytest -q tests/test_investigation_lookups.py` → all pass, incl. `test_ac93_*`, `test_ac94_*`, figures equal to fixture data as of `D`, reviews after `D` and of the order itself not counted | ☑ |
| T4 | Migration file; `decisions.migrate` (user_version, one transaction per file); `get_decisions_db`; `save_decision` with every check of spec §7 step 6 and §8. | spec §5, §7 step 6, §8; BR86–BR89; AC-89, AC-90, AC-98 | `0001_create_decisions.sql`, `decisions.py`, `session.py`, `test_decisions.py` | T3 | `pytest -q tests/test_decisions.py` → all pass: migrate twice is a no-op; three decision kinds saved with time and final text; empty or long edit → `INVALID_DECISION`; second decision → `DECISION_ALREADY_MADE`; unwritable path → `DECISIONS_UNAVAILABLE`; `olist.db` untouched | ☑ |
| T5 | Schemas; the pending-suggestion store in `agent.py` (IDs, 1,000 / 24 h, removal after a decision); the decisions route; include the router in `main.py`. | spec §6.1, §7 steps 5–6, §8; BR86, BR87 | `schemas.py`, `agent.py`, `router.py`, `main.py`, `test_decisions.py` | T4 | `pytest -q tests/test_decisions.py` → all pass, incl. route tests for every §8 decision code and the error shape; `pytest -q` → 380 + new, 0 failed | ☑ |
| | **M1 pause:** scratch script prints the lookups for 2 High orders (1 with the seller, 1 with the carrier) on the clean data; record §16, fill §20, stop. | §6 M1 | — | T5 | A person signs §15 M1 | ☐ |
| T6 | The agent: system prompt; four tool definitions (no parameters); lookup 1 by the server; the loop with 6 lookups, 7 calls, 30 s (injectable clock), per-call timeout and retries; strict final schema; checks (action, no digits, figure keys, duplicates); `action_label`; figures copied from lookups; the log line. | spec §6.5, §6.6, §7 steps 1–5; BR79–BR85; AC-82, AC-85, AC-86, AC-95, AC-97 | `agent.py`, `test_investigation_agent.py` | M1 | `pytest -q tests/test_investigation_agent.py` → all pass, incl. a fake client that calls each tool, repeats one, calls an unknown one, sends arguments, exceeds 6 lookups, exceeds 7 calls, runs past 30 s; answers with a bad action, a digit, an unlooked-up key, a `null` key, a duplicate; a lookup value carrying an instruction; the request payload holds only the §6.6 fields | ☑ |
| T7 | The investigation route: `ORDER_NOT_HIGH`, `RISK_DATA_UNAVAILABLE`, result shape; no key → 503 before any lookup is sent. | spec §6.1, §8; BR75, BR90; AC-82–AC-84, AC-87, AC-96 | `router.py`, `schemas.py`, `test_investigation_api.py` | T6 | `pytest -q tests/test_investigation_api.py` → all pass, incl. Medium, Low, unknown and not-at-risk orders → 422; `olist.db` hash unchanged after an investigation; the decision store not opened by an investigation; no DR-06 call | ☑ |
| T8 | Fallback: no key, timeout, refusal, rate limit, connection error, invalid JSON, schema failure, `length` → 503 `AI_SUGGESTIONS_UNAVAILABLE` and nothing kept; a decision without a suggestion (no approval step skipped); the list, summary and review evidence unchanged with these failures; full suite with and without a key. | spec §6.6, §8; BR86, BR90; AC-91, AC-92, AC-99 | `test_investigation_api.py` | T7 | `pytest -q` → all pass; with `OPENAI_API_KEY` unset and with a dummy key (base URL `http://127.0.0.1:9`) → same count, 0 failed | ☑ |
| T9 | Web API module: types, `startInvestigation`, `saveDecision`, `InvestigationError` (`not_high`, `unavailable`), `DecisionError` (`save_failed`), shape guards, `encodeURIComponent`, abort rethrown. | spec §6.1, §8 | `api.ts`, `investigation.test.tsx` | T8 | `npm run test:web -- investigation` → all pass | ☑ |
| T10 | `InvestigationPanel` with every state of spec §6.2; `RiskTable` addition for High only; CSS. | spec §6.2, §10; S1–S5, BR75, BR76, BR81, BR83, BR86–BR89; AC-82–AC-84, AC-88–AC-91, AC-93, AC-94 | `InvestigationPanel.tsx`, `RiskTable.tsx`, `app.css`, `investigation.test.tsx` | T9 | `npm run test:web` → all pass (177 + new); `npm run typecheck` → exit 0 | ☑ |
| | **M4 pause:** restart the API and Vite; check in the running app: "Investigate" on a High order only; without a key "AI suggestions are not available right now"; the list, reasons and review evidence unchanged; record §16, fill §20, stop. | §6 M4 | — | T10 | A person signs §15 M4 | ☐ |
| T11 | Update the project docs listed in §19. | §19 | `CLAUDE.md` | M4 | Docs reviewed against §17 || ☑ |
| T12 | Run the full quality gates and the intent evaluation cases. | §16; intent §13 | — | T11 | All §16.2 checks green; intent §13 cases 3–12 pass with the fake client; cases 1, 2 and 13 as A5 || ☑ |
| T13 | Read the full diff against `origin/develop`; run `code-review` and `security-review` (the change touches SQL, the LLM and data sent out); fix findings or escalate; set `in-review`; fill §20. | skill §4.6–§4.8; constitution.md §4.4–§4.5 | as findings require, within §7 | T12 | Findings recorded in §18.1 with the stage each went back to; §16.2 re-run green after fixes || ☑ |

## 9. Test plan

| AC/rule | Test file | Test name | Level | Task | Fixtures |
|---|---|---|---|---|---|
| AC-82 | `tests/test_investigation_agent.py`, `tests/test_investigation_api.py`, `tests/investigation.test.tsx` | "AC-82: a High order gives one to three suggestions with action, reason and figures, in the AI's order" | unit, integration, UI | T6, T7, T10 | Fixture database; fake client |
| AC-83 | `tests/test_investigation_api.py`, `tests/investigation.test.tsx` | "AC-83: Medium, Low, unknown and not-at-risk orders get 422 ORDER_NOT_HIGH; the panel is not rendered for them" | integration, UI | T7, T10 | Fixture database |
| AC-84 | `tests/investigation.test.tsx` | "AC-84: the result is labelled AI-generated in words" | UI | T10 | Mocked fetch |
| AC-85 | `tests/test_investigation_agent.py`, `tests/test_investigation_lookups.py` | "AC-85: figure values come from the lookups and equal the data as of D; a reason with a digit or an unlooked-up key is dropped" | unit | T3, T6 | Fixture database; fake client |
| AC-86 | `tests/test_investigation_agent.py` | "AC-86: a suggestion with an action outside the five is dropped, the others kept" | unit | T6 | Fake client |
| AC-87 | `tests/test_investigation_api.py` | "AC-87: the imported database is unchanged and only the fake client is called" | integration | T7 | Fixture database file; fake client |
| AC-88 | `tests/investigation.test.tsx` | "AC-88: an undecided suggestion reads Waiting for approval and makes no request" | UI | T10 | Mocked fetch |
| AC-89 | `tests/test_decisions.py`, `tests/investigation.test.tsx` | "AC-89: approve, edit and reject each save decision, time and final text; nothing else changes" | integration, UI | T4, T5, T10 | Temporary decision store |
| AC-90 | `tests/test_decisions.py`, `tests/investigation.test.tsx` | "AC-90: a failed save shows the save error and keeps Waiting for approval" | integration, UI | T4, T10 | Unwritable store path; mocked fetch |
| AC-91 | `tests/test_investigation_api.py`, `tests/investigation.test.tsx` | "AC-91: no key, timeout, refusal, rate limit, API error, invalid output and length give AI suggestions are not available right now" | integration, UI | T8, T10 | Fake clients raising each error |
| AC-92 | `tests/test_investigation_api.py` | "AC-92: with AI failing, the list, summary and reasons are unchanged" | integration | T8 | Fake failing client |
| AC-93 | `tests/test_investigation_lookups.py`, `tests/test_investigation_agent.py`, `tests/investigation.test.tsx` | "AC-93: missing figures are null and read Not available; a suggestion citing one is dropped" | unit, UI | T3, T6, T10 | Fixture seller under 20 orders, route under 30 deliveries |
| AC-94 | `tests/test_investigation_lookups.py`, `tests/investigation.test.tsx` | "AC-94: a seller with no past reviews reads No past reviews, not 0" | unit, UI | T3, T10 | Fixture seller without reviews |
| AC-95 | `tests/test_investigation_agent.py` | "AC-95: 6 lookups, 7 calls or 30 s without an answer give no_suggestion" | unit | T6 | Fake looping client; fake clock |
| AC-96 | `tests/test_investigation_api.py` | "AC-96: an investigation works without the review index and never calls review evidence" | integration | T7 | No `REVIEW_INDEX_PATH` file |
| AC-97 | `tests/test_investigation_agent.py` | "AC-97: an instruction inside a lookup value is not followed; checks and figures unchanged" | unit | T6 | Fixture state value with instruction text; fake client |
| AC-98 | `tests/test_decisions.py` | "AC-98: a second decision on a suggestion is refused and the first stays" | integration | T4, T5 | Temporary decision store |
| AC-99 | all existing suites | Unchanged OV-01–OV-04, DR-04, OV-13, DR-06 tests; full suite with and without a key | regression | T8, T12 | — |
| BR77, BR91 | `tests/test_investigation_api.py` | "BR91: the at-risk list is identical before and after an investigation and a decision" | integration | T8 | Fixture database |
| BR82–BR85 data out | `tests/test_investigation_agent.py` | "§6.6: the request payload holds only the listed fields; no IDs, category names or reason sentences" | unit | T6 | Recording fake client |
| §9 store access | `tests/test_investigation_api.py` | "§9: agent.py and service.py never import decisions" | unit | T8 | — |

**Regression:** the existing 380 API and 177 web tests, unchanged, run in T5, T8, T10 and T12; the AC-51 test (`tests/test_risk_reasons.py`) runs in T2.

## 10. Environment and commands

| Purpose | Command | Run from |
|---|---|---|
| Install | N/A — no new dependency; `npm install` and the existing venv | repo root, `apps/api` |
| Run | `.venv/Scripts/python.exe -m uvicorn app.main:app --reload --port 8000`; `npm run dev:web` | `apps/api`; repo root |
| Single test | `.venv/Scripts/python.exe -m pytest -q tests/<file>.py`; `npm run test:web -- <name>` | `apps/api`; repo root |
| Full tests | `.venv/Scripts/python.exe -m pytest -q`; `npm run test:web` | `apps/api`; repo root |
| Lint | N/A — no linter | — |
| Typecheck / build | `npm run typecheck`; `npm run build:web` | repo root |
| Reset data | Delete `data/decisions.db` to clear decisions (a person's step); the imported data is never reset by this story | repo root |

## 11. Rollout and rollback

| Aspect | Approach |
|---|---|
| Branch/PR strategy | One branch, `feature/DR-07-investigate-suggest-action`, from `origin/develop` after PR #64 merges; one PR into `develop`, opened by a person |
| Feature flag | None: without `OPENAI_API_KEY` the panel shows the unavailable message |
| Data migration order | The decision store is created and migrated on the first decision; no migration touches `data/olist.db` |
| Rollback steps | Revert the PR; `data/decisions.db` can stay or be deleted; nothing else holds DR-07 data |
| Local data reset impact | Deleting `data/decisions.db` loses saved decisions only; `npm run data:import` does not touch it |

## 12. Delivery risks

| Risk | Likelihood | Impact | Mitigation / early warning |
|---|---|---|---|
| PR #64 not merged when the plan is approved | Medium | Medium | T1 stops and reports; no work on a branch without DR-06 (§21 OQ-01) |
| A fake client does not match the real tool-call shape | Medium | Medium | Fakes built on the SDK's own types (`ChatCompletion`, `ChatCompletionMessageToolCall`); the manual real-model run (A5) catches the rest |
| The cache addition changes OV-04 behaviour | Low | High | T2 runs the OV-04, DR-04 and OV-13 tests unchanged; `order_facts` reads the same load |
| Windows file locking on the temporary decision store in tests | Medium | Low | Close connections in `finally`; use `tmp_path` |
| The panel crowds the expanded row | Low | Low | M4 manual look |

## 13. Agent execution guardrails

| Guardrail | Rule |
|---|---|
| Allowed commands | Commands listed in §10; read-only git commands; `git fetch`; creating or switching to the feature branch (constitution.md §4.7.2) |
| Forbidden actions | Staging, committing, pushing or opening a PR (constitution.md §4.7.1); editing a GitHub issue; deleting data; editing files outside §7; any real OpenAI call (A5, §21 OQ-05); writing to `data/olist.db` |
| May add dependencies? | No |
| Commit policy | No commits by the agent; every change stays uncommitted for a person (constitution.md §4.7.1). Files per task are recorded in §17 |
| Retry limit before blocked | 3 failed attempts at the same verification |
| Subagents/parallelism | None; tasks run sequentially |
| Human checkpoints | M1 and M4 ("Pause for human"), and every gate |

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
| 2026-12-29 | T1 | Precondition check (§21 OQ-01, A1): `gh pr view 64` → `OPEN`; `git merge-base --is-ancestor 41853ac origin/develop` → not an ancestor (`origin/develop` at `6438e34`). Stopped before creating the branch; no file changed. | ☐ Pass ☒ Fail (precondition not met) | — |
| 2026-12-29 | T1 | Started from `feature/DR-06-review-evidence` at the user's request (§18 #1). `git switch -c feature/DR-07-investigate-suggest-action`; `git merge-base --is-ancestor 41853ac HEAD` → 0; `git merge-base --is-ancestor origin/develop HEAD` → 0 (`origin/develop` `6438e34`). `decisions_db_path()` added. `pytest -q` → `380 passed in 10.46s` | ☑ Pass | none (uncommitted) |
| 2026-12-29 | T2 | `risks.service.order_facts` (+ `_load_checked`), additions only (`git diff` shows 0 removed lines). `pytest -q tests/test_investigation_lookups.py tests/test_risk_reasons.py tests/test_risk_orders.py` → `93 passed in 3.33s` (AC-51 test included, unchanged) | ☑ Pass | none |
| 2026-12-29 | T3 | `investigations/__init__.py`, `investigations/service.py`: four lookups, `load_subject`, review-count SQL with `?` (§21 OQ-06, OQ-07). Same run as T2: `test_investigation_lookups.py` 20 tests pass, incl. `test_ac93_*`, `test_ac94_*`, reviews after `D`, of the order itself and shared ones | ☑ Pass | none |
| 2026-12-29 | T4 | `migrations/decisions/0001_create_decisions.sql`, `decisions.py` (`migrate`, `save_decision`), `get_decisions_db` (§21 OQ-08, OQ-09). `pytest -q tests/test_decisions.py` → `40 passed in 1.46s` (T4 and T5 tests together) | ☑ Pass | none |
| 2026-12-29 | T5 | `schemas.py`, `agent.py` (pending store only), `router.py` (decisions route), `main.py`. Same `test_decisions.py` run: every §8 decision code with the error shape, FastAPI's own 422, store created on first decision, `olist.db` hash and size unchanged. `pytest -q` → `440 passed in 11.58s` (380 + 60) | ☑ Pass | none |
| 2026-12-29 | M1 pause | Scratch script (session scratchpad, outside the repo) on the clean data (`olist-clean.db`) and on `data/olist.db`: identical output; the clean file's hash unchanged (`2d8c94748cde` before and after). 75 High orders: 0 awaiting approval, 32 with the seller, 43 with the carrier. Review counts re-counted by a separate Python method: same (524 / 4.2 and 38 / 4.4). Printed figures in §16.4. `data/decisions.db` not created by any test | ☑ Evidence recorded; waits for §15 M1 | none |
| 2026-12-29 | M1 sign-off | §15 M1 signed by Devika (2026-12-29), read from the file; work resumed at T6 | — | — |
| 2026-12-29 | T6 | `agent.py`: prompt, four argument-free tools, server-made lookup 1, loop (6 lookups, 7 calls, 30 s, injectable clock, ≤15 s per call, 1 retry, 800 tokens), final-answer check, per-suggestion checks, `action_label`, figures copied from lookups, pending store, log line (§21 OQ-10, OQ-11). `pytest -q tests/test_investigation_agent.py` → `47 passed in 2.33s` | ☑ Pass | none |
| 2026-12-29 | T7 | Investigation route in `router.py` (`ORDER_NOT_HIGH` 422, `AI_SUGGESTIONS_UNAVAILABLE` / `RISK_DATA_UNAVAILABLE` 503). `pytest -q tests/test_investigation_api.py` → `29 passed in 1.83s` (T7 and T8 tests together) | ☑ Pass | none |
| 2026-12-29 | T8 | Fallback tests in the same file. Full suite: `pytest -q` → `516 passed in 18.06s`; with `OPENAI_API_KEY=` (empty: `env -u` is not enough, `config.py` reloads the key from `.env`; checked `openai_api_key() is None`) → `516 passed in 18.45s`; with `OPENAI_API_KEY=sk-dummy-not-real OPENAI_BASE_URL=http://127.0.0.1:9` → `516 passed in 18.45s`. `data/decisions.db` not created | ☑ Pass | none |
| 2026-12-29 | T9 | `api.ts`: types, `startInvestigation`, `saveDecision`, `InvestigationError`, `DecisionError`, shape guards, `formatDecidedAt`. `npm run test:web -- investigation` → `Tests 44 passed (44)` (T9 and T10 tests together) | ☑ Pass | none |
| 2026-12-29 | T10 | `InvestigationPanel.tsx`, `RiskTable.tsx` (+2 lines: import, High-only panel below review evidence), `app.css` (`.investigation*`). `npm run test:web` → `Test Files 9 passed (9)`, `Tests 221 passed (221)` (177 + 44); `npm run typecheck` → exit 0; `npm run build:web` → `index-bqI9FC5X.js 255.85 kB`, `✓ built in 459ms`. The test file uses plain assertions: the project has no jest-dom matchers | ☑ Pass | none |
| 2026-12-29 | M4 pause | The API (agent-started task) restarted with `OPENAI_API_KEY=` and `DECISIONS_DB_PATH` in the session scratchpad, so no real OpenAI call can happen (§21 OQ-05); Vite left running (port 5174, picks up changes). `curl` on the running API: High order `5dbd736e…` → 503 `AI_SUGGESTIONS_UNAVAILABLE` "AI suggestions are not available right now"; first Medium order → 422 `ORDER_NOT_HIGH`; `/api/risks/orders` 200, `/api/risks/summary` 200 (672 at risk, 75 High); through the Vite proxy → 422. The look in the browser is the person's step (§15 M4) | ☑ Evidence recorded; waits for §15 M4 | none |
| 2026-12-29 | M4 sign-off | §15 M4 signed by Devika (2026-12-29), read from the file; work resumed at T11 | — | — |
| 2026-12-29 | T11 | `CLAUDE.md`: the investigation and decisions endpoints, the decision store, `DECISIONS_DB_PATH`, the migrations folder; "`migrations` … empty" note corrected (§18 #9). Reviewed against §17 | ☑ Pass | none |
| 2026-12-29 | T12 | Quality gates (before review fixes): API `516 passed` with the key and with `OPENAI_API_KEY=`; web `221 passed`; typecheck 0; build ok. Intent cases 3–12 by tests; cases 1, 2, 7, 8 run on the clean data with a fake client (scratchpad `t12_cases.py`): figures equal the data, "No past reviews", "Not available" (§16.3) | ☑ Pass | none |
| 2026-12-29 | T13 | Diff read (`git diff` + untracked): no debug code, no secrets, every SQL parameterised, no unrelated change. `code-review`: 7 findings; #1, #2, #4, #6 fixed in the diff with new tests (§18 #8), #3 and #5 to spec §13 OQ-13, #7 to intent §14 OQ-18 (§18.1). `security-review` (run inline, no sub-agents): no finding at confidence 8 or above. Re-run after fixes: API `521 passed in 16.09s`, with `OPENAI_API_KEY=` `521 passed in 15.89s`; web `Tests 221 passed (221)`; typecheck exit 0; build `index-CACYHIIl.js 255.86 kB`, `✓ built in 257ms` | ☑ Pass | none |

## 15. Milestone sign-offs

| Milestone | Exit criteria met | Evidence | Signed off by | Date |
|---|---|---|---|---|
| M1 | ☑ | §14 T1–T5 (API 440 passed); §16.4 figures checked against /risks/orders for orders 5dbd736e… and 3bd82048… | Devika | 2026-12-29 |
| M2 | ☐ | | | |
| M3 | ☐ | | | |
| M4 | ☑ | §14 T9–T10 (web 221 passed); running app checked without a key: Investigate on High orders only, unavailable message shown, list unchanged | Devika | 2026-12-29 |
| M5 | ☐ | | | |

## 16. Verification evidence

### 16.1 Acceptance criteria results

| AC | Test (from §9) | Result | Evidence |
|---|---|---|---|
| AC-82 | §9 | ☑ Pass | `test_investigation_agent.py`, `test_investigation_api.py`, `investigation.test.tsx` |
| AC-83 | §9 | ☑ Pass | `test_investigation_api.py` (Medium, Low, unknown, not at risk → 422), `investigation.test.tsx` |
| AC-84 | §9 | ☑ Pass | `investigation.test.tsx`, `test_investigation_api.py` |
| AC-85 | §9 | ☑ Pass | `test_investigation_agent.py`, `test_investigation_lookups.py` (figures as of `D`; exact rounding) |
| AC-86 | §9 | ☑ Pass | `test_investigation_agent.py` |
| AC-87 | §9 | ☑ Pass | `test_investigation_api.py` (`olist.db` hash unchanged; store not opened) |
| AC-88 | §9 | ☑ Pass | `investigation.test.tsx` |
| AC-89 | §9 | ☑ Pass | `test_decisions.py`, `investigation.test.tsx` |
| AC-90 | §9 | ☑ Pass | `test_decisions.py`, `investigation.test.tsx` |
| AC-91 | §9 | ☑ Pass | `test_investigation_agent.py`, `test_investigation_api.py`, `investigation.test.tsx`; M4 running app |
| AC-92 | §9 | ☑ Pass | `test_investigation_api.py`, `investigation.test.tsx`; M4 running app |
| AC-93 | §9 | ☑ Pass | `test_investigation_lookups.py`, `test_investigation_agent.py`, `investigation.test.tsx` |
| AC-94 | §9 | ☑ Pass | `test_investigation_lookups.py`, `investigation.test.tsx` |
| AC-95 | §9 | ☑ Pass | `test_investigation_agent.py` (6 lookups, 7 calls, 30 s with a fake clock), `investigation.test.tsx` |
| AC-96 | §9 | ☑ Pass | `test_investigation_api.py` (no DR-06 call) |
| AC-97 | §9 | ☑ Pass | `test_investigation_agent.py` (instruction inside a lookup value ignored) |
| AC-98 | §9 | ☑ Pass | `test_decisions.py` |
| AC-99 | §9 | ☑ Pass | `test_investigation_api.py` |

All in the T13 re-run: API 521 passed, web 221 passed.

### 16.2 Final quality gates

| Check | Command | Before (§4) | After | Regression? |
|---|---|---|---|---|
| Lint | N/A | N/A | Skipped: no linter in the project | No |
| API tests | `.venv/Scripts/python.exe -m pytest -q` (uv missing) | 380 passed | `521 passed in 16.09s`; with `OPENAI_API_KEY=` `521 passed in 15.89s` | No |
| Web tests | `npm run test:web` | 177 passed | `Test Files 9 passed (9)`, `Tests 221 passed (221)` | No |
| Typecheck | `npm run typecheck` | exit 0 | exit 0 | No |
| Build | `npm run build:web` | built | `index-CACYHIIl.js 255.86 kB`, `✓ built in 257ms` | No |
| Manual check of the running app | §10 Run | N/A | M4, without a key (§14, §15 M4 signed) | No |

### 16.3 Intent test evaluation cases

| Case (intent §13) | Ideal output | Actual output | Result |
|---|---|---|---|
| 1, 2 | First suggestion fits the stage; figures from the data | Plumbing only, on the clean data with a fake client: figures equal the data, the right lookups made. The real AI's choice is not checked: needs a real OpenAI run (§21 OQ-05, intent OQ-11) | ☐ Pass ☐ Fail (pending OQ-05) |
| 3–6 | intent §13 | Tests (§16.1 AC-83, AC-86, AC-85, AC-91/92) | ☑ Pass |
| 7 | "No past reviews" | Clean data, fake client: "No past reviews", no score 0 | ☑ Pass |
| 8 | "Not available"; no reason uses it | Clean data, fake client: "Not available"; a suggestion citing it dropped | ☑ Pass |
| 9–12 | intent §13 | Tests (§16.1 AC-95, AC-87/89, AC-90, AC-98) | ☑ Pass |
| 13 | 20 orders checked by the quality reviewer | Not run: manual, real OpenAI, needs §21 OQ-05 and intent OQ-11 | ☐ Pass ☐ Fail (pending) |

### 16.4 M1 scratch run (for the §15 M1 sign-off)

Compare each line with the order's row and expanded row on `/risks/orders` (filter Level = High). Order IDs are the ones the list shows.

| | High order #1 in the list (with the seller) | High order #10 in the list (with the carrier) |
|---|---|---|
| Order | `5dbd736e8af7fa0c1c7528c53b2d2f5c` | `3bd820484fb08cbd09f9d3f378fae1a4` |
| List row | High, score 8, 3 days left, promised 2018-07-03, SP → SP, RK1 RK2 RK4 | High, score 6, 17 days left, promised 2018-07-17, SP → BA, RK3 RK7 RK8 |
| Risk level / score | High / 8 | High / 6 |
| Stage | With seller | With carrier |
| Matched rules | Not enough travel time (High), Handover deadline missed (High), Promised date near (Medium) | Stuck in transit (High), Long distance (Medium), Slow category or heavy item (Low) |
| Purchase / promised date | 2018-06-17 / 2018-07-03 | 2018-06-01 / 2018-07-17 |
| Days left / since purchase / to payment approval | 3 / 13 / 0 | 17 / 29 / 0 |
| Days in transit | Not available | 26 |
| Days past the handover deadline | 9 | Not available |
| Customer / seller state | SP / SP | BA / SP |
| Seller's orders handed over / late / late share (180 days) | 309 / 16 / 5% | 44 / 1 / 2% |
| Route deliveries / usual days in transit / late share | 25869 / 5.0 / 4% | 1941 / 17.2 / 14% |
| Late deliveries overall | 7% | 7% |
| Past reviews of this seller / average score | 524 / 4.2 | 38 / 4.4 |

## 17. Files actually changed

| File | Change | In §7? | Deviation (§18 #) |
|---|---|---|---|
| `apps/api/app/core/config.py` | modified (addition): `decisions_db_path()` (T1) | Yes | — |
| `apps/api/app/modules/risks/service.py` | modified (addition): `_load_checked`, `order_facts` (T2); no line removed | Yes | — |
| `apps/api/app/modules/investigations/__init__.py` | new, empty (T3) | Yes | — |
| `apps/api/app/modules/investigations/service.py` | new (T3) | Yes | 2, 3 |
| `apps/api/tests/test_investigation_lookups.py` | new (T2, T3) | Yes | — |
| `apps/api/migrations/decisions/0001_create_decisions.sql` | new (T4) | Yes | — |
| `apps/api/app/modules/investigations/decisions.py` | new (T4) | Yes | 4, 5 |
| `apps/api/app/db/session.py` | modified (addition): `get_decisions_db` (T4) | Yes | — |
| `apps/api/app/modules/investigations/schemas.py` | new (T5) | Yes | — |
| `apps/api/app/modules/investigations/agent.py` | new (T5): `PendingSuggestion`, `new_id`, `Pending`, `PENDING` | Yes | 5 |
| `apps/api/app/modules/investigations/router.py` | new (T5): decisions route | Yes | — |
| `apps/api/app/main.py` | modified (addition): investigations router under `/api` (T5) | Yes | — |
| `apps/api/tests/test_decisions.py` | new (T4, T5) | Yes | — |
| `apps/api/app/modules/investigations/agent.py` | modified (T6): the agent loop, checks, prompt, tools, log line | Yes | 6, 7 |
| `apps/api/tests/test_investigation_agent.py` | new (T6) | Yes | — |
| `apps/api/app/modules/investigations/router.py` | modified (T7): investigation route | Yes | — |
| `apps/api/tests/test_investigation_api.py` | new (T7, T8) | Yes | — |
| `apps/web/src/features/risks/api.ts` | modified (addition, T9) | Yes | — |
| `apps/web/src/features/risks/InvestigationPanel.tsx` | new (T10) | Yes | — |
| `apps/web/src/features/risks/RiskTable.tsx` | modified (addition, T10): 2 lines added, none removed | Yes | — |
| `apps/web/src/styles/app.css` | modified (addition, T10) | Yes | — |
| `apps/web/tests/investigation.test.tsx` | new (T9, T10) | Yes | — |
| `CLAUDE.md` | modified (T11): endpoints, decision store, `DECISIONS_DB_PATH`, migrations | Yes | 9 |
| `apps/api/app/modules/investigations/service.py` | modified (T13): exact rounding (`_exact`) | Yes | 8 |
| `apps/api/app/modules/investigations/agent.py` | modified (T13): per-call timeout `min(15, left/2)` | Yes | 8 |
| `apps/api/app/modules/investigations/decisions.py` | modified (T13): `BEGIN IMMEDIATE` migrations, `;` statement split | Yes | 8 |
| `apps/web/src/features/risks/InvestigationPanel.tsx` | modified (T13): `maxLength={500}` | Yes | 8 |
| `apps/api/tests/test_investigation_lookups.py`, `test_decisions.py`, `test_investigation_agent.py`, `apps/web/tests/investigation.test.tsx` | modified (T13): tests for the fixes; the T6 timeout test corrected | Yes | 8 |
| `tasks/work/OV-04/DR-07/spec.md`, `intent.md` | tracking only: spec OQ-13, intent OQ-18, delivery change-log rows | Yes | — |
| `tasks/work/OV-04/DR-07/plan.md` | evidence, questions, change log | Yes | — |

## 18. Deviations

| # | Date | Deviation | Type | Reason | Approved by |
|---|---|---|---|---|---|
| 1 | 2026-12-29 | T1 and A1: the branch `feature/DR-07-investigate-suggest-action` is created from `feature/DR-06-review-evidence` (`41853ac`, which contains `origin/develop` `6438e34`), not from `origin/develop` after PR #64 merges (§21 OQ-01). This is also an exception to constitution.md §4.7.2 ("from `develop`"), recorded per §4.6.2: **rule** §4.7.2; **reason** PR #64 (DR-06) is still open and the panel sits below DR-06's `ReviewEvidence`; **approved by** Devika, in this run's instruction (`/supply-chain 59 start T1 from feature/DR-06-review-evidence`); **date** 2026-12-29; **ends** when PR #64 is merged into `develop`, after which a person merges or rebases this branch onto `develop` before opening its PR. Until then the DR-07 branch carries DR-06's commit `41853ac`, and its PR must not be merged before PR #64. | Base branch | PR #64 open; the user asked to start now | Devika (2026-12-29, run instruction) |
| 2 | 2026-12-29 | Figure labels not given by the spec (§21 OQ-06) | Assumption | Spec §6.1 lists four labels | Pending (technical reviewer) |
| 3 | 2026-12-29 | Reviews without a numeric score are not counted (§21 OQ-07) | Assumption | Count and average agree | Pending (technical reviewer) |
| 4 | 2026-12-29 | A second decision is answered `DECISION_ALREADY_MADE` from the store when the pending suggestion is gone (§21 OQ-08) | Assumption | Spec §7 step 6 removes the suggestion after a save | Pending (technical reviewer) |
| 5 | 2026-12-29 | `save_decision` takes the request's fields and the pending store as arguments (§21 OQ-09) | Assumption | Keeps §9's one-way imports | Pending (technical reviewer) |
| 6 | 2026-12-29 | Suggestion and figure counts checked on the server, not in the schema (§21 OQ-10) | Assumption | Strict schemas and item limits | Pending (technical reviewer) |
| 7 | 2026-12-29 | Lookup 1 sent as a server-made tool call and its tool message (§21 OQ-11) | Assumption | Spec §6.6 | Pending (technical reviewer) |
| 8 | 2026-12-29 | T13 review fixes (§18.1 #1, #2, #4, #6): exact rounding of shares and averages; per-call timeout `min(15 s, half the time left)` with 1 retry, so a call and its retry fit the 30 s; migrations under `BEGIN IMMEDIATE` with the version re-read; `maxLength=500` on the edit box. The T6 test of the per-call timeouts is updated to the corrected values (it asserted the faulty ones); new tests added for each fix | Review fix | Code review findings | Pending (technical reviewer) |
| 9 | 2026-12-29 | T11: `CLAUDE.md`'s "`migrations` … empty" note corrected, since this story adds the first migration | Docs | Accuracy | Pending (technical reviewer) |

### 18.1 Review findings

| # | Source | Finding | Sent back to | Resolution |
|---|---|---|---|---|
| 1 | code-review | Shares and averages rounded from binary floats (e.g. 0.175 → "17%") | Diff | Fixed: exact rounding through `Fraction`; tests `_share(0.175) == "18%"`, 17 of 40 → 43% |
| 2 | code-review | A 15 s call plus its retry could run past the 30 s limit | Diff | Fixed: per-call timeout `min(15 s, half the time left)`, 1 retry; T6 test corrected |
| 3 | code-review | A saved decision whose response is lost gets `DECISION_ALREADY_MADE` on retry, shown as the save error | Spec | Escalated: spec §13 OQ-13 (a), `assumed`, keep the §8 contract; no code change |
| 4 | code-review | Two processes migrating at once could both run a file | Diff | Fixed: `BEGIN IMMEDIATE` and version re-read; 8-thread test |
| 5 | code-review | "Investigate" stays enabled after a result and replaces it | Spec | No change, per spec §6.2; noted in spec §13 OQ-13 (b) |
| 6 | code-review | The edit box accepts more than 500 characters, refused only by the server | Diff | Fixed: `maxLength={500}`; test added |
| 7 | code-review | Collapsing a row clears its suggestions and decisions from the screen | Intent | Escalated: intent §14 OQ-18, `assumed`, out of scope (O6); no code change |
| — | security-review | Run inline (no sub-agents, per project rule); no finding at confidence 8 or above | — | — |

## 19. Documentation impact

- [x] CLAUDE.md: the two endpoints, the decision store, `DECISIONS_DB_PATH`
- [ ] docs/architecture.md: N/A — a proposed revision under review; not changed by stories
- [ ] docs/domain.md: N/A — as above
- [x] Intent change log (intent §16): delivery entry (v0.5)
- [x] Spec change log (spec §15): delivery entry (v0.4)

## 20. Session handoff

| Field | Value |
|---|---|
| Last completed task | T13; plan `in-review` |
| Next task | None: Gate 4 (release) is a person's step |
| Working tree state | On `feature/DR-07-investigate-suggest-action` (from `feature/DR-06-review-evidence`, §18 #1); all changes uncommitted, nothing staged; `pr: null` |
| Failing checks | None: API 521 passed (with and without a key); web 221 passed; typecheck 0; build ok; lint skipped (none) |
| Notes | Merge `develop` in after PR #64 (DR-06) lands, and do not merge this branch's PR before it (§18 #1). The API is still running without an OpenAI key and with a scratchpad decision store (from M4); restart it normally with `npm run dev:api`. No real OpenAI call has been made; intent cases 1, 2 and 13 wait for §21 OQ-05 and intent OQ-11. Assumptions OQ-06 to OQ-11, spec OQ-13 and intent OQ-18 wait for their owners. |

---

## GATE 4 — Release approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status done. -->

**Approver checklist**

- [x] Every task in §8 is ticked, with evidence in §14 and §16.
- [ ] All acceptance criteria (§16.1) and intent evaluation cases (§16.3) pass.
- [x] Lint, tests and build are green, with no regression from §4: no CI; local run in §16.2 (API 521, web 221, typecheck 0, build ok; lint skipped, none in the project)
- [x] Files changed match §7, or every deviation in §18 is approved (§17).
- [x] Documentation is updated (§19).
- [ ] Code review is complete: <PR link>

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-29 | v0.9. Released with intent cases 1, 2, 13 pending (plan OQ-05, intent OQ-11 open); deviations §18 #2–#9 accepted; PR to follow after PR #64 (DR-06) merges |

On approval the human sets status: `done` here, on the linked spec and on the linked intent.

---

# Part D — Tracking

## 21. Blockers and open questions

Columns follow constitution.md §5. The owner is the technical reviewer unless stated.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | Which base does the branch start from, while DR-06 (PR #64) is not yet in `develop`? | The panel goes below DR-06's `ReviewEvidence` (spec §6.2); a branch without it would conflict. | non-blocking: T1 checks it and stops if not met | Agent / 2026-12-29 | Technical reviewer | answered | Overridden for the base by Devika (2026-12-29, run instruction `/supply-chain 59 start T1 from feature/DR-06-review-evidence`): start now, from `feature/DR-06-review-evidence`; see §18 #1 (A1 no longer holds for the base). Assumption accepted at Gate 3 by Devika (2026-12-29). Assumed by agent: start only after PR #64 is merged; branch from the up-to-date `origin/develop`, never from the stale local `develop` (2026-12-29). Relied on by: A1, T1, §11, §12. |
| OQ-02 | How do tests isolate the decision store and the AI? | No test may touch `data/` or call OpenAI (constitution.md §3.4.5). | non-blocking: test set-up | Agent / 2026-12-29 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-29). Assumed by agent: `monkeypatch.setenv("DECISIONS_DB_PATH", tmp_path / "decisions.db")` and a fake client passed to `investigate`, or `get_llm` overridden in route tests, as DR-06 did (2026-12-29). Relied on by: A2, §9. |
| OQ-03 | How is the 30-second limit tested? | AC-95 without slow tests. | non-blocking: test technique | Agent / 2026-12-29 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-29). Assumed by agent: `investigate` takes an optional `clock` (default `time.monotonic`); tests advance a fake clock (2026-12-29). Relied on by: A3, T6. |
| OQ-04 | What evidences "no message has been sent" (AC-87)? | AC-87. | non-blocking: test evidence | Agent / 2026-12-29 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-29). Assumed by agent: as A4 (2026-12-29). Relied on by: A4, T7. |
| OQ-05 | May the manual quality run (intent cases 1, 2, 13; spec §6.5 Quality) call the real OpenAI API? | It costs money and sends the §6.6 fields of real orders. | non-blocking: the tests use the fake client; the manual run is before release | Agent / 2026-12-29 | Product owner | open | — (also needs intent OQ-11, the quality reviewer) |
| OQ-06 | Which labels do the figures have? Spec §6.1 gives four (`order.days_in_transit`, `route.average_transit_days`, `seller.late_handover_share`, `reviews.past_reviews`). | The panel shows them (S3, BR80). | non-blocking: wording only, set by the server in one place | Agent / 2026-12-29 | Technical reviewer | assumed | Assumed by agent: the spec's four, and for the rest short plain names in `investigations/service.py` ("Risk level", "Stage", "Matched rules", "Days left", "Days past the handover deadline", "Seller's orders handed over (180 days)", "Late deliveries on this route", "Average review score of this seller", …); stage names as OV-02's ("Awaiting approval", "With seller", "With carrier") (2026-12-29). Relied on by: T3. |
| OQ-07 | Does a past review without a numeric score count in `reviews.past_reviews`? | AC-94; the count and the average must agree. | non-blocking: a rare data case | Agent / 2026-12-29 | Technical reviewer | assumed | Assumed by agent: no; only reviews with a numeric score are counted, as DR-06 skips them (`risks.service._review_rows`), so the count is the number the average is taken over (2026-12-29). Relied on by: T3. |
| OQ-08 | A decided suggestion is removed from memory (spec §7 step 6), so a second decision would find no pending suggestion. Which code does it get? | AC-98, spec §8 (`DECISION_ALREADY_MADE`, "second decision"). | non-blocking: both codes are in the contract and both refuse | Agent / 2026-12-29 | Technical reviewer | assumed | Assumed by agent: when no pending suggestion matches, `save_decision` looks in the decision store (parameterised `SELECT`) for that suggestion and order; found → `DECISION_ALREADY_MADE`, else `SUGGESTION_NOT_FOUND`. Two decisions at the same time still meet the `UNIQUE` constraint → `DECISION_ALREADY_MADE` (2026-12-29). Relied on by: T4, T5. |
| OQ-09 | Spec §7 step 6 names `save_decision(conn, order_id, request)` and §9 says the agent never imports `decisions`. Where does `save_decision` get the pending suggestion from? | §9 store access. | non-blocking: a signature detail | Agent / 2026-12-29 | Technical reviewer | assumed | Assumed by agent: `save_decision(conn, order_id, suggestion_id, decision, final_text, pending)` takes the request's three fields and the pending-suggestion store as arguments; `PendingSuggestion` lives in `agent.py`; the router passes `agent.PENDING`; `decisions.py` imports neither the agent nor `llm`, and the agent never imports `decisions` (2026-12-29). Relied on by: T4, T5. |
| OQ-10 | Spec §6.5 sets 1–3 suggestions and 1–6 figure keys in the "strict JSON schema". Where is each count enforced, and what does a breach give? | AC-86, AC-91; strict schemas may not accept item limits. | non-blocking: both outcomes are in the spec | Agent / 2026-12-29 | Technical reviewer | assumed | Assumed by agent: the schema sent to the model fixes the shape only (`suggestions` of `action`, `reason`, `figures`; no item limits, no enum); the server checks the counts: 0 or more than 3 suggestions is an invalid final answer (503 `AI_SUGGESTIONS_UNAVAILABLE`, spec §13 OQ-06), and a suggestion with 0 or more than 6 figure keys is dropped like any other failed suggestion (2026-12-29). Relied on by: T6. |
| OQ-11 | How is lookup 1, made by the server, given to the model "as JSON in tool messages" (spec §6.6, §7 step 3)? | §6.6 data sent. | non-blocking: message layout only | Agent / 2026-12-29 | Technical reviewer | assumed | Assumed by agent: as an assistant message with one `get_order_risk` tool call made by the server (id `lookup_1`, no arguments) followed by its tool message, so that every lookup result reaches the model the same way (2026-12-29). Relied on by: T6. |

## 22. References

| Reference | Used for |
|---|---|
| [intent.md](intent.md) v0.5 | ACs, rules, messages, evaluation cases |
| [spec.md](spec.md) v0.4 | Every contract |
| constitution.md §3.4, §4.4–§4.8 | AI rules, completion checks, reviews, git limits, completed stories |
| CLAUDE.md | Commands; uv missing, venv used |
| tasks/work/OV-04/DR-06/plan.md | Fake-client and two-key test pattern |
| `apps/api/tests/test_risk_reasons.py:285` | AC-51 |

## 23. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-29 | 0.1 | → draft | Agent | Created from spec DR-07 v0.3 (approved at v0.1, Gate 2 Devika 2026-12-29). Pre-flight baseline run (§4): API 380 passed, web 177 passed, typecheck 0, build ok. |
| 2026-12-29 | 0.1 | draft → plan-review | Agent | 13 tasks in 5 milestones (M1 and M4 pause for a person). 5 questions: 4 `assumed` (OQ-01 to OQ-04) and 1 `open`, non-blocking (OQ-05, real OpenAI run). No open blocking question. Waits at Gate 3; `plan_approver` and `release_approver` blank. |
| 2026-12-29 | 0.2 | plan-review → plan-approved | Agent | Approval recorded from the user's instruction (`/supply-chain 59 approve plan`, confirmed "yes"; skill §2.1): Gate 3 "Approved", Devika, 2026-12-29, v0.1; checklist ticked; §3 A1–A5 confirmed; `plan_approver` Devika; `release_approver` left blank (Gate 4). Assumptions OQ-01 to OQ-04 accepted at Gate 3. OQ-05 stays open (non-blocking, before release). |
| 2026-12-29 | 0.3 | plan-approved (no change) | Agent | T1 precondition not met: PR #64 (DR-06) is open and `41853ac` is not in `origin/develop` (§21 OQ-01, A1). Stopped before creating the branch; no code changed; status not moved to `in-progress`. |
| 2026-12-29 | 0.4 | plan-approved → in-progress | Agent | Started at the user's request (`/supply-chain 59 start T1 from feature/DR-06-review-evidence`): branch `feature/DR-07-investigate-suggest-action` created from `feature/DR-06-review-evidence`, not from `origin/develop` after PR #64 (§21 OQ-01 overridden by the plan approver for the base only); recorded as §18 #1 with the constitution.md §4.7.2 exception (§4.6.2 fields). |
| 2026-12-29 | 0.5 | in-progress (no change) | Agent | Assumptions raised during T3–T5: OQ-06 (figure labels), OQ-07 (reviews without a score), OQ-08 (second decision → `DECISION_ALREADY_MADE`), OQ-09 (`save_decision` arguments); §18 #2–#5. None is a constitution.md §5.3 case. |
| 2026-12-29 | 0.6 | in-progress (no change) | Agent | T1–T5 done and verified (§14): API 440 passed. M1 pause: scratch run recorded (§16.4), §17 and §20 filled; waits for a person's §15 M1 sign-off before T6. |
| 2026-12-29 | 0.7 | in-progress (no change) | Agent | §15 M1 signed by Devika (2026-12-29). Assumptions OQ-10 (counts checked on the server) and OQ-11 (lookup 1 as a server-made tool call); §18 #6–#7. |
| 2026-12-29 | 0.8 | in-progress (no change) | Agent | T6–T10 done and verified (§14): API 516 passed in all three key set-ups, web 221 passed, typecheck 0, build ok. M4 pause: running-app evidence recorded without an OpenAI key; waits for a person's §15 M4 sign-off before T11. |
| 2026-12-29 | 0.9 | in-progress → in-review | Agent | §15 M4 signed by Devika. T11–T13 done (§14): docs, gates, evaluation cases, diff read, code-review (7 findings: 4 fixed in the diff, §18 #8; 2 to the spec as OQ-13; 1 to the intent as OQ-18) and security-review (no findings). Re-run: API 521 passed (with and without a key), web 221, typecheck 0, build ok. §16, §17, §18.1, §19, §20 filled; `pr: null`. Waits at Gate 4. |
| 2026-12-29 | 0.10 | in-review → done | Devika (logged by Agent) | Gate 4 (release) recorded by Devika in plan.md (2026-12-29, Approved, v0.9) and status set to `done` by Devika; this row only logs that record (skill §3.4). Open at release: plan OQ-05, intent OQ-11; intent cases 1, 2, 13 pending. |
