---
plan_id: <id>                # Required. Same <id> as the source intent and spec; also the file name: docs/plans/<id>_plan.md. Set once; never change.
title: <Plan Name>           # Required. Short, human-readable name. Must match the H1 below.
intent: docs/intents/<id>_intent.md  # Required. Path to the source intent. Its status must be in-delivery.
spec: docs/specs/<id>_spec.md        # Required. Path to the source spec. Its status must be spec-approved or in-delivery.
status: draft                # draft | plan-review | plan-approved | in-progress | blocked | in-review | done | rejected | on-hold
                             #   draft          — agent is writing Parts A–B. Default at creation.
                             #   plan-review    — agent requests Gate 3 review.
                             #   plan-approved  — set by a HUMAN approver only, at Gate 3.
                             #   in-progress    — set by the agent when it starts T1.
                             #   blocked        — set by the agent when it cannot continue (see §21).
                             #   in-review      — set by the agent when all tasks are done and evidence is recorded.
                             #   done           — set by a HUMAN only, at Gate 4 (Release).
                             #   rejected       — set by a HUMAN only.
                             #   on-hold        — set by a HUMAN only.
version: 0.1                 # Bump minor (0.2, 0.3…) on each review round; bump major (1.0) on approval. Record in §23.
author: <agent or name>      # Who wrote this plan.
plan_approver: <name>        # Required. Human accountable for Gate 3. The agent never fills this in.
release_approver: <name>     # Required. Human accountable for Gate 4. The agent never fills this in.
created: <YYYY-MM-DD>        # Set once at creation.
last_updated: <YYYY-MM-DD>   # Update on every edit.
branch: null                 # Working branch name. Set by the agent when status becomes in-progress.
pr: null                     # Pull/merge request link. Set by the agent when status becomes in-review.
current_task: null           # Task being worked on, e.g. T3. Update on every task change so a new session can resume.
---

# <Plan Name> — Implementation Plan

<!--
PIPELINE
  INTENT (what/why) ─[Gate 1: Intent]→ SPEC (how) ─[Gate 2: Spec]→ PLAN (steps) ─[Gate 3: Plan]→ IMPLEMENTATION ─[Gate 4: Release]→ DONE

TEMPLATES
  docs/templates/intent_template.md
  docs/templates/spec_template.md
  docs/templates/plan_template.md

HOW TO USE
  1. Create docs/plans/<id>_plan.md from this file only when the spec's status is spec-approved. Status: draft.
  2. The agent fills in Parts A–B from the intent, the spec, the project docs and read-only checks of the code. No code changes.
  3. When complete, the agent sets status: plan-review and requests Gate 3 review.
  4. Once a human sets status: plan-approved, the agent executes the tasks in order, records evidence in Part C, then sets status: in-review.
  5. A human completes Gate 4 and sets status: done on this plan, on the spec and on the intent.

RULES FOR AUTHORS
  - Every section is required. Do not delete a section; write "None" or "N/A — <reason>".
  - Replace every <placeholder>.
  - Delete each guidance comment once its section is filled in.
-->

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
9. **Assume visibly, never silently** (constitution.md §5). If anything is unclear, missing or conflicting, raise an open question with your best matching assumption (status `assumed`) and carry on. Stop only for the cases in constitution.md §5.3, which stay `open`. During implementation, also log each assumption as a deviation in §18 and continue; a §5.3 question stops only the tasks it affects.

---

# Part A — Baseline

## 1. Source documents

<!-- Copy versions and approvals from the source documents' gate blocks. List every project doc read. Delete this comment once this section is filled in. -->

| Document | Path | Version | Approved on | Approved by |
|---|---|---|---|---|
| Intent | <path> | v<x.y> | <YYYY-MM-DD> | <name> |
| Spec | <path> | v<x.y> | <YYYY-MM-DD> | <name> |

**Project docs read** (editable default list)

- [ ] CLAUDE.md
- [ ] docs/ARCHITECTURE.md
- [ ] docs/DOMAIN.md
- [ ] <other doc>

## 2. Codebase reconnaissance

<!-- What the agent found in the code that shapes the plan. Cite file:line for every finding. Delete this comment once this section is filled in. -->

