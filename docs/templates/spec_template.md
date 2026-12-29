---
spec_id: <id>                # Required. Same <id> as the source intent; also the file name: docs/specs/<id>_spec.md. Set once; never change.
title: <Spec Name>           # Required. Short, human-readable name. Must match the H1 below.
intent: docs/intents/<id>_intent.md  # Required. Path to the source intent. Its status must be intent-approved or in-delivery.
plan: null                   # Path to docs/plans/<id>_plan.md. Leave null until the agent creates the plan after Gate 2.
status: draft                # draft | spec-review | spec-approved | in-delivery | done | rejected | on-hold
                             #   draft          — agent or author is writing Parts A–B. Default at creation.
                             #   spec-review    — author requests Gate 2 review.
                             #   spec-approved  — set by a HUMAN approver only, at Gate 2.
                             #   in-delivery    — set by the agent after it creates and links the plan.
                             #   done           — set by a HUMAN only, after Gate 4 (Release).
                             #   rejected       — set by a HUMAN only.
                             #   on-hold        — set by a human, or by the agent when the intent is found wrong (rule 3).
version: 0.1                 # Bump minor (0.2, 0.3…) on each review round; bump major (1.0) on approval. Record in §15.
author: <agent or name>      # Who wrote this spec.
spec_approver: <name>        # Required. Human accountable for Gate 2. The agent never fills this in.
created: <YYYY-MM-DD>        # Set once at creation.
last_updated: <YYYY-MM-DD>   # Update on every edit.
---

# <Spec Name> — Technical Specification

<!--
PIPELINE
  INTENT (what/why) ─[Gate 1: Intent]→ SPEC (how) ─[Gate 2: Spec]→ PLAN (steps) ─[Gate 3: Plan]→ IMPLEMENTATION ─[Gate 4: Release]→ DONE

TEMPLATES
  docs/templates/intent_template.md
  docs/templates/spec_template.md
  docs/templates/plan_template.md

HOW TO USE
  1. Create docs/specs/<id>_spec.md from this file only when the intent's status is intent-approved. Status: draft.
  2. The agent fills in Parts A–B from the intent, the project docs and the existing code. No code changes.
  3. When complete, set status: spec-review and request Gate 2 review.
  4. Once a human sets status: spec-approved, the agent creates docs/plans/<id>_plan.md, links it in `plan:`, and sets status: in-delivery.
  5. A human sets status: done after Gate 4 (Release).

RULES FOR AUTHORS
  - Every section is required. Do not delete a section; write "None" or "N/A — <reason>".
  - Replace every <placeholder>.
  - Delete each guidance comment once its section is filled in.
-->

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. -->

Before acting, check the intent's status; if it isn't `intent-approved` or `in-delivery`, stop and report.

| Spec status | What the agent may do |
|---|---|
| `draft` | Read the intent, the project docs and the code. Fill in Parts A–B. Do not write code. |
| `spec-review` | Wait. Revise only when a reviewer asks. |
| `spec-approved` | Create `docs/plans/<id>_plan.md`, link it in `plan:`, set status `in-delivery`. Do not edit Parts A–B. |
| `in-delivery` | Read-only, except §13 (Open questions and decisions) and §15 (Change log). |
| `done` / `rejected` / `on-hold` | No changes. |

1. Never approve a gate. Never set `spec-approved` or `done`. Never fill in an approver, a decision or `spec_approver`.
2. Design only. No sequencing, tasks or estimates; those belong in the plan.
3. The intent is the source of truth. If the intent is wrong or incomplete, record it in §13, set this spec to `on-hold`, and set the intent to `intent-review`.
4. Contracts §§4–8 are frozen after approval. Any change to them sends this spec back to `spec-review`.
5. Never invent requirements. Every design element must trace to a row in §2.
6. Keep the change log (§15) current on every status change and review round.
7. **Assume visibly, never silently** (constitution.md §5). If anything is unclear, missing or conflicting, raise an open question with your best matching assumption (status `assumed`) and carry on. Stop only for the cases in constitution.md §5.3, which stay `open`.

