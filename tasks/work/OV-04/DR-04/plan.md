---
plan_id: DR-04
title: State the reason for the risk
intent: tasks/work/OV-04/DR-04/intent.md
spec: tasks/work/OV-04/DR-04/spec.md
status: done
version: 0.4
author: Agent
plan_approver: Devika
release_approver: Devika
created: 2026-12-29
last_updated: 2026-12-29
issue: 56
parent: OV-04 (#4)
depends_on: ["OV-04 (#55)"]
branch: feature/DR-04-56-risk-reasons
pr: null
current_task: null
---

# State the reason for the risk — Implementation Plan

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
| Intent | `tasks/work/OV-04/DR-04/intent.md` | v0.4 (Gate 1 on v0.1) | 2026-12-29 | Devika |
| Spec | `tasks/work/OV-04/DR-04/spec.md` | v0.3 (Gate 2 on v0.2) | 2026-12-29 | Devika |

Linked, completed: OV-04 (#55) intent v0.6, spec v0.5, plan v0.9 (`done`, Gate 4 Shruthy).

**Project docs read**

- [x] constitution.md (v0.5)
- [x] CLAUDE.md
- [x] docs/architecture.md
- [x] docs/domain.md
- [x] tasks/work/OV-04/OV-04/{intent,spec,plan}.md

## 2. Codebase reconnaissance

| Area | Finding (file:line) | Impact on plan |
|---|---|---|
| Where reasons attach | `score()` builds each `AtRiskOrder` with `rules=rules` (`apps/api/app/modules/risks/service.py:541`, `:569`); the rule results and `facts` are both in scope there | T4 adds one keyword argument there; nothing else in `service.py` changes |
| Response model | `AtRiskOrder` ends with `rules: list[RuleResult]` (`apps/api/app/modules/risks/schemas.py:27`, `:37`) | T2 adds `Reason` and `reasons: list[Reason] = []` after it |
| Rule helpers to reuse | `days_left` (`service.py:365`), `_route` (`:369`), `_at_least` (`:348`), thresholds (`:36`–`:49`), `RULES` severities (`:51`); RK8 stops at the first matching item (`:461`) | `reasons.py` imports these from `service` so sentences use the rule's own inputs (spec §7); RK8's reason recomputes heavy and slow separately (spec §7.1) |
| Import direction | `service.py` imports only `schemas` (`service.py:17`) | `reasons.py` imports `service`; `service.score()` imports `build_reasons` inside the function, so there is no import cycle at module load (§3 A3) |
| No AI in risks | `grep -rn "llm\|OPENAI" apps/api/app/modules/risks/` finds nothing | AC-51 test asserts it stays so |
| OV-04 API test helpers | `order`, `item`, `rk2_order`, `make_db`, `open_db`, `api`, autouse `fresh_cache` (`apps/api/tests/test_risk_orders.py:23`–`:135`); unit helpers `history`, `facts` (`apps/api/tests/test_risk_rules.py:18`, `:32`) | New test files import them, so OV-04's test files are not edited (§3 A4) |
| OV-04 web tests | Exact 8-column header list (`apps/web/tests/risk-orders.test.tsx:228`), Risks cell checked by its list items only (`:248`), `order()` fixture typed `AtRiskOrder` without `reasons` (`:50`); `tsconfig.json` includes `tests` | Main reason goes in the Risks cell outside the `<ul>`; `reasons` optional in the type (spec OQ-03, OQ-07); OV-04 tests stay unchanged |
| Risks cell | `apps/web/src/features/risks/RiskTable.tsx:60`–`:66` (the `<ul className="risk-table__list">`), row ends at `:77` | T7 adds `RiskReasons` after the `<ul>` and the expanded `<tr>` after `:77` |
| Web types | `rules: RuleResult[]` closes `AtRiskOrder` (`apps/web/src/features/risks/api.ts:27`) | T6 adds `Reason` and `reasons?: Reason[]` |
| Test libraries | `apps/web/package.json` has `@testing-library/react`, no `user-event` | Keyboard test uses the native `<button>` (focus, `aria-expanded`, click); no dependency added (§3 A5) |
| Base branch | `origin/develop` = `211b12d`; OV-04's commit `76afced` is not in it; it is on `origin/feature/OV-04-55-at-risk-orders` | T1 base per §21 OQ-01 |

## 3. Assumptions

| ID | Assumption | Confirmed at Gate 3 |
|---|---|---|
| A1 | The work branch starts from `develop` if OV-04 is merged by T1, else from `feature/OV-04-55-at-risk-orders` (§21 OQ-01). || ☑ |
| A2 | The branch is `feature/DR-04-56-risk-reasons` (ID shared with #30, so the issue number is added; constitution.md §4.7.2). || ☑ |
| A3 | `service.score()` imports `build_reasons` inside the function to avoid an import cycle (§21 OQ-02). || ☑ |
| A4 | New tests live in new files (`apps/api/tests/test_risk_reasons.py`, `apps/web/tests/risk-reasons.test.tsx`) and import OV-04's API test helpers; OV-04's test files are not edited (§21 OQ-03). || ☑ |
| A5 | AC-54 is tested through the native `<button type="button">`: it takes focus, a click (what Enter and Space trigger on a native button) toggles `aria-expanded` and the row; no `user-event` dependency (§21 OQ-04). || ☑ |
| A6 | Intent case 4 (all 672 at-risk orders) is checked by a read-only scratch script on the clean data copy, recorded as manual evidence, not as a repository test (§21 OQ-05). || ☑ |

## 4. Pre-flight baseline

Run 2026-12-29 on the current checkout, before any change. T1 re-runs it on the work branch.

| Check | Command | Result before changes |
|---|---|---|
| Working tree / branch | `git status --short`; `git branch --show-current` | Dirty, no code changes: `?? tasks/work/OV-04/DR-04/` (this story's artifacts). On `feature/OV-04-55-at-risk-orders` at `76afced`. |
| Install | `npm install` | Not re-run: `node_modules` present; the checks below run. |
| Lint | — | N/A: no linter exists (constitution.md §4.4.2). |
| API tests | `.venv/Scripts/python.exe -m pytest -q` (from `apps/api`) | 218 passed, 0 failed (5.10 s) |
| API tests via npm | `npm run test:api` | Not run: `uv` is not installed |
| Web tests | `npm run test:web` | 110 passed, 0 failed (5 files) |
| Typecheck | `npm run typecheck` | Exit 0 |
| Build | `npm run build:web` | Succeeds (`index-XNIEBD0V.js` 238.06 kB) |
| `develop` contents | `git ls-remote origin develop`; `git merge-base --is-ancestor 76afced origin/develop` | `develop` at `211b12d`; OV-04 (`76afced`) not in it |

---

# Part B — Plan

## 5. Approach summary

The server side comes first, because the web only displays what the server sends (BR45). The response model gets its new field with a default, so nothing changes until the reasons are built; the sentence functions are then written and unit-tested on their own against the rule helpers, and only then wired into `score()`, where the endpoint tests and OV-04's tests prove the addition. The web follows: types, then the component and its tests, then a look at the running page with a person. Documentation, the full checks, the data check over all 672 orders, and the reviews close the story.

## 6. Milestones and checkpoints

| Milestone | Tasks | Exit criteria (all green) | Pause for human? |
|---|---|---|---|
| M1 API reasons | T1–T5 | All API tests pass (218 existing unchanged + new); every at-risk order on the clean data has one reason per matched rule | No |
| M2 Web reasons | T6–T8 | All web tests pass (110 existing unchanged + new); typecheck exit 0; the running page shows main reasons and expands by keyboard | Yes: a look at the running page |
| M3 Release-ready | T9–T10 | §16.2 all green; intent §13 cases pass; reviews done | No (Gate 4 follows) |

## 7. Files to change

| File | Change | Purpose | Tasks |
|---|---|---|---|
| `apps/api/app/modules/risks/schemas.py` | modify (addition) | `Reason` model; `reasons: list[Reason] = []` on `AtRiskOrder` | T2 |
| `apps/api/app/modules/risks/reasons.py` | new | Sentence functions RK1–RK9, rounding and plural helpers, `build_reasons` | T3 |
| `apps/api/app/modules/risks/service.py` | modify (addition) | `score()` sets `reasons=` | T4 |
| `apps/api/tests/test_risk_reasons.py` | new | Unit and endpoint tests for the reasons | T3, T4 |
| `apps/web/src/features/risks/api.ts` | modify (addition) | `Reason` type; `reasons?: Reason[]` | T6 |
| `apps/web/src/features/risks/RiskReasons.tsx` | new | `RiskReasons`, `RiskReasonList` | T7 |
| `apps/web/src/features/risks/RiskTable.tsx` | modify (addition) | Main reason and toggle in the Risks cell; expanded row; expanded state | T7 |
| `apps/web/src/styles/app.css` | modify (addition) | Styles for the main reason, toggle and expanded row | T7 |
| `apps/web/tests/risk-reasons.test.tsx` | new | UI tests for the reasons | T7 |
| `CLAUDE.md` | modify (addition) | Note that `GET /api/risks/orders` returns plain-language reasons | T9 |
| `tasks/work/OV-04/DR-04/{intent,spec,plan}.md` | modify | Statuses, change logs, evidence | T1, T9, T10 |

## 8. Task breakdown

| # | Task | Spec/intent refs | Files | Depends on | Verification command + expected result | Done |
|---|---|---|---|---|---|---|
| T1 | Create or switch to the work branch from the base in §21 OQ-01; set `branch:`; re-run the §4 baseline there. | §11; A1, A2 | plan.md | — | `git branch --show-current` → `feature/DR-04-56-risk-reasons`; pytest 218 passed; web 110 passed; typecheck exit 0 || ☑ |
| T2 | Add `Reason` (rule, severity, text, facts) and `reasons: list[Reason] = []` to `AtRiskOrder`. | spec §6.1; BR45, BR46 | `schemas.py` | T1 | `.venv/Scripts/python.exe -m pytest -q` (from `apps/api`) → 218 passed || ☑ |
| T3 | Write `reasons.py`: `_days` plural helper, half-up rounding, the nine sentence functions (spec §7.1) using the rule helpers and thresholds from `service`, and `build_reasons` (matched only, BR40 order). Unit tests. | spec §7, §7.1, §7.2; S1, S2, BR38–BR42; AC-46–AC-49, AC-53 | `reasons.py`, `test_risk_reasons.py` | T2 | `.venv/Scripts/python.exe -m pytest -q tests/test_risk_reasons.py` → all pass || ☑ |
| T4 | In `score()`, pass `reasons=build_reasons(facts, history, rules)`. Endpoint tests. | spec §4, §7; S2, BR38, BR43, BR46; AC-46, AC-48, AC-51, AC-56 | `service.py`, `test_risk_reasons.py` | T3 | `.venv/Scripts/python.exe -m pytest -q` → 218 existing + new, 0 failed || ☑ |
| T5 | Data check: score `D` on the clean copy and compare each at-risk order's `reasons[].rule` set with its matched rules; record counts and sample sentences per rule. Read-only. | intent §13 case 4; AC-48; A6 | — (scratch script) | T4 | 672 orders, 0 mismatches, every order ≥ 1 reason || ☑ |
| T6 | Add `Reason` and `reasons?: Reason[]` to `api.ts`. | spec §6.1, §13 OQ-07 | `api.ts` | T5 | `npm run typecheck` → exit 0; `npm run test:web` → 110 passed || ☑ |
| T7 | Write `RiskReasons.tsx`; wire it into the Risks cell and the expanded row in `RiskTable.tsx`; add styles; UI tests. | spec §6.2, §10; S3–S5, BR42, BR44, BR45; AC-47, AC-50, AC-52, AC-54, AC-55, AC-56 | `RiskReasons.tsx`, `RiskTable.tsx`, `app.css`, `risk-reasons.test.tsx` | T6 | `npm run test:web` → 110 existing + new, 0 failed; `npm run typecheck` → exit 0 || ☑ |
| T8 | Manual check of the running app at `/risks/orders`: main reasons, expand and collapse with Tab and Enter/Space, Not available lines, filters and paging as before. **Pause for human (M2).** | AC-52, AC-54, AC-56 | — | T7 | Observations recorded in §16.2; M2 signed off in §15 by a person || ☑ |
| T9 | Update the project docs listed in §19. | §19 | `CLAUDE.md`, change logs | T8 | Docs reviewed against §17 || ☑ |
| T10 | Run the full quality gates and the intent evaluation cases; read the diff; run `code-review` and `security-review` (data exposure: RK6 figure); fix findings; set `in-review`. | §16; intent §13 | — | T9 | All §16.2 checks green; all intent §13 cases pass; review findings recorded in §18.1 || ☑ |

**T3 detail**

| Field | Value |
|---|---|
| Goal | One pure function per rule returning `Reason(rule, severity, text, facts)` for a matched rule |
| Steps | 1. `_half_up(x)` with `Decimal` ROUND_HALF_UP; weight from whole grams. 2. `_days(n)` → "1 day" / "n days". 3. RK1–RK9 per spec §7.1, each reading the same inputs as its rule. 4. `build_reasons(order, history, rules)`: matched only, sorted by `(-SEVERITY, rule number)`. |
| Done when | `pytest -q tests/test_risk_reasons.py` passes, including AC-53's four cases and the 10,050 g edge |
| Rollback | Delete `reasons.py` and its tests |

**T7 detail**

| Field | Value |
|---|---|
| Goal | Main reason and toggle per row; expanded full-width row |
| Steps | 1. `RiskReasons({ order, expanded, onToggle, listId })`: renders nothing without reasons; else `<p>` with `reasons[0].text` and `<button type="button" aria-expanded aria-controls>`. 2. `RiskReasonList({ order, id })`: `<ol aria-label="All reasons">` and the Not available list. 3. `RiskTable`: `Set` of expanded IDs reset when `orders` changes; render `<tr className="risk-table__reasons"><td colSpan={8} id=…>` after an expanded row. 4. CSS. |
| Done when | `npm run test:web` and `npm run typecheck` pass; OV-04's tests unchanged |
| Rollback | `git restore` `RiskTable.tsx`, `app.css`; delete the new files |

## 9. Test plan

Acceptance-to-evidence map. Every intent AC, business rule, error case and invalid action has evidence. API tests in `apps/api/tests/test_risk_reasons.py` (unit tests build `OrderFacts`/`History` directly; endpoint tests use temporary SQLite files); web tests in `apps/web/tests/risk-reasons.test.tsx` stub `fetch`.

| AC/rule | Test file | Test name | Level | Task | Fixtures |
|---|---|---|---|---|---|
| AC-46, BR39 | `test_risk_reasons.py` | "AC-46: RK2 four days past the handover deadline reads 'Seller is 4 days past the handover deadline.'" | unit | T3 | limit day `D` − 4, not handed over |
| AC-46 | `test_risk_reasons.py` | "AC-46: the endpoint returns that reason for such an order" | integration | T4 | `rk2_order` with limit `D` − 4 |
| AC-46, AC-52 | `risk-reasons.test.tsx` | "AC-46, AC-52: the row shows reasons[0].text as its main reason" | UI | T7 | stubbed response |
| AC-47, BR40 | `test_risk_reasons.py` | "AC-47: reasons sort High, Medium, Low, then by rule number (RK2, RK3, RK7, RK8)" | unit | T3 | RK2 + RK3 + RK7 + RK8 matched |
| AC-47 | `risk-reasons.test.tsx` | "AC-47: the expanded row lists every reason in the order received" | UI | T7 | three reasons |
| AC-48, BR38 | `test_risk_reasons.py` | "AC-48: one reason per matched rule and none for not_matched or not_available" (each rule matched alone, and a mix) | unit | T3 | rule results |
| AC-48 | `test_risk_reasons.py` | "AC-48: every listed order's reasons equal its matched rules" | integration | T4 | orders matching different rules |
| AC-48 | — | Clean-data check over all 672 at-risk orders on `D` (intent §13 case 4) | manual | T5 | clean copy |
| AC-49, BR41 | `test_risk_reasons.py` | "AC-49: a count of 1 reads '1 day' (RK2, RK3, RK4, RK5) and RK1 reads 'only 1 is left'" | unit | T3 | values of 1 |
| AC-50, BR42 | `test_risk_reasons.py` | "AC-50: a not_available rule gives no reason" | unit | T3 | RK1 not available, RK3 matched |
| AC-50 | `risk-reasons.test.tsx` | "AC-50: the expanded row shows 'Not available: <missing>' and no sentence for that rule" | UI | T7 | stubbed response |
| AC-51, BR43 | `test_risk_reasons.py` | "AC-51: with OPENAI_API_KEY unset every listed order has reasons; the risks module does not import app.core.llm" | integration | T4 | `monkeypatch.delenv`; source check |
| AC-52, BR44 | `risk-reasons.test.tsx` | "AC-52: with several reasons the row shows the first" | UI | T7 | stubbed response |
| AC-53, BR39, BR41 | `test_risk_reasons.py` | "AC-53: RK1 4.2 needed and 4 left; RK4 0 days; RK5 approved after 3 days; RK8 12,340 g" (four cases) | unit | T3 | per case |
| BR41 | `test_risk_reasons.py` | "BR41: halves round up (10,050 g → 10.1 kg, 24.5% → 25%); RK1 always rounds up; RK1 and RK4 with 0 days left" | unit | T3 | per case |
| BR39 | `test_risk_reasons.py` | "BR39 RKn: sentence and facts" (one per rule, including RK5 waiting, RK8 slow only and both, RK9) | unit | T3 | per rule |
| AC-54, BR44 | `risk-reasons.test.tsx` | "AC-54: the toggle is a focusable native button whose aria-expanded and label switch, and pressing it again hides the reasons" | UI | T7 | stubbed response |
| AC-55, BR45 | `risk-reasons.test.tsx` | "AC-55: the main reason and the first expanded reason are the same text" | UI | T7 | stubbed response |
| AC-56, BR46 | all OV-04 and OV-01 to OV-03 tests | unchanged existing tests pass (218 API, 110 web) | regression | T1, T4, T7, T10 | — |
| AC-56 | `risk-reasons.test.tsx` | "AC-56: an order without reasons renders no main reason and no toggle; the 8 columns are unchanged" | UI | T7 | `reasons` absent |
| AC-56 | `test_risk_reasons.py` | "AC-56: the response keeps every OV-04 field and only adds reasons" | integration | T4 | — |
| Error case | `test_risk_reasons.py` | "error: a sentence function that raises gives 503 RISK_DATA_UNAVAILABLE and caches nothing" | integration | T4 | patched sentence function |
| Error case | `risk-reasons.test.tsx` | "error: on 503 the page shows only the unavailable message, with no reasons" | UI | T7 | stubbed 503 |
| Stale state | `risk-reasons.test.tsx` | "expanded rows collapse when a new page of results arrives" | UI | T7 | two stubbed pages |
| Invalid action | — | N/A: the user enters nothing new; filters and paging are OV-04's and covered by its tests (AC-56) | — | — | — |

**Regression:** the 218 API and 110 web tests that exist at T1 must pass unchanged at T4, T7 and T10 (AC-56; constitution.md §4.8.2: OV-01 to OV-04 are completed).

## 10. Environment and commands

| Purpose | Command | Run from |
|---|---|---|
| Install | `npm install` | repository root |
| Run | `.venv/Scripts/python.exe -m uvicorn app.main:app --reload` (from `apps/api`) and `npm run dev:web` | as stated |
| Single test | `.venv/Scripts/python.exe -m pytest -q tests/test_risk_reasons.py -k "ac53"`; `npm run test:web -- risk-reasons` | `apps/api`; repository root |
| Full tests | `.venv/Scripts/python.exe -m pytest -q`; `npm run test:web` | `apps/api`; repository root |
| Typecheck | `npm run typecheck` | repository root |
| Lint | N/A: no linter exists | — |
| Build | `npm run build:web` | repository root |
| Data check (T5) | `.venv/Scripts/python.exe -X utf8 <scratchpad>/dr04_case4.py` against the clean copy (`python -m app.db.importer --db <path>` if it is missing) | `apps/api` |
| Reset data | N/A: this story writes no data | — |

## 11. Rollout and rollback

| Aspect | Approach |
|---|---|
| Branch/PR strategy | `feature/DR-04-56-risk-reasons` from the base in §21 OQ-01. The agent leaves every change uncommitted; the person commits, pushes and opens one PR into `develop` after Gate 4. If the base is the OV-04 branch, the PR goes in after OV-04's. |
| Feature flag | None. The reasons appear on the existing page. |
| Data migration order | None: no stored data changes. |
| Rollback steps | Before commit: `git restore` the modified files in §7 and delete the new ones. After merge: revert the merge commit. Nothing in the database needs undoing. |
| Local data reset impact | None. |

## 12. Delivery risks

| Risk | Likelihood | Impact | Mitigation / early warning |
|---|---|---|---|
| OV-04 is not merged into `develop` when T1 starts | High | Medium | §21 OQ-01: branch from the OV-04 branch; the PR waits for OV-04's |
| A sentence disagrees with its rule because RK8 stops at the first matching item | Medium | High | RK8's reason recomputes heavy and slow over all items; T5 checks all 672 orders |
| An import cycle between `service.py` and `reasons.py` | Medium | Low | Import inside `score()` (A3); T4's full test run shows it |
| Changing `RiskTable.tsx` breaks an OV-04 web test | Low | Medium | Main reason outside the Risks `<ul>`; expanded row only when expanded; T7 runs the 110 existing tests |
| The running dev servers (API on 8000, Vite on 5174) serve the old code | Low | Low | Both reload on change; restart if the page does not show reasons at T8 |

## 13. Agent execution guardrails

| Guardrail | Rule |
|---|---|
| Allowed commands | Commands in §10; read-only git commands; creating or switching to the work branch (T1). |
| Forbidden actions | `git add`, `git commit`, `git push`, `gh pr create`, any force push; editing GitHub issues; deleting or rebuilding `data/olist.db`; deploying; editing files outside §7, including OV-04's tests. |
| May add dependencies? | No (spec §4). |
| Commit policy | None by the agent (constitution.md §4.7.1). §17 lists the files each task changed. |
| Retry limit before blocked | 3 failed attempts at the same verification. |
| Subagents/parallelism | None; tasks run in order. The review skills in T10 may use their own subagents. |
| Human checkpoints | The end of M2 (T8, a look at the running page), Gate 4, and every escalation in rule 4. |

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
| 2026-12-29 | T1 | `develop` (`211b12d`) still lacks OV-04 (`76afced`), so per OQ-01 `git switch -c feature/DR-04-56-risk-reasons feature/OV-04-55-at-risk-orders`. Baseline re-run on the branch: pytest 218 passed (4.73 s); web 110 passed; typecheck exit 0. | ☑ Pass | — |
| 2026-12-29 | T2 | `Reason` model and `reasons: list[Reason] = []` added. pytest: 218 passed (4.59 s). | ☑ Pass | — |
| 2026-12-29 | T3 | `reasons.py` and 31 unit tests. `pytest -q tests/test_risk_reasons.py`: 31 passed (0.07 s). | ☑ Pass | — |
| 2026-12-29 | T4 | `score()` sets `reasons=`; 5 endpoint tests added. pytest: 254 passed (4.87 s) = 218 existing unchanged + 36 new. | ☑ Pass | — |
| 2026-12-29 | T5 | `dr04_case4.py` on the clean copy: eligible 1717, at risk 672, mismatches 0, no reason 0, misordered 0. A first plural check used a substring and flagged "10 days" / "11 days" / "31 days"; re-run with word boundaries: no "1 days" or "0 days" text. | ☑ Pass | — |
| 2026-12-29 | T6 | `Reason` type and `reasons?` added to `api.ts`. typecheck exit 0; web 110 passed. | ☑ Pass | — |
| 2026-12-29 | T7 | `RiskReasons.tsx`, `RiskTable.tsx`, `app.css`, 10 UI tests. web: 120 passed (6 files) = 110 existing unchanged + 10 new; typecheck exit 0. | ☑ Pass | — |
| 2026-12-29 | T8 | The running API (port 8000) had hung mid-reload and still served the old code (no `reasons`); the agent restarted the uvicorn process it had started. `GET /api/risks/orders?risk=RK6` then returned 132 matching orders with reasons, e.g. "Seller is 1 day past the handover deadline.", "Payment took 3 days to be approved.", "This seller handed over 33% of recent orders late." The web dev server answers 200 on `http://localhost:5174/risks/orders`. **Paused for the person's look at the page (M2).** | — | — |
| 2026-12-29 | T8 | M2 signed off in §15 by Devika (2026-12-29): the running page checked by a person. | ☑ Pass | — |
| 2026-12-29 | T9 | `CLAUDE.md`: `reasons` on `GET /api/risks/orders`, written in `app/modules/risks/reasons.py`, no AI. Delivery rows added to the intent (v0.5) and spec (v0.5) change logs. | ☑ Pass | — |
| 2026-12-29 | T10 | Final checks (§16.2) all green. Diff against `76afced` read: only §7 files; no debug code, secrets or SQL in the new code. `code-review`: 2 findings (§18.1 R1, R2); `security-review`: no findings. R1 added to spec as OQ-10 (`assumed`, spec v0.6). Plan set to `in-review`. | ☑ Pass | — |

## 15. Milestone sign-offs

| Milestone | Exit criteria met | Evidence | Signed off by | Date |
|---|---|---|---|---|
| M1 | ☑ | §14 T1–T5; §16.1; §16.3 case 4 | agent: exit criteria met | 2026-12-29 |
| M2 | ☑ | §14 T6–T8; §16.1 | Devika | 2026-12-29 |
| M3 | ☑ | §14 T9–T10; §16.2; §16.3; §18.1 | agent: exit criteria met | 2026-12-29 |

## 16. Verification evidence

### 16.1 Acceptance criteria results

| AC | Test (from §9) | Result | Evidence |
|---|---|---|---|
| AC-46 | "AC-46: RK2 four days past…" (unit); "AC-46: the endpoint returns that reason…"; "AC-46, AC-52: the row shows reasons[0].text…" | ☑ Pass | pytest 254 passed; web 120 passed |
| AC-47 | "AC-47: reasons sort by severity then rule number" (unit); "AC-47: the expanded row lists every reason in the order received" | ☑ Pass | as above |
| AC-48 | "AC-48: one reason per matched rule…" (unit, and one per rule alone); "AC-48: every listed order…" (endpoint); clean-data check | ☑ Pass | as above; T5: 672 orders, 0 mismatches |
| AC-49 | "AC-49: a count of 1 reads '1 day'" | ☑ Pass | pytest |
| AC-50 | "AC-50: a not_available rule gives no reason" (unit); "AC-50: the expanded row shows 'Not available…'" (UI) | ☑ Pass | pytest; web |
| AC-51 | "AC-51: reasons show without an AI key and risks never imports llm" | ☑ Pass | pytest |
| AC-52 | "AC-46, AC-52…"; "AC-52: with several reasons the row shows only the first" | ☑ Pass | web |
| AC-53 | four "AC-53: …" unit tests | ☑ Pass | pytest |
| AC-54 | "AC-54: the toggle is a focusable native button…" | ☑ Pass | web 120 passed; keyboard check on the running page at T8 (M2 signed off by Devika) |
| AC-55 | "AC-55: the main reason and the first expanded reason are the same text" | ☑ Pass | web |
| AC-56 | 218 API and 110 web existing tests unchanged; "AC-56: the response keeps every OV-04 field…"; "AC-56: an order without reasons…" | ☑ Pass | pytest 254; web 120 |

### 16.2 Final quality gates

| Check | Command | Before (§4) | After | Regression? |
|---|---|---|---|---|
| Lint | — | N/A | N/A: no linter exists (skipped) | No |
| API tests | `.venv/Scripts/python.exe -m pytest -q` (`npm run test:api` not run: `uv` missing) | 218 passed / 0 failed | 254 passed / 0 failed (5.03 s) | No |
| Web tests | `npm run test:web` | 110 passed / 0 failed | 120 passed / 0 failed (6 files) | No |
| Typecheck | `npm run typecheck` | Exit 0 | Exit 0 | No |
| Build | `npm run build:web` | Succeeds (`index-XNIEBD0V.js` 238.06 kB) | Succeeds (`index-BXk0WW82.js` 239.36 kB) | No |
| Manual check of the running app | `/risks/orders` on the dev servers | N/A | API returns reasons (e.g. 132 RK6 orders: "This seller handed over 33% of recent orders late."); page checked by Devika at M2 | No |

### 16.3 Intent test evaluation cases

| Case (intent §13) | Ideal output | Actual output | Result |
|---|---|---|---|
| 1 | A: "Seller is 4 days past the handover deadline.", then "Orders from SP to BA are often late."; B: "This seller handed over 24% of recent orders late.", then "An item in this order weighs 12.3 kg."; C: "Promised in 1 day." | Each sentence exactly as ideal (tests AC-46, BR39 RK6, BR39 RK7, AC-53 RK8, AC-49 RK4); High before Medium before Low (AC-47); main reason first in the row (AC-52) | ☑ Pass |
| 2 | D: its RK3 reason, then "Not available: fewer than 30 past deliveries on this route"; no RK1 sentence | RK3 sentence only, then "Rule name: Not available: fewer than 30 past deliveries on this route" (tests AC-50 unit and UI) | ☑ Pass |
| 3 | No AI service set up: every at-risk order shows its main reason | With `OPENAI_API_KEY` unset every listed order has reasons; no `llm`/`openai` in the risks module (test AC-51) | ☑ Pass |
| 4 | One reason per matched rule, for all 672 at-risk orders on `D` | 672 at risk, 0 mismatches, 0 without a reason, 0 out of order (T5) | ☑ Pass |

## 17. Files actually changed

| File | Change | In §7? | Deviation (§18 #) |
|---|---|---|---|
| `apps/api/app/modules/risks/schemas.py` | modify (addition) | Yes | — |
| `apps/api/app/modules/risks/reasons.py` | new | Yes | 1 |
| `apps/api/app/modules/risks/service.py` | modify (addition: import inside `score()`, `reasons=`) | Yes | — |
| `apps/api/tests/test_risk_reasons.py` | new | Yes | — |
| `apps/web/src/features/risks/api.ts` | modify (addition) | Yes | — |
| `apps/web/src/features/risks/RiskReasons.tsx` | new | Yes | — |
| `apps/web/src/features/risks/RiskTable.tsx` | modify (addition) | Yes | — |
| `apps/web/src/styles/app.css` | modify (addition) | Yes | — |
| `apps/web/tests/risk-reasons.test.tsx` | new | Yes | — |
| `CLAUDE.md` | modify (addition) | Yes | — |
| `tasks/work/OV-04/DR-04/{intent,spec,plan}.md` | modify | Yes | — |

## 18. Deviations

| # | Date | Deviation | Type | Reason | Approved by |
|---|---|---|---|---|---|
| 1 | 2026-12-29 | Spec §7 says `compute_scoring` turns a failing sentence into `RISK_DATA_UNAVAILABLE`, but `score()` runs outside its `try`. `build_reasons` itself raises `RiskDataUnavailable` instead, so `compute_scoring` stays unchanged. The contract is the same: 503 with the spec §8 body, nothing cached (test "error: a failing sentence answers 503 and caches nothing"). | minor | Keeps the OV-04 file change to the one planned line | — |

### 18.1 Review findings (T10)

| # | Finding | Went back to | Outcome |
|---|---|---|---|
| R1 | `code-review` (important): if an RK7 order's main seller has no state, the RK7 `facts` value is None, which `Reason.facts` does not accept, so the whole list answers 503 (and the text would read "from None"). | spec (§13 OQ-10, `assumed`) | Not fixed in the diff: a fix changes BR39 or the §6.1 contract, or OV-04's RK7 (completed). Cannot happen on the current data: 0 sellers without a state, 0 items with a missing seller, 0 customers without a state, in both the clean copy and `data/olist.db`. |
| R2 | `code-review` (important): any one failing reason makes the whole list unavailable. | — (as designed) | No change: spec §7 and §8 (Gate 2) make a reason that cannot be computed a 503 with nothing cached; BR38 forbids leaving a matched rule without its reason. Linked to R1 in spec OQ-10. |
| R3 | `security-review`: no findings (checked SQL/command/path injection, eval/deserialization, XSS, data exposure, error-detail leaks, secrets). | — | — |

## 19. Documentation impact

- [x] CLAUDE.md: `GET /api/risks/orders` returns plain-language reasons for each at-risk order (T9)
- [x] docs/architecture.md: N/A — no new slice, boundary or dependency
- [x] docs/domain.md: N/A — no new entity or status
- [x] Intent change log (intent §16): v0.5 entry at T9
- [x] Spec change log (spec §15): v0.5 entry at T9; v0.6 for OQ-10 at T10

## 20. Session handoff

| Field | Value |
|---|---|
| Last completed task | T10 |
| Next task | None: Gate 4 (release), by a person |
| Working tree state | On `feature/DR-04-56-risk-reasons` (from `feature/OV-04-55-at-risk-orders` at `76afced`). Uncommitted: the §17 files and `tasks/work/OV-04/DR-04/` |
| Failing checks | None: pytest 254 passed; web 120 passed; typecheck exit 0; build succeeds |
| Notes | Ready for Gate 4. `release_approver` is blank (§21 OQ-06). Spec OQ-10 (R1) is `assumed` for the technical lead. The branch is based on `feature/DR-04-56-risk-reasons` ← `feature/OV-04-55-at-risk-orders`; merge OV-04's PR first. The person commits, pushes and opens the PR; `pr:` is set only when the link is given. |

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
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-29 | v0.4 |

On approval the human sets status: `done` here, on the linked spec and on the linked intent.

---

# Part D — Tracking

## 21. Blockers and open questions

Columns follow constitution.md §5. "Blocking" means it blocks Gate 3. The owner is the technical reviewer unless stated.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | OV-04's code (`76afced`) is not in `develop` (`211b12d`). Which base does the work branch take? | DR-04 adds to OV-04's files, so they must be on the branch. | non-blocking: branching is reversible and the PR order follows the base | Agent / 2026-12-29 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-29). Assumed by agent: `develop` if OV-04 is merged by T1, else `feature/OV-04-55-at-risk-orders`, with this PR after OV-04's (2026-12-29). Relied on by: A1, T1, §11, §12. |
| OQ-02 | How does `reasons.py` reuse `service.py`'s helpers without an import cycle? | Spec §7 requires reasons to use the rules' own inputs. | non-blocking: an internal detail | Agent / 2026-12-29 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-29). Assumed by agent: `reasons.py` imports `service`; `score()` imports `build_reasons` inside the function (2026-12-29). Relied on by: A3, T3, T4. |
| OQ-03 | Where do the new tests go? | OV-04's test files belong to a completed story. | non-blocking: test layout | Agent / 2026-12-29 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-29). Assumed by agent: new files `test_risk_reasons.py` and `risk-reasons.test.tsx`; the API file imports OV-04's helpers (2026-12-29). Relied on by: A4, §7, §9. |
| OQ-04 | How is AC-54's keyboard behaviour tested without `@testing-library/user-event` (not installed; no new dependency)? | AC-54 evidence. | non-blocking: test technique | Agent / 2026-12-29 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-29). Assumed by agent: through the native `<button type="button">` (focusable; Enter and Space are a click on it), plus the T8 manual check with the keyboard (2026-12-29). Relied on by: A5, §9, T8. |
| OQ-05 | Is intent case 4 (all 672 orders) recorded as a manual data check rather than a repository test? The full data is not in the repository. | AC-48 evidence on real data. | non-blocking: evidence form | Agent / 2026-12-29 | Technical reviewer | answered | Assumption accepted at Gate 3 by Devika (2026-12-29). Assumed by agent: a read-only scratch script on the clean copy, output recorded in §16.3 (2026-12-29). Relied on by: A6, T5. |
| OQ-06 | Who approves this plan at Gate 3, and who approves the release at Gate 4? `plan_approver` and `release_approver` are blank because no one was named (OV-04: Devika and Shruthy). | Gates 3 and 4 need approvers. | non-blocking: the approvers are recorded at their gates | Agent / 2026-12-29 | Technical reviewer | open | Gate 3: Devika (2026-12-29), `plan_approver: Devika`. Gate 4 release approver still to be named. (Approval: no assumption is made, constitution.md §5.3.) |
| OQ-07 | (Spec OQ-02, intent OQ-12.) This story shares the ID DR-04 with #30. | Traceability; the branch name adds the issue number. | non-blocking: the issue number identifies the story | Agent / 2026-12-29 | Product owner | open | (Story identity: no assumption is made, constitution.md §5.3.) |

## 22. References

| Reference | Used for |
|---|---|
| constitution.md (v0.5) | Commit policy (§4.7), checks (§4.4), completed stories (§4.8), questions (§5) |
| CLAUDE.md | Commands; `/api` router; feature slices |
| docs/architecture.md | Slices and boundaries |
| docs/domain.md | Entities and statuses |
| tasks/work/OV-04/DR-04/spec.md v0.3 | Design, contracts, sentences |
| tasks/work/OV-04/OV-04/plan.md v0.9 | Plan layout, test helpers, commands |
| `apps/api/app/modules/risks/{service,schemas}.py`; `apps/api/tests/test_risk_{orders,rules}.py` | Where reasons attach; helpers to reuse |
| `apps/web/src/features/risks/{api.ts,RiskTable.tsx}`; `apps/web/tests/risk-orders.test.tsx` | Where the UI attaches; tests that must pass unchanged |

## 23. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-29 | 0.1 | → draft | Agent | Created from spec DR-04 v0.3 (Gate 2 approved by Devika on v0.2). Pre-flight baseline run: 218 API, 110 web passed; typecheck exit 0; build succeeds. |
| 2026-12-29 | 0.1 | draft → plan-review | Agent | Parts A–B filled in; every AC (AC-46 to AC-56), error case and the stale-state case mapped in §9. 7 questions: 5 `assumed` (OQ-01 to OQ-05), 2 `open` under constitution.md §5.3 (OQ-06 approvers, OQ-07 identity), none blocking Gate 3. Ready for Gate 3 review. |
| 2026-12-29 | 0.2 | plan-review → plan-approved | Agent | Approval recorded from the user's instruction (`approve plan`, confirmed "yes"; skill §2.1): Gate 3 "Approved", Devika, 2026-12-29, v0.1; checklist ticked; `plan_approver` Devika; A1–A6 confirmed. Assumptions OQ-01 to OQ-05 accepted at Gate 3. OQ-06 stays open for the Gate 4 release approver; OQ-07 (shared ID) stays open. |
| 2026-12-29 | 0.3 | plan-approved → in-progress | Agent | Branch `feature/DR-04-56-risk-reasons` from the OV-04 branch (OQ-01). T1–T7 done with evidence (§14, §16); M1 met; deviation #1 (minor). Paused at T8 for the person's M2 sign-off. |
| 2026-12-29 | 0.4 | in-progress → in-review | Agent | M2 signed off by Devika. T8–T10 done: final checks green (254 API, 120 web, typecheck, build); diff read; code-review R1–R2 recorded (R1 → spec OQ-10), security-review no findings. Ready for Gate 4. |
