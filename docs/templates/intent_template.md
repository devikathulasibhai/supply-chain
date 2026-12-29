---
intent_id: <id>            # Required. Unique ID; also the file name: docs/intents/<id>_intent.md. Set once at creation; never change.
title: <Intent Name>       # Required. Short, human-readable name. Must match the H1 below.
status: draft              # draft | intent-review | intent-approved | in-delivery | done | rejected | on-hold
                           #   draft            — author is writing. Default at creation.
                           #   intent-review    — author requests Gate 1 review.
                           #   intent-approved  — set by a HUMAN approver only, at Gate 1.
                           #   in-delivery      — set by the agent after it creates and links the spec.
                           #   done             — set by a HUMAN only, after Gate 4 (Release).
                           #   rejected/on-hold — set by a HUMAN only.
version: 0.1               # Bump minor (0.2, 0.3…) on each review round; bump major (1.0) on approval. Record in §16.
owner: <name>              # Required. Human accountable for Gate 1. The agent never fills this in.
created: <YYYY-MM-DD>      # Set once at creation.
last_updated: <YYYY-MM-DD> # Update on every edit.
spec: null                 # Path to docs/specs/<id>_spec.md. Leave null until the agent creates the spec after Gate 1.
related_docs:              # Project docs this intent relies on. Editable default list; add, remove or rename as the project requires.
  - CLAUDE.md
  - docs/ARCHITECTURE.md
  - docs/DOMAIN.md
depends_on: []             # intent_ids that must reach a given status first, e.g. [<id>]. Empty list if none.
---

# <Intent Name> — Intent

<!--
PIPELINE
  INTENT (what/why) ─[Gate 1: Intent]→ SPEC (how) ─[Gate 2: Spec]→ PLAN (steps) ─[Gate 3: Plan]→ IMPLEMENTATION ─[Gate 4: Release]→ DONE

TEMPLATES
  docs/templates/intent_template.md
  docs/templates/spec_template.md
  docs/templates/plan_template.md

HOW TO USE
  1. Copy this file to docs/intents/<id>_intent.md and fill in every section. Status: draft.
  2. When complete, set status: intent-review and request Gate 1 review.
  3. Once a human sets status: intent-approved, the agent creates docs/specs/<id>_spec.md, links it in `spec:`, and sets status: in-delivery.
  4. A human sets status: done after Gate 4 (Release).

RULES FOR AUTHORS
  - Every section is required. Do not delete a section; write "None" or "N/A — <reason>".
  - Replace every <placeholder>.
  - Delete each guidance comment once its section is filled in.
-->

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. -->

| Intent status | What the agent may do |
|---|---|
| `draft` / `intent-review` | Help write and refine this intent. Do not create a spec. Do not write code. |
| `intent-approved` | Create `docs/specs/<id>_spec.md`, link it in `spec:`, set status `in-delivery`. Do not edit §§1–13. |
| `in-delivery` | Read-only, except §14 (Open questions and decisions) and §16 (Change log). |
| `done` / `rejected` / `on-hold` | No changes. |

1. Never approve Gate 1. Never set `intent-approved` or `done`. Never fill in an approver, a decision or an `owner`.
2. Write what and why only. No implementation detail: no design, technology, data structures or code.
3. Any change to scope, a business rule or an acceptance criterion comes back to this intent: record it in §14, then set status `intent-review`.
4. Never invent requirements. Where this intent is silent, apply §9; if that is not enough, raise a question in §14 with your best matching assumption, and mark the assumption wherever it is used.
5. **Assume visibly, never silently** (constitution.md §5). If anything is unclear, missing or conflicting, raise an open question with your best matching assumption (status `assumed`) and carry on. Stop only for the cases in constitution.md §5.3, which stay `open`.

## 1. Summary

<!-- One line per row. Priority: P0 = must have now, P1 = next, P2 = later. Size: S | M | L (relative effort). Delete this comment once this section is filled in. -->

| Field | Value |
|---|---|
| Problem | <What is wrong or missing today, and for whom.> |
| Outcome | <What is true once this is delivered.> |
| Priority | <P0 \| P1 \| P2> |
| Size | <S \| M \| L> |

## 2. Primary objective

<!-- One objective. Make it measurable where possible: metric, baseline, target. Delete this comment once this section is filled in. -->

<Single objective. E.g. "<metric> moves from <baseline> to <target>".>

## 3. Target persona

<!-- One Primary row is required. Add Secondary rows or write "None". Delete this comment once this section is filled in. -->

| Type | Actor | Role | Goal | What they already know |
|---|---|---|---|---|
| Primary | <actor> | <role> | <goal> | <existing knowledge or skills> |
| Secondary | <actor> | <role> | <goal> | <existing knowledge or skills> |

## 4. Context and current state

<!-- Describe what exists today. Cite project docs by path and existing rules by ID (e.g. BR<n> from another intent). State explicitly what does NOT exist yet. Delete this comment once this section is filled in. -->

| Aspect | Current state | Source |
|---|---|---|
| <aspect> | <what exists today> | <doc path or rule ID> |
| Does not exist yet | <capability that is absent> | <doc path or "verified absent"> |

## 5. Scope

<!-- Every item gets an ID. Nothing may appear in both 5.1 and 5.2. Delete this comment once this section is filled in. -->

### 5.1 In scope

| ID | Item |
|---|---|
| S1 | <capability included in this intent> |