| Area | Finding (file:line) | Impact on plan |
|---|---|---|
| <area> | <finding> (`<file>:<line>`) | <how it changes tasks, order or risk> |

## 3. Assumptions

<!-- Anything the plan relies on that is not confirmed by the intent, the spec or the code, including the agent's assumptions for `assumed` questions in §21 (cite the question ID). The Gate 3 approver ticks each one. Delete this comment once this section is filled in. -->

| ID | Assumption | Confirmed at Gate 3 |
|---|---|---|
| A1 | <assumption> | ☐ |

## 4. Pre-flight baseline

<!-- Run before any change. Record actual results; these are the comparison point for §16.2. Delete this comment once this section is filled in. -->

| Check | Command | Result before changes |
|---|---|---|
| Working tree / branch | <status cmd> | <clean \| dirty: what>; on <branch> |
| Install | <install cmd> | <success \| failure: why> |
| Lint | <lint cmd> | <n issues \| N/A — <reason>> |
| Tests | <test cmd> | <n passed / n failed> |
| Build | <build cmd> | <success \| failure: why> |

---

# Part B — Plan

## 5. Approach summary

<!-- 3–5 sentences: how the spec will be built, and why tasks are in this order. Delete this comment once this section is filled in. -->

<Approach in 3–5 sentences, including why this order.>

## 6. Milestones and checkpoints

<!-- Group tasks into milestones. Exit criteria must all be green before the next milestone starts. Delete this comment once this section is filled in. -->

| Milestone | Tasks | Exit criteria (all green) | Pause for human? |
|---|---|---|---|
| M1 | T1–T<n> | <checks that must pass> | <Yes \| No> |

## 7. Files to change

<!-- The complete list. The agent may change only these files (rule 3). Delete this comment once this section is filled in. -->

| File | Change | Purpose | Tasks |
|---|---|---|---|
| <path> | <new \| modify \| delete> | <why> | T<n> |

## 8. Task breakdown

<!-- Small tasks, in execution order. Every task has a concrete verification command and expected result. Keep the last two rows. Delete this comment once this section is filled in. -->

| # | Task | Spec/intent refs | Files | Depends on | Verification command + expected result | Done |
|---|---|---|---|---|---|---|
| T1 | <task> | <spec §n; S/BR/AC IDs> | <paths from §7> | — | `<cmd>` → <expected result> | ☐ |
| T<n-1> | Update the project docs listed in §19. | §19 | <doc paths> | T<n-2> | <docs reviewed against §17> | ☐ |
| T<n> | Run the full quality gates and the intent evaluation cases. | §16; intent §13 | — | T<n-1> | All §16.2 checks green; all intent §13 cases pass | ☐ |

<!-- Optional per-task detail. Copy this block for any task that needs more than one table row. Delete unused blocks. -->

**T<n> detail**

| Field | Value |
|---|---|
| Goal | <what this task achieves> |
| Steps | 1. <step> 2. <step> |
| Done when | <verification command and expected result> |
| Rollback | <how to undo this task alone> |

## 9. Test plan

<!-- Every intent AC and business rule has at least one test. Prefix each test name with its AC ID. Delete this comment once this section is filled in. -->

| AC/rule | Test file | Test name | Level | Task | Fixtures |
|---|---|---|---|---|---|
| AC-<n> | <path> | "AC-<n>: <behavior>" | <unit \| integration \| UI \| e2e \| manual> | T<n> | <fixtures or "None"> |

**Regression:** <which existing tests or checks prove existing behavior is unchanged, and the task that runs them.>

## 10. Environment and commands

<!-- Exact commands, run from the stated directory. Write "N/A — <reason>" if a command does not exist. Delete this comment once this section is filled in. -->

| Purpose | Command | Run from |
|---|---|---|
| Install | <install cmd> | <directory> |
| Run | <run cmd> | <directory> |
| Single test | <single test cmd> | <directory> |
| Full tests | <test cmd> | <directory> |
| Lint | <lint cmd> | <directory> |
| Build | <build cmd> | <directory> |
| Reset data | <reset cmd> | <directory> |

## 11. Rollout and rollback