---

# Part A — Requirements traceability

## 1. Source intent

<!-- Copy the objective verbatim from the intent. List every out-of-scope ID from intent §5.2. Delete this comment once this section is filled in. -->

| Field | Value |
|---|---|
| Intent | [<intent_id>](<path to intent>) v<x.y> |
| Approved on | <YYYY-MM-DD> |
| Approved by | <name, copied from the intent's Gate 1 block> |
| Objective | <copied verbatim from intent §2> |
| Out of scope | <O IDs from intent §5.2>. These must not be designed or built. |

## 2. Requirement mapping

<!-- One row per intent item: every S, BR and AC ID from the intent must appear. Add nothing that is not in the intent. Delete this comment once this section is filled in. -->

| Intent ref (S/BR/AC) | Technical requirement | Design section |
|---|---|---|
| S<n> | <what the system must do to satisfy it> | §<n> |
| BR<n> | <how the rule is enforced> | §<n> |
| AC-<n> | <what makes the criterion pass> | §<n> |

---

# Part B — Technical design

## 3. Design overview

<!-- 3–6 sentences: the approach in plain terms. A Mermaid diagram is optional; include it only if it matches the design. Delete this comment once this section is filled in. -->

<Approach in 3–6 sentences.>

```mermaid
flowchart LR
    A[<component>] --> B[<component>]
```

## 4. Architecture impact

<!-- One row per layer or module touched. Follow existing patterns; cite the project doc that defines each. Delete this comment once this section is filled in. -->

| Layer/module | Impact | Pattern followed | Doc reference |
|---|---|---|---|
| <layer or module> | <none \| modified \| new> | <existing pattern> | <doc path and section> |

## 5. Data model changes

<!-- Persistent data only. Write "None" if no stored data changes. Delete this comment once this section is filled in. -->

| Entity | Change | Migration/backfill | Reversible? |
|---|---|---|---|
| <entity> | <add \| modify \| remove: what> | <migration and backfill approach, or "None"> | <Yes \| No: why> |

| Aspect | Strategy |
|---|---|
| Seed/fixture data | <what sample or test data is added or changed, or "None"> |
| Reset | <how a developer or test returns the data to a known state> |

## 6. Interface contracts

<!-- Define every interface the change exposes or alters. Use the subsections that apply; write "None" for the rest. Delete this comment once this section is filled in. -->

### 6.1 API

<!-- Any callable interface: a network endpoint, a library function or a command. For non-network interfaces, Method = operation or command, Path = address or signature. Delete this comment once this section is filled in. -->

| Method | Path | Request | Success | Errors |
|---|---|---|---|---|
| <operation> | <address or signature> | <inputs and their shapes> | <result on success> | <error codes from §8> |

### 6.2 UI

<!-- Any user-facing surface. Cover all four states for each component. Delete this comment once this section is filled in. -->

| Component | Change | Loading / Empty / Error / Success states | Visibility conditions |
|---|---|---|---|
| <component> | <new \| modified: what> | <loading>; <empty>; <error>; <success> | <who sees it, and when> |

### 6.3 Other interfaces

<!-- Events, messages, scheduled jobs, configuration, environment variables, command-line flags, files. Delete this comment once this section is filled in. -->

| Type | Name | Change | Contract |
|---|---|---|---|
| <event \| config \| env var \| CLI \| other> | <name> | <new \| modified \| removed> | <shape, default and meaning> |

## 7. Business logic and validation

<!-- One row per intent business rule. List checks in the order they run. Delete this comment once this section is filled in. -->

| Intent rule | Enforced in | Order of checks | Failure → error code |
|---|---|---|---|
| BR<n> | <layer or module> | <n> | <code from §8> |

## 8. Error handling

<!-- One row per error code used in §§6–7. Messages come from intent §11; do not write new user-facing text here. Delete this comment once this section is filled in. -->

| Code | HTTP/type | Message (from intent §11) | Raised where | Side effects on failure |
|---|---|---|---|---|
| <ERROR_CODE> | <status or error type> | "<message from intent §11>" | <layer or module> | None (no partial writes) |