### 5.2 Out of scope

| ID | Item | Owner or reason |
|---|---|---|
| O1 | <capability explicitly excluded> | <where it is handled, or why it is excluded> |

## 6. Inputs and preconditions

<!-- Inputs the user or another system provides. Validation rules are business rules, not technical formats. Delete this comment once this section is filled in. -->

| Input | Required | Business validation rule | Source |
|---|---|---|---|
| <input> | <Yes \| No> | <rule, or BR ID> | <who or what provides it> |

**Preconditions**

- <What must already be true before the flows in §7 can start.>

## 7. Expected behavior (user view)

<!-- Numbered flows from the user's point of view. No implementation detail. Reference S, BR and AC IDs where useful. Delete this comment once this section is filled in. -->

**Flow 1: <flow name>**

1. <User action.>
2. <What the user sees or what happens.>

**Flow 2: <flow name>**

1. <User action.>
2. <What the user sees or what happens.>

## 8. Business rules

<!-- One checkable sentence per rule. Use "must", "must not", "only". Delete this comment once this section is filled in. -->

| ID | Rule |
|---|---|
| BR1 | <One checkable sentence.> |

## 9. Missing context, edge cases and fallbacks

<!-- Keep every pre-filled row. Fill in the expected behavior, or write "N/A — <reason>". Add rows as needed. Delete this comment once this section is filled in. -->

| Situation | Expected behavior | Related IDs |
|---|---|---|
| Invalid input | <behavior> | <BR/AC IDs> |
| Missing permission | <behavior> | <BR/AC IDs> |
| Wrong state or conflict | <behavior> | <BR/AC IDs> |
| Dependency unavailable | <behavior> | <BR/AC IDs> |
| Duplicate action | <behavior> | <BR/AC IDs> |
| This intent is silent or ambiguous | Follow the project docs (`related_docs`). If following them would change scope, a business rule or an acceptance criterion, record it in §14 and set status `intent-review`. | §14 |

## 10. Constraints

<!-- Business, legal, time or compatibility limits. Not implementation choices. Delete this comment once this section is filled in. -->

| Level | Constraint |
|---|---|
| Must | <hard constraint> |
| Should | <preferred constraint> |

## 11. User-facing messages

<!-- Exact wording the user sees, one row per situation. Cover the §9 rows that show a message. Delete this comment once this section is filled in. -->

| Situation | Message shown |
|---|---|
| <situation> | "<exact message>" |

## 12. Acceptance criteria

<!-- Each criterion is binary (pass/fail) and testable. Continue the project-wide AC numbering: start from the next unused AC-n. Keep the regression row. Delete this comment once this section is filled in. -->

| ID | Criterion | Covers |
|---|---|---|
| AC-<n> | Given <context>, when <action>, then <observable result>. | <S/BR IDs> |
| AC-<n+1> | Regression: existing behavior described in §4 still works unchanged. | §4 |

## 13. Test evaluation cases

<!-- At least two cases. "Fail if" states what makes the case fail. Delete this comment once this section is filled in. -->

| Case | Setup | Input | Ideal output | Fail if | Covers |
|---|---|---|---|---|---|
| 1 | <starting state> | <input or action> | <expected result> | <failure condition> | <AC IDs> |
| 2 | <starting state> | <input or action> | <expected result> | <failure condition> | <AC IDs> |

---

## GATE 1 — Intent approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status intent-approved. -->

**Approver checklist**

- [ ] Problem, objective and persona are correct (§§1–3).
- [ ] Scope is complete, and in-scope and out-of-scope items do not overlap (§5).
- [ ] Every acceptance criterion is binary and testable (§12).
- [ ] Edge cases and fallbacks are defined (§9).
- [ ] No `open` blocking question in §14 (constitution.md §5.3); every `assumed` question in §14 is reviewed. Approving accepts each assumption unless it is overridden in Notes, and the agent then records it as `answered` ("Assumption accepted at Gate 1").

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☐ Approved ☐ Changes requested ☐ Rejected | <name> | <YYYY-MM-DD> | <notes> |

On approval the human sets status: `intent-approved`.

---

## 14. Open questions and decisions

<!-- Add a row for every unresolved question or decision (constitution.md §5). The agent may add rows at any status except done, rejected or on-hold. The agent records its best matching assumption in the Answer column, sets Status to `assumed`, cites the ID in each section that relies on it, and carries on. Only a question listed in constitution.md §5.3 (story identity, approvals, destructive or outward-facing actions, data exposure, new dependencies, completed stories) stays `open` and stops the work it affects. An assumption is not an answer: only the owner answers, or a gate approval accepts it. Delete this comment once this section is filled in. -->

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | <question> | <what it affects> | <blocking \| non-blocking: reason> | <name or Agent> / <YYYY-MM-DD> | <product owner> | <open \| assumed \| answered \| closed> | <for assumed: "Assumed by agent: <assumption> (<YYYY-MM-DD>)"; for answered: the owner's answer and date> |

## 15. Glossary

<!-- Define every term a reader outside the team might not know. Write "None" if there are none. Delete this comment once this section is filled in. -->

| Term | Meaning |
|---|---|
| <term> | <plain-language definition> |

## 16. Change log

<!-- One row per status change or review round. Newest last. -->

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| <YYYY-MM-DD> | 0.1 | → draft | <name> | Created |