<!-- Write "None" or "N/A — <reason>" for rows that do not apply. Delete this comment once this section is filled in. -->

| Aspect | Approach |
|---|---|
| Branch/PR strategy | <branch naming, one PR or several> |
| Feature flag | <flag name and default, or "None"> |
| Data migration order | <order relative to code changes, or "None"> |
| Rollback steps | <steps to return to the §4 baseline> |
| Local data reset impact | <what a developer loses on reset, or "None"> |

## 12. Delivery risks

<!-- Risks to delivering the plan, not design risks (those are in spec §12). Likelihood and Impact: Low | Medium | High. Delete this comment once this section is filled in. -->

| Risk | Likelihood | Impact | Mitigation / early warning |
|---|---|---|---|
| <risk> | <Low \| Medium \| High> | <Low \| Medium \| High> | <mitigation; signal that it is happening> |

## 13. Agent execution guardrails

<!-- Replace each example value with the project's rule. Delete this comment once this section is filled in. -->

| Guardrail | Rule | Example value |
|---|---|---|
| Allowed commands | <rule> | Commands listed in §10; read-only version-control commands. |
| Forbidden actions | <rule> | Force push; deleting data; publishing packages; deploying; editing files outside §7. |
| May add dependencies? | <rule> | No, unless listed in §7 and approved at Gate 3. |
| Commit policy | <rule> | One commit per task, message prefixed with the task ID. |
| Retry limit before blocked | <rule> | 3 failed attempts at the same verification. |
| Subagents/parallelism | <rule> | None; tasks run sequentially. |
| Human checkpoints | <rule> | Every milestone marked "Pause for human" in §6, and every gate. |

---

## GATE 3 — Plan approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status plan-approved. -->

**Approver checklist**

- [ ] Every spec requirement is covered by a task (§8), and every intent AC has a test (§9).
- [ ] Tasks are small and ordered, each with a concrete verification command (§8).
- [ ] The file list is complete, with nothing out of scope (§7).
- [ ] Every assumption is confirmed (§3).
- [ ] No `open` blocking question in §21 (constitution.md §5.3); every `assumed` question in §21 is reviewed. Approving accepts each assumption unless it is overridden in Notes, and the agent then records it as `answered` ("Assumption accepted at Gate 3").
- [ ] The baseline is recorded (§4).
- [ ] Guardrails and checkpoints are acceptable (§§6, 13).
- [ ] Rollback and risks are acceptable (§§11–12).

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☐ Approved ☐ Changes requested ☐ Rejected | <name> | <YYYY-MM-DD> | <notes> |

On approval the human sets status: `plan-approved`.

---

# Part C — Execution and verification

<!-- Filled in by the agent during execution. Delete this comment once this part is filled in. -->

## 14. Progress log

<!-- One row per task attempt, newest last. Delete this comment once this section is filled in. -->

| Date/time | Task | Outcome | Result | Commit |
|---|---|---|---|---|
| <YYYY-MM-DD HH:MM> | T<n> | <what happened> | ☐ Pass ☐ Fail | <commit ID or "—"> |

## 15. Milestone sign-offs

<!-- One row per milestone in §6. "Signed off by" is a human for milestones marked "Pause for human"; otherwise the agent records "exit criteria met". Delete this comment once this section is filled in. -->

| Milestone | Exit criteria met | Evidence | Signed off by | Date |
|---|---|---|---|---|
| M<n> | ☐ | <§16 row or log link> | <name, or "agent: exit criteria met"> | <YYYY-MM-DD> |

## 16. Verification evidence

<!-- Record actual output, not intentions. Delete this comment once this section is filled in. -->

### 16.1 Acceptance criteria results

| AC | Test (from §9) | Result | Evidence |
|---|---|---|---|
| AC-<n> | "AC-<n>: <behavior>" | ☐ Pass ☐ Fail | <command output, log or screenshot reference> |

### 16.2 Final quality gates

| Check | Command | Before (§4) | After | Regression? |
|---|---|---|---|---|
| Lint | <lint cmd> | <result> | <result> | <Yes \| No> |
| Tests | <test cmd> | <n passed / n failed> | <n passed / n failed> | <Yes \| No> |
| Build | <build cmd> | <result> | <result> | <Yes \| No> |
| Manual check of the running app | <run cmd> | N/A | <what was checked and seen> | <Yes \| No> |