## 9. Security, privacy and permissions

<!-- Write "None" or "N/A — <reason>" for rows that do not apply. Enforcement must happen where it cannot be bypassed; UI hiding is a hint, not a control. Delete this comment once this section is filled in. -->

| Concern | Design |
|---|---|
| Authorization | <who may perform each operation, and where it is checked> |
| Input sanitisation | <what input is cleaned or rejected, and where> |
| Data exposure | <what data is returned or logged, and what is withheld> |
| Secrets | <secrets used, and how they are stored and accessed> |
| Server-side enforcement vs UI hints | <which checks are enforced, and which are display only> |

## 10. Non-functional considerations

<!-- State a target or approach for each row. Write "N/A — <reason>" where a row does not apply. Delete this comment once this section is filled in. -->

| Area | Requirement or approach |
|---|---|
| Performance | <target and how it is met> |
| Accessibility | <standard and how it is met> |
| Compatibility / backward compatibility | <what existing clients, data or behavior must keep working> |
| Observability | <logs, metrics or traces added> |

## 11. Alternatives considered

<!-- At least one alternative to the chosen design, or "None — <reason>". Delete this comment once this section is filled in. -->

| Option | Pros | Cons | Decision |
|---|---|---|---|
| <chosen option> | <pros> | <cons> | Chosen |
| <alternative> | <pros> | <cons> | Rejected |

## 12. Design risks

<!-- Likelihood and Impact: Low | Medium | High. Delete this comment once this section is filled in. -->

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| <risk> | <Low \| Medium \| High> | <Low \| Medium \| High> | <mitigation> |

---

## GATE 2 — Spec approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status spec-approved. -->

**Approver checklist**

- [ ] Every intent item is mapped in §2, and nothing out of scope is designed.
- [ ] The design follows the project architecture and conventions (§4).
- [ ] Contracts §§4–8 are complete and backward compatible, or the breakage is accepted.
- [ ] Security and non-functional requirements are addressed (§§9–10).
- [ ] Risks are acceptable (§12).
- [ ] No `open` blocking question in §13 (constitution.md §5.3); every `assumed` question in §13 is reviewed. Approving accepts each assumption unless it is overridden in Notes, and the agent then records it as `answered` ("Assumption accepted at Gate 2").

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☐ Approved ☐ Changes requested ☐ Rejected | <name> | <YYYY-MM-DD> | <notes> |

On approval the human sets status: `spec-approved`.

---

# Part C — Tracking

## 13. Open questions and decisions

<!-- Add a row for every unresolved question or decision (constitution.md §5). The agent may add rows at any status except done, rejected or on-hold. The agent records its best matching assumption in the Answer column, sets Status to `assumed`, cites the ID in each section that relies on it, and carries on. Only a question listed in constitution.md §5.3 (story identity, approvals, destructive or outward-facing actions, data exposure, new dependencies, completed stories) stays `open` and stops the work it affects. An assumption is not an answer: only the owner answers, or a gate approval accepts it. Delete this comment once this section is filled in. -->

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | <question> | <what it affects> | <blocking \| non-blocking: reason> | <name or Agent> / <YYYY-MM-DD> | <technical lead> | <open \| assumed \| answered \| closed> | <for assumed: "Assumed by agent: <assumption> (<YYYY-MM-DD>)"; for answered: the owner's answer and date> |

## 14. References

<!-- Project docs, external standards and code locations this spec relies on. Defaults: CLAUDE.md, docs/ARCHITECTURE.md, docs/DOMAIN.md; edit the list as the project requires. Delete this comment once this section is filled in. -->

| Reference | Used for |
|---|---|
| CLAUDE.md | <what it informs> |
| docs/ARCHITECTURE.md | <what it informs> |
| docs/DOMAIN.md | <what it informs> |
| <other doc, standard or code path> | <what it informs> |

## 15. Change log

<!-- One row per status change or review round. Newest last. -->

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| <YYYY-MM-DD> | 0.1 | → draft | <agent or name> | Created from intent <intent_id> v<x.y> |
