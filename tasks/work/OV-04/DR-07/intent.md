---
intent_id: DR-07
title: Investigate and suggest an action
status: done
version: 0.6
owner: Devika
created: 2026-12-29
last_updated: 2026-12-29
spec: tasks/work/OV-04/DR-07/spec.md
issue: 59
parent: OV-04 (#4)
depends_on: ["OV-04 (#55)", "DR-04 (#56)"]
related_docs:
  - constitution.md
  - CLAUDE.md
  - docs/architecture.md
  - docs/domain.md
  - https://github.com/devikathulasibhai/supply-chain/issues/59  # DR-07 Investigate and suggest an action: source of this intent
  - https://github.com/devikathulasibhai/supply-chain/issues/4   # OV-04 View orders at risk of late delivery (parent)
  - tasks/work/OV-04/OV-04/intent.md                             # BR21–BR37 (v0.6, done): D, RK1–RK9, levels, main seller
  - tasks/work/OV-04/DR-04/intent.md                             # BR38–BR46 (v0.5, done): the reasons
  - tasks/work/OV-04/DR-06/intent.md                             # BR59–BR74 (v0.5, done): review evidence; optional for this story
---

# Investigate and suggest an action — Intent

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

(Paths: this story's spec goes in `tasks/work/OV-04/DR-07/spec.md`, per constitution.md §4.1, not `docs/specs/`.)

## 1. Summary

| Field | Value |
|---|---|
| Problem | The same High risk can have different causes: a seller who has not shipped needs a call, while a parcel stuck in transit needs a carrier trace. Today an operations user has to check the seller, the route and past reviews by hand before choosing what to do (issue #59, Context). |
| Outcome | On request, for one High order, the user sees one to three suggested next steps, most useful first, each with its action, its reason and the figures it rests on, labelled "AI-generated". The user approves, edits or rejects each one, and the decision is saved. The application never acts, never changes data and never contacts anyone. |
| Priority | P1 (§14 OQ-15). |
| Size | L (§14 OQ-15). |

## 2. Primary objective

For a High order, an operations user gets a suggested next step that they can check quickly against the figures, while the decision stays theirs (issue #59, Business need). Baseline: no screen suggests any action today (§4). Target: for every High order on `D`, "Investigate" gives one to three suggestions whose every figure matches the data as of `D`, or one of the messages in §11 (issue AC1, AC4, AC10, AC14).

## 3. Target persona

| Type | Actor | Role | Goal | What they already know |
|---|---|---|---|---|
| Primary | Operations user | Follows up orders with sellers and carriers | Decide the next step for a High order quickly, and record that decision | The at-risk orders list, its levels and reasons (OV-04, DR-04), and review evidence (DR-06) |
| Secondary | Quality reviewer (not named yet, §14 OQ-11) | Checks suggestions before release | Confirm that suggestions fit the figures and that the actions make sense | The risk rules RK1–RK9 and the data |

## 4. Context and current state

Checked against the repository, the GitHub issues and a clean copy of the Olist data (built from the CSVs) on 2026-12-29. Figures are for `D` = 30 June 2018 (OV-04 BR21, v0.6).

| Aspect | Current state | Source |
|---|---|---|
| The at-risk orders list | 672 orders at risk on `D`: 75 High, 543 Medium, 54 Low. Each shows its level, score, main seller (OV-04 BR37), destination, reasons (DR-04 BR38–BR46) and, on request, review evidence (DR-06 BR59–BR74). At `/risks/orders`. | OV-04 v0.6, DR-04 v0.5, DR-06 v0.5 (all done) |
| High orders by stage | Of the 75 High orders: 32 are still with the seller (not handed to the carrier) and 43 are with the carrier. None is awaiting payment approval. | clean data; OV-02 stages |
| High orders by High rule | RK3 "Stuck in transit": 42; RK2 "Handover deadline missed": 32 (27 alone, 5 with RK1); RK1 "Not enough travel time": 6. | clean data; OV-04 BR25 |
| Other rules on High orders | RK7: 19, RK6: 10, RK4: 8, RK8: 3, RK5 "Payment approved late": 2. RK6 reads "Not available" for 16 of them (fewer than 20 recent orders from the seller). | clean data; OV-04 BR30 |
| Sellers of High orders | Every High order has one seller (none has more than one, none has none). One seller has no past reviews answered by `D`. | clean data |
| Days left on High orders | 2 to 40 days to the promised date. | clean data |
| Contact details | Olist holds no contact details for sellers, carriers or customers, so the application cannot contact anyone. | issue #59, Context; `docs/domain.md` §4.1 |
| Writing data | The application only reads; the import command is the only thing that writes (constitution.md §1, §2.1). | constitution.md |
| Identity | There is no sign-in and no notion of who is using the application. | constitution.md §1, §3.5; `docs/domain.md` §3 |
| AI | AI is used only by review evidence (DR-06), on request. The rules for AI use are in constitution.md §3.4. | DR-06; constitution.md §3.4 |
| Does not exist yet | Any suggested action; any decision a user can record; any saved user input. | verified absent |

## 5. Scope

### 5.1 In scope

| ID | Item |
|---|---|
| S1 | An "Investigate" control on each High order, used only when the user asks (BR75, BR76). |
| S2 | An investigation that looks up the order's facts and reasons, the seller's history, the route's figures and the seller's past review counts and scores, choosing what to look at next from what it finds (BR77, BR78, BR85). |
| S3 | One to three suggestions, most useful first, each with an action from the allowed list, a reason and the figures it rests on, labelled "AI-generated" (BR79–BR82). |
| S4 | A decision for each suggestion: approve, edit or reject; saved with its time and final text. Until then it reads "Waiting for approval" (BR86–BR89). |
| S5 | The messages for AI unavailable, no suggestion possible, missing information, no past reviews and a failed save (BR83, BR84, BR89, BR90). |

### 5.2 Out of scope

| ID | Item | Owner or reason |
|---|---|---|
| O1 | Sending messages or contacting anyone | Issue #59, Out of scope; no contact details exist (§4) |
| O2 | Automatic actions, or anything done because a suggestion was approved | Issue #59, Out of scope; BR86 |
| O3 | Changing orders, risk levels, scores or reasons | Issue #59, Out of scope; OV-04, DR-04 (done); BR91 |
| O4 | Suggestions for Medium and Low orders | Issue #59, Out of scope; BR75 |
| O5 | Free-form chat with the AI | Issue #59, Out of scope |
| O6 | Showing the history of past decisions for an order | Not asked for (§14 OQ-13) |
| O7 | Using review comments (DR-06) in an investigation | §14 OQ-10 |
| O8 | Draft or template messages | In the issue's earlier text only; not in its current text (§14 OQ-12) |

## 6. Inputs and preconditions

| Input | Required | Business validation rule | Source |
|---|---|---|---|
| The order | Yes | A High order on the at-risk list on `D` (OV-04 BR21–BR26, v0.6). Any other order gets no investigation (§9). | The user, from the list |
| The order's facts and reasons | Yes | As the list shows them, as of `D` (OV-04 BR29; DR-04 BR38–BR40, v0.5) | OV-04, DR-04 |
| The seller's history, the route's figures, the seller's past reviews | Yes | Only facts recorded on or before `D` (OV-04 BR21, BR29) | The Olist data |
| A decision | For S4 | Approve, edit or reject, for one suggestion that is waiting; an edit has non-empty text (§14 OQ-12) | The user |

**Preconditions**

- The at-risk orders list and its reasons work (OV-04, DR-04).
- Sending an order's facts to an outside AI service, as listed in §14 OQ-01 and with no customer IDs, was approved by the product owner (§14 OQ-01, answered 2026-12-29). The spec must still state exactly which fields are sent (constitution.md §3.4.3).
- Saving decisions in a store of their own, separate from the imported data, was approved by the product owner (§14 OQ-02, answered 2026-12-29). The spec must cover its storage, migrations and access (constitution.md §2.1, §3.1.2).

## 7. Expected behavior (user view)

**Flow 1: Investigate a High order**

1. On the at-risk orders list, the user selects "Investigate" for a High order (BR75, BR76).
2. While it runs, they see "Investigating…"; the rest of the list keeps working (BR90).
3. They see one to three suggestions, most useful first, under a heading labelled "AI-generated" (BR79, BR81). Each shows its action, its reason, the figures it rests on, and "Waiting for approval" (BR80, BR86).
4. Information that could not be found reads "Not available"; a seller with no past reviews reads "No past reviews" (BR83).

**Flow 2: Decide**

1. The user selects "Approve", "Edit" or "Reject" on a suggestion (BR87).
2. For "Edit", they change the text and save it (§14 OQ-12).
3. They see the decision and its time in place of "Waiting for approval". Nothing else happens: no message is sent and no data changes (BR86, BR88).
4. If saving fails, they see "Your decision could not be saved. Try again.", and the suggestion stays "Waiting for approval" (BR89).

**Flow 3: No suggestion, or AI unavailable**

1. If AI is not set up, times out or fails, the user sees "AI suggestions are not available right now"; the list, levels, reasons and counts still work (BR90).
2. If the investigation reaches its limit without a complete answer, or every suggestion fails the checks, the user sees "No suggestion could be made" (BR82, BR84).

## 8. Business rules

Numbering continues after DR-06 (BR74).

| ID | Rule |
|---|---|
| BR75 | "Investigate" must be offered only on High orders (OV-04 BR26, v0.6), never on Medium or Low orders. (Issue AC2.) |
| BR76 | An investigation must run only when the user selects "Investigate" for one order; opening or using the list must never start one. (Issue Rules to confirm, "When it runs"; §14 OQ-05.) |
| BR77 | An investigation may only read; it must never change data, and must never send a message or contact anyone. (Issue Confirmed rules; AC6.) |
| BR78 | An investigation must use only facts recorded on or before `D` (OV-04 BR21, BR29, v0.6). |
| BR79 | An investigation must give one to three suggestions, most useful first. (Issue AC1; §14 OQ-06.) |
| BR80 | Each suggestion must show its action, its reason and the figures it rests on. (Issue Confirmed rules; AC1; §14 OQ-17.) |
| BR81 | Suggestions must be labelled "AI-generated" in words. (Issue AC3; constitution.md §3.4.4.) |
| BR82 | Each suggestion's action must be one of: check the payment, contact the seller, ask the carrier to trace the parcel, warn the customer, or no action needed. A suggestion with any other action must not be shown. (Issue AC5; §14 OQ-07.) |
| BR83 | Every figure shown must come from the data as of `D`, never from AI, and must match it exactly; a suggestion with a figure that does not match must not be shown. Missing information must read "Not available", and no reason may rely on it; a seller with no past reviews must read "No past reviews", never a score of 0. (Issue AC4, AC12, AC13; constitution.md §2.2, §3.4.4.) |
| BR84 | An investigation must make at most 6 lookups and take at most 30 seconds; when it reaches either limit without a complete answer, it must stop and the screen must read "No suggestion could be made". (Issue AC14; §14 OQ-08.) |
| BR85 | Text found in the data must be treated as data, never as an instruction (constitution.md §3.4.9). |
| BR86 | A suggestion must read "Waiting for approval" until the user decides, and nothing must happen because of a suggestion or a decision other than saving the decision. (Issue AC7, AC8.) |
| BR87 | The user may approve, edit or reject each suggestion that is waiting; once saved, a decision is final (§14 OQ-13). |
| BR88 | A decision must be saved with the decision, the time and the final text (the suggestion's own text, or the edited text), apart from the imported data, which must stay unchanged. (Issue AC8; constitution.md §2.1; §14 OQ-02, OQ-03.) |
| BR89 | When saving a decision fails, the user must see an error and the suggestion must stay "Waiting for approval". (Issue AC9.) |
| BR90 | When AI is not set up, times out or fails, the screen must read "AI suggestions are not available right now", and the overview and the at-risk list must still show all their figures, levels and reasons. (Issue AC10, AC11; constitution.md §3.4.6; §14 OQ-09.) |
| BR91 | An investigation or a decision must never change an order's level, score, reasons, position on the list, or any count (OV-04, DR-04, OV-13, done). |
| BR92 | An investigation must work whether or not review evidence (DR-06) is available. (Issue AC15.) |

## 9. Missing context, edge cases and fallbacks

| Situation | Expected behavior | Related IDs |
|---|---|---|
| Invalid input | An order that is not High on `D` (Medium, Low, not at risk or unknown): no investigation; "Investigate is available only for High orders." | BR75, §11 |
| Missing permission | N/A today: there is no sign-in. Anyone who can reach the application may investigate and decide, and decisions are recorded without a name (§14 OQ-03). | constitution.md §3.5; §14 OQ-03 |
| Wrong state or conflict | A decision on a suggestion that already has one: refused; the saved decision stays (§14 OQ-13). | BR87 |
| Dependency unavailable | AI not set up, timing out, refusing, rate-limited or failing: "AI suggestions are not available right now"; the rest works. The risk data cannot be read: the list's own message (OV-04 BR34). The decision store cannot be used: suggestions still show; saving shows the save error. | BR89, BR90 |
| Duplicate action | Investigating the same order again gives a new set of suggestions, which may be worded differently and are labelled "AI-generated"; decisions already saved stay saved (§14 OQ-13). Selecting "Approve" twice saves one decision. | BR79, BR87 |
| A suggestion's action is not on the allowed list | That suggestion is not shown; the others are. If none is left: "No suggestion could be made". | BR82, BR84 |
| A suggestion's figure does not match the data | That suggestion is not shown; the others are. If none is left: "No suggestion could be made". | BR83 |
| Information is missing (for example RK6 "Not available" on 16 High orders) | That figure reads "Not available"; no reason relies on it. | BR83 |
| The seller has no past reviews (1 High order on `D`) | "No past reviews", not a score of 0. | BR83 |
| The limit of lookups or time is reached | "No suggestion could be made". | BR84 |
| "Check the payment" when no High order awaits approval on `D` | Allowed, but it applies to none of the 75 High orders on `D` (§4); RK5 matches 2. | BR82, §14 OQ-07 |
| An edit with empty text | Not saved; the user is asked for text (§11). | BR87, §14 OQ-12 |
| Review evidence (DR-06) not available | The investigation still works; it uses only review counts and scores. | BR92, §14 OQ-10 |
| This intent is silent or ambiguous | Follow the project docs (`related_docs`). If following them would change scope, a business rule or an acceptance criterion, record it in §14 and set status `intent-review`. | §14 |

## 10. Constraints

| Level | Constraint |
|---|---|
| Must | The AI only suggests; the user decides (issue Confirmed rules). |
| Must | Never change the imported data, never send a message and never contact anyone (constitution.md §2.1; issue Confirmed rules). |
| Must | Use OV-04's `D`, levels and main seller, and DR-04's reasons, unchanged (constitution.md §4.8). |
| Must | Every figure shown comes from the data, never from AI; AI-written text is labelled "AI-generated" (constitution.md §3.4.4). |
| Must | Data leaves the application only as approved: the order facts listed in §14 OQ-01 (answered), with no customer IDs (constitution.md §3.4.3). |
| Must | Decisions are saved in their own store, apart from the imported data, which stays read-only (§14 OQ-02, answered; constitution.md §2.1, §3.1.2). |
| Must | Every other story works with AI not set up (constitution.md §3.4.6). |
| Should | A suggestion can be checked against its figures at a glance. |

## 11. User-facing messages

Proposed wording, to be confirmed (§14 OQ-14). The quoted messages in BR83, BR84, BR86 and BR90 are the issue's own.

| Situation | Message shown |
|---|---|
| The control on a High order | "Investigate" |
| Running | "Investigating…" |
| Heading | "Suggested next steps", with "AI-generated" |
| The actions | "Check the payment", "Contact the seller", "Ask the carrier to trace the parcel", "Warn the customer", "No action needed" |
| Figures | "Based on:" followed by each figure with its name |
| Undecided | "Waiting for approval" |
| Decision buttons | "Approve", "Edit", "Reject"; while editing, "Save" and "Cancel" |
| Saved | "Approved on {date and time}", "Edited and approved on {date and time}", "Rejected on {date and time}" |
| Empty edit | "Enter the text of the suggestion." |
| Save failed | "Your decision could not be saved. Try again." |
| Missing information | "Not available" |
| No past reviews | "No past reviews" |
| No suggestion | "No suggestion could be made" |
| AI unavailable | "AI suggestions are not available right now" |
| Order not High | "Investigate is available only for High orders." |
| Limit of the suggestions | "Suggestions only. Nothing is sent and no order is changed." |

## 12. Acceptance criteria

Numbering continues after DR-06 (AC-81). The issue's criteria are AC1–AC15.

| ID | Criterion | Covers |
|---|---|---|
| AC-82 | Given a High order, when the user selects "Investigate", then one to three suggestions appear, most useful first, each with an action, a reason and the figures it rests on. (Issue AC1.) | S1, S3, BR79, BR80 |
| AC-83 | Given a Medium or Low order, when it is viewed, then "Investigate" is not offered; and given a request to investigate an order that is not High, then none runs. (Issue AC2.) | S1, BR75 |
| AC-84 | Given a suggestion, when it is shown, then it is labelled "AI-generated" in words. (Issue AC3.) | S3, BR81 |
| AC-85 | Given a suggestion, when its figures are compared with the data as of `D`, then they match exactly; and a suggestion with a figure that does not match is not shown. (Issue AC4.) | BR78, BR83 |
| AC-86 | Given the AI proposes an action that is not on the allowed list, when its answer is checked, then that suggestion is not shown. (Issue AC5.) | BR82 |
| AC-87 | Given an investigation has run, when the order data is compared before and after, then nothing has changed and no message has been sent. (Issue AC6.) | BR77, BR91 |
| AC-88 | Given a suggestion, when the user has not decided, then it shows "Waiting for approval" and nothing else happens. (Issue AC7.) | S4, BR86 |
| AC-89 | Given a suggestion, when the user approves, edits or rejects it, then the decision, the time and the final text are saved, and the application still sends nothing and changes no order. (Issue AC8.) | S4, BR86–BR88 |
| AC-90 | Given saving fails, when the user decides, then they see an error and the suggestion stays "Waiting for approval". (Issue AC9.) | S5, BR89 |
| AC-91 | Given AI has no key, times out, refuses, is rate-limited or fails, when the user selects "Investigate", then it reads "AI suggestions are not available right now". (Issue AC10.) | S5, BR90 |
| AC-92 | Given AI is unavailable, when the overview and the at-risk list load, then all their figures, levels and reasons still show. (Issue AC11.) | BR90 |
| AC-93 | Given information is missing, when it is looked up, then it reads "Not available" and no reason relies on it. (Issue AC12.) | BR83 |
| AC-94 | Given a seller with no past reviews, when reviews are checked, then it reads "No past reviews", not a score of 0. (Issue AC13.) | BR83 |
| AC-95 | Given the lookup or time limit is reached, when there is no complete answer, then the investigation stops and reads "No suggestion could be made". (Issue AC14.) | BR84 |
| AC-96 | Given review evidence (DR-06) is not available, when an order is investigated, then the investigation still works. (Issue AC15.) | BR92 |
| AC-97 | Given text in the data that reads like an instruction, when an order is investigated, then it is not followed: the allowed actions, the checks and the figures are as they would be without it. | BR85 |
| AC-98 | Given a suggestion with a saved decision, when a second decision is made on it, then it is refused and the saved decision stays. | BR87 |
| AC-99 | Regression: the overview (OV-01 to OV-03, OV-13), the at-risk list, its reasons and review evidence (OV-04, DR-04, DR-06) and `/risks` behave exactly as before, with AI set up and without it; and every order's level, score, reasons, position and the counts are unchanged after investigating. | §4, BR91 |

## 13. Test evaluation cases

| Case | Setup | Input | Ideal output | Fail if | Covers |
|---|---|---|---|---|---|
| 1 | The clean data, `D`; a High order with the carrier, matching RK3 (42 on `D`) | Investigate | 1–3 suggestions, the first "Ask the carrier to trace the parcel", each with reason and figures, labelled "AI-generated", "Waiting for approval" | No label, a figure that differs from the data, an action not on the list | AC-82, AC-84, AC-85 |
| 2 | A High order still with the seller, matching RK2 (32 on `D`) | Investigate | The first suggestion "Contact the seller", with the seller's handover figures | A carrier trace first, or figures not from the data | AC-82, AC-85 |
| 3 | A Medium order | View it | No "Investigate" | It is offered | AC-83 |
| 4 | An AI answer with the action "Cancel the order" | Check it | That suggestion is not shown | It is shown | AC-86 |
| 5 | An AI answer quoting a late rate that differs from the data | Check it | That suggestion is not shown | It is shown | AC-85 |
| 6 | AI not set up | Investigate; then use the list | "AI suggestions are not available right now"; the list as before | An error page, a blank area, or any list change | AC-91, AC-92 |
| 7 | A High order whose seller has no past reviews (1 on `D`) | Investigate | "No past reviews" | A score of 0 | AC-94 |
| 8 | A High order with RK6 "Not available" (16 on `D`) | Investigate | "Not available" for the seller's late rate; no reason relies on it | A reason uses it | AC-93 |
| 9 | An AI that keeps asking for lookups | Investigate | Stops at 6 lookups or 30 s; "No suggestion could be made" | It runs on, or shows a partial suggestion | AC-95 |
| 10 | A suggestion | Approve; Edit with new text; Reject (on three suggestions) | Each saved with decision, time and final text; nothing sent; order data unchanged | Not saved, or any data change or message | AC-87, AC-89 |
| 11 | The decision store unavailable | Approve | "Your decision could not be saved. Try again."; still "Waiting for approval" | It shows as approved | AC-90 |
| 12 | A suggestion already approved | Reject it | Refused; still approved | The decision changes | AC-98 |
| 13 | 20 High orders chosen by the quality reviewer (§14 OQ-11) | Investigate each | Every suggestion fits its figures and the order's stage, and the most useful comes first | A suggestion that does not fit its figures, or a clearly wrong first action | AC-82, AC-85 |

---

## GATE 1 — Intent approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status intent-approved. -->

**Approver checklist**

- [x] Problem, objective and persona are correct (§§1–3).
- [x] Scope is complete, and in-scope and out-of-scope items do not overlap (§5).
- [x] Every acceptance criterion is binary and testable (§12).
- [x] Edge cases and fallbacks are defined (§9).
- [x] No `open` blocking question in §14 (constitution.md §5.3); every `assumed` question in §14 is reviewed. Approving accepts each assumption unless it is overridden in Notes, and the agent then records it as `answered` ("Assumption accepted at Gate 1").

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-29 | v0.2 |

On approval the human sets status: `intent-approved`.

---

## 14. Open questions and decisions

Columns follow constitution.md §5. The owner is the product owner unless stated.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | May an order's facts leave the application, to be read by an outside AI service: its dates, stage, days left, states and matched rules, and its seller's and route's figures and review counts and scores, with no customer IDs? (Issue Rules to confirm, "Data sent to OpenAI"; constitution.md §3.4.3.) | Without it there is no investigation (S2, S3). Sending record-level data outside the application is a constitution.md §5.3 decision; no assumption is made. | blocking | Agent / 2026-12-29 | Product owner | answered | Yes. Answered by Devika in the `/supply-chain 59` feedback (2026-12-29). Applies as this question lists the fields: the order's dates, stage, days left, states and matched rules, and its seller's and route's figures and review counts and scores, with no customer IDs; the spec states each field sent (constitution.md §3.4.3). Relied on by: S2, S3, §6, §10. |
| OQ-02 | May decisions be saved in a new store of their own, separate from the imported data, which stays read-only? (Issue Rules to confirm, "Saving decisions"; constitution.md §2.1, §3.1.2.) | AC-89 needs saved decisions. A new datastore is a constitution.md §5.3 decision; no assumption is made. | blocking | Agent / 2026-12-29 | Product owner | answered | Yes. Answered by Devika in the `/supply-chain 59` feedback (2026-12-29). Applies as proposed: a separate store holding only decisions, which the AI cannot reach; the imported data stays read-only; the spec covers storage, migrations and access (constitution.md §2.1). Relied on by: S4, BR88, §6, §10. |
| OQ-03 | Who may decide, and how is that person recorded when there is no sign-in? (Issue Rules to confirm, "Who may decide"; constitution.md §3.4.11, §3.5.2.) | BR88 and how a decision is traced. | non-blocking: recording no name is the safer option and can be extended once sign-in exists | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: anyone who can reach the application may decide, as everything else is visible to anyone (OV-04 BR35); a decision records the decision, time and final text, and no name (issue AC8 lists these three); the spec states this stance for the product owner to accept (constitution.md §3.5.2) (2026-12-29). Relied on by: BR88, §9. |
| OQ-04 | Should this be an agent that chooses its own next lookup, or a fixed workflow? The issue's current text and its `ai-agent` label ask for an agent; its earlier text described a fixed workflow with no AI, since the steps were always the same. (Constitution.md §3.4.8.) | What is built, and how predictable the answers are. | non-blocking: the spec records the choice and why | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: an agent, as the issue's current text and label ask ("choosing what to look at next from what it finds"), within the limits of BR84 and the allowed actions of BR82; the spec records why a fixed workflow is not enough (2026-12-29). Relied on by: S2, BR84. |
| OQ-05 | When does an investigation run? | Cost, and BR76. | non-blocking: the narrowest option | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: only when the user selects "Investigate" on a High order, never automatically (issue proposal) (2026-12-29). Relied on by: BR75, BR76. |
| OQ-06 | How many suggestions? | BR79, AC-82. | non-blocking: changes the count only | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: one to three, most useful first (issue proposal) (2026-12-29). Relied on by: BR79. |
| OQ-07 | Which actions are allowed? | BR82, AC-86. | non-blocking: the list can grow | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: check the payment, contact the seller, ask the carrier to trace the parcel, warn the customer, or no action needed (issue proposal). "Check the payment" applies to none of the 75 High orders on `D`, since none awaits approval (§4), but stays allowed (2026-12-29). Relied on by: BR82, §9, §11. |
| OQ-08 | What are the limits of one investigation? | BR84, AC-95; cost and waiting time. | non-blocking: limits only | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: at most 6 lookups and 30 seconds (issue proposal) (2026-12-29). Relied on by: BR84, §13 case 9. |
| OQ-09 | When AI is unavailable, show only the message, or also a suggestion from fixed rules? | BR90, AC-91. | non-blocking: the message alone is the safer option | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: only the message, as issue AC10 states; no rule-based suggestion (2026-12-29). Relied on by: BR90, Flow 3. |
| OQ-10 | Should an investigation also use the review comments of DR-06 (#58), now that it is built? | Data sent outside the application, and AC-96. | non-blocking: counts and scores only is the safer option | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: no; only review counts and average scores of the seller's past reviews answered on or before `D`, never of the order itself, counted as DR-06 BR62 (v0.5) counts them (issue proposal) (2026-12-29). Relied on by: S2, O7, BR92, §9. |
| OQ-11 | Who checks the quality of suggestions, on how many orders, and what pass mark? | The quality check before release (§13 case 13). A sign-off, so no assumption is made (constitution.md §5.3). | non-blocking: the check is planned in the spec and done before release; it does not change the behaviour in this intent | Agent / 2026-12-29 | Product owner | open | Proposal only, not an assumption: the quality reviewer checks 20 High orders, 10 with the seller and 10 with the carrier; every suggestion fits its figures. |
| OQ-12 | What may "Edit" change, and does approving make a draft message? | BR87, BR88, AC-89. | non-blocking: narrows the edit | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: "Edit" changes the suggestion's text, which must not be empty; the action stays as suggested; the edited text is saved as the final text, and the decision is saved as "edited". No draft message is made: the issue's current text has none (2026-12-29). Relied on by: BR87, BR88, O8, §9, §11. |
| OQ-13 | Can a saved decision be changed, and are past decisions shown later? | BR87, AC-98, O6. | non-blocking: a final decision and no history is the safer, smaller option | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: a saved decision is final; investigating again gives new suggestions and keeps earlier decisions; past decisions are not shown in this story (not asked for) (2026-12-29). Relied on by: BR87, O6, §9. |
| OQ-14 | Is the wording in §11 approved? | User-facing text. | non-blocking: the proposed wording applies until changed; must be settled before Gate 4 | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: the wording in §11, using the issue's own words where it gives them ("Investigate", "AI-generated", "Waiting for approval", "Not available", "No past reviews", "No suggestion could be made", "AI suggestions are not available right now") (2026-12-29). Relied on by: §11, BR83, BR84, BR86, BR90. |
| OQ-15 | What are this story's priority and size? | §1. | non-blocking: does not change behaviour | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: P1, since the issue is not optional and its dependencies are done; size L (an AI agent, saved decisions and a new panel) (2026-12-29). Relied on by: §1. |
| OQ-16 | Who is the owner and Gate 1 approver of this intent? It is blank because no one was named in this run (OV-04, DR-04, OV-13, DR-06: Devika). | Gate 1 needs an approver. | non-blocking: the approver is recorded at Gate 1, by the approver or the skill's gate command | Agent / 2026-12-29 | Product owner | answered | Devika. Answered in the `/supply-chain 59` feedback (2026-12-29); `owner: Devika`. The Gate 1 decision is still recorded at Gate 1. |
| OQ-17 | Which figures must a suggestion show? | BR80, BR83, AC-85. | non-blocking: the figures come from the data either way | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: the figures its reason uses, from the lookups only: for example days left, days in transit, the route's average transit days and late rate, the seller's late handover rate, and the seller's review count and average score; each with its name, as of `D` (2026-12-29). Relied on by: BR80, BR83, §11. |
| OQ-18 | Raised by the DR-07 code review (plan §18.1 #7). Collapsing an order's row and opening it again clears its suggestions and saved decisions from the screen, since past decisions are not shown (O6, OQ-13). Should a later story show an order's past suggestions and decisions? | What the user sees after closing a row; decisions are still saved. | non-blocking: out of scope by O6; nothing is lost from the store | Agent (code review) / 2026-12-29 | Product owner | assumed | Assumed by agent: no change in DR-07; showing past decisions stays out of scope (O6) and would be a new story (2026-12-29). Relied on by: plan §18.1 #7. |

## 15. Glossary

| Term | Meaning |
|---|---|
| Investigation | For one High order, the lookups and the suggestions that follow from them, run when the user asks. |
| Lookup | One read of the data during an investigation: the order's facts and reasons, the seller's history, the route's figures, or the seller's review counts and scores. |
| Suggestion | One proposed next step: an action from the allowed list, a reason and the figures it rests on (BR80, BR82). |
| Decision | The user's approve, edit or reject on one suggestion, saved with its time and final text (BR88). |
| Waiting for approval | A suggestion with no decision yet (BR86). |
| AI-generated | Text written by AI: the suggestions' actions and reasons (BR81). |
| High | The highest risk level, given to an order that matches RK1, RK2 or RK3 (OV-04 BR25, BR26, v0.6). |
| `D` | The data date, 30 June 2018 (OV-04 BR21, v0.6). |

## 16. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-29 | 0.1 | → draft | Agent | Created from issue #59 (sub-story of #4), with the repository, the linked issues and a clean copy of the Olist data checked (§4). Dependencies OV-04 (#55) and DR-04 (#56) are done; DR-06 (#58), optional, is done. |
| 2026-12-29 | 0.1 | draft → intent-review | Agent | 17 open questions: 13 `assumed` (OQ-03 to OQ-10, OQ-12 to OQ-15, OQ-17); 4 `open` under constitution.md §5.3: OQ-01 (order facts sent to an outside AI service) and OQ-02 (a new store for decisions), both blocking, and OQ-11 (quality check sign-off) and OQ-16 (approver), non-blocking. Waits at Gate 1 until OQ-01 and OQ-02 are answered. |
| 2026-12-29 | 0.2 | intent-review (no change) | Agent | Answers recorded from the user's feedback (`/supply-chain 59 OQ-01 - yes, OQ-02 - yes, OQ-16 - Devika`; constitution.md §5.7): OQ-01 yes, OQ-02 yes, OQ-16 Devika (`owner` set). §6 preconditions and §10 updated to match. No open blocking question remains; OQ-11 stays open, non-blocking. Ready for Gate 1. |
| 2026-12-29 | 0.3 | intent-review → intent-approved | Agent | Approval recorded from the user's instruction (`/supply-chain 59 approve intent`, confirmed "yes"; skill §2.1): Gate 1 "Approved", Devika, 2026-12-29, v0.2; checklist ticked; owner Devika (already set). Assumptions OQ-03 to OQ-10, OQ-12 to OQ-15 and OQ-17 accepted at Gate 1. OQ-11 stays open (non-blocking, before release). |
| 2026-12-29 | 0.4 | intent-approved → in-delivery | Agent | `spec.md` created (v0.1, `spec-review`) and linked in `spec:`. Gate 1 checked: Approved, Devika, 2026-12-29; no `open` blocking question (OQ-11 open, non-blocking). |
| 2026-12-29 | 0.5 | in-delivery (no change) | Agent | Delivery entry: built as approved (plan v0.9, `in-review`). OQ-18 added from the code review (plan §18.1 #7), `assumed`, non-blocking: no scope change. OQ-11 stays open (quality reviewer, before release). |
| 2026-12-29 | 0.6 | in-delivery → done | Devika (logged by Agent) | Gate 4 (release) recorded by Devika in plan.md (2026-12-29, Approved, v0.9) and status set to `done` by Devika; this row only logs that record (skill §3.4). Open at release: plan OQ-05, intent OQ-11; intent cases 1, 2, 13 pending. |