### 16.3 Intent test evaluation cases

| Case (intent §13) | Ideal output | Actual output | Result |
|---|---|---|---|
| <n> | <copied from intent §13> | <observed> | ☐ Pass ☐ Fail |

## 17. Files actually changed

<!-- Compare with §7. Every difference needs a §18 row. Delete this comment once this section is filled in. -->

| File | Change | In §7? | Deviation (§18 #) |
|---|---|---|---|
| <path> | <new \| modify \| delete> | <Yes \| No> | <# or "—"> |

## 18. Deviations

<!-- Log a deviation BEFORE acting on it (rule 3). Type sets the escalation: minor → continue; task change → plan-review; contract → spec-review; scope → intent-review. Delete this comment once this section is filled in. -->

| # | Date | Deviation | Type | Reason | Approved by |
|---|---|---|---|---|---|
| 1 | <YYYY-MM-DD> | <what changed from the plan> | <minor \| task change → plan-review \| contract → spec-review \| scope → intent-review> | <why> | <name, or "—" for minor> |

## 19. Documentation impact

<!-- Tick each doc once updated, or mark "N/A — <reason>". Delete this comment once this section is filled in. -->

- [ ] CLAUDE.md: <what changed, or "N/A — <reason>">
- [ ] docs/ARCHITECTURE.md: <what changed, or "N/A — <reason>">
- [ ] docs/DOMAIN.md: <what changed, or "N/A — <reason>">
- [ ] <other project doc>: <what changed>
- [ ] Intent change log (intent §16): <entry added>
- [ ] Spec change log (spec §15): <entry added>

## 20. Session handoff

<!-- Overwrite at the end of every session so a fresh session can resume without re-deriving context. Delete this comment once this section is filled in. -->

| Field | Value |
|---|---|
| Last completed task | T<n> |
| Next task | T<n+1> (matches `current_task`) |
| Working tree state | <clean \| uncommitted changes: what> |
| Failing checks | <check and failure, or "None"> |
| Notes | <anything the next session must know> |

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
| ☐ Approved ☐ Changes requested ☐ Rejected | <name> | <YYYY-MM-DD> | <notes> |

On approval the human sets status: `done` here, on the linked spec and on the linked intent.

---

# Part D — Tracking

## 21. Blockers and open questions

<!-- Add a row for every unresolved question or decision (constitution.md §5). The agent may add rows at any status except done, rejected or on-hold. The agent records its best matching assumption in the Answer column, sets Status to `assumed`, cites the ID in each section that relies on it, and carries on. Only a question listed in constitution.md §5.3 (story identity, approvals, destructive or outward-facing actions, data exposure, new dependencies, completed stories) stays `open` and stops the work it affects. An assumption is not an answer: only the owner answers, or a gate approval accepts it. A blocker that is not a question (such as the §13 retry limit) is recorded here as `open` and sets the plan to `blocked`. Delete this comment once this section is filled in. -->

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | <question> | <what it affects> | <blocking \| non-blocking: reason> | <name or Agent> / <YYYY-MM-DD> | <technical reviewer> | <open \| assumed \| answered \| closed> | <for assumed: "Assumed by agent: <assumption> (<YYYY-MM-DD>)"; for answered: the owner's answer and date> |

## 22. References

<!-- Project docs, external standards and code locations this plan relies on. Defaults: CLAUDE.md, docs/ARCHITECTURE.md, docs/DOMAIN.md; edit the list as the project requires. Delete this comment once this section is filled in. -->

| Reference | Used for |
|---|---|
| CLAUDE.md | <what it informs> |
| docs/ARCHITECTURE.md | <what it informs> |
| docs/DOMAIN.md | <what it informs> |
| <other doc, standard or code path> | <what it informs> |

## 23. Change log

<!-- One row per status change or review round. Newest last. -->

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| <YYYY-MM-DD> | 0.1 | → draft | <agent or name> | Created from spec <spec_id> v<x.y> |
