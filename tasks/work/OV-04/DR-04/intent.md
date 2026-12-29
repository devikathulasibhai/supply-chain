---
intent_id: DR-04
title: State the reason for the risk
status: done
version: 0.5
owner: Devika
created: 2026-12-29
last_updated: 2026-12-29
spec: tasks/work/OV-04/DR-04/spec.md
issue: 56
parent: OV-04 (#4)
depends_on: ["OV-04 (#55)"]
related_docs:
  - constitution.md
  - CLAUDE.md
  - docs/architecture.md
  - docs/domain.md
  - https://github.com/devikathulasibhai/supply-chain/issues/56  # DR-04 State the reason for the risk: source of this intent
  - https://github.com/devikathulasibhai/supply-chain/issues/4   # OV-04 View orders at risk of late delivery (parent)
  - https://github.com/devikathulasibhai/supply-chain/issues/30  # DR-04 Inspect an order and its risk factors (same ID; AC3, AC4 overlap: §14 OQ-02)
  - https://github.com/devikathulasibhai/supply-chain/issues/58  # DR-06, depends on this story
  - https://github.com/devikathulasibhai/supply-chain/issues/59  # DR-07, depends on this story for the reasons
  - tasks/work/OV-04/OV-04/intent.md                             # BR21–BR37 (v0.6, done): D, rules RK1–RK9, Not available
  - tasks/work/OV-04/OV-04/spec.md                               # at-risk orders list and its data (v0.5, done)
---

# State the reason for the risk — Intent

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

(Paths: this story's spec goes in `tasks/work/OV-04/DR-04/spec.md`, per constitution.md §4.1, not `docs/specs/`.)

## 1. Summary

| Field | Value |
|---|---|
| Problem | The at-risk orders list (OV-04, #55) shows each order's level, score and the names of the rules it matches, but not what is actually wrong in plain words. Two orders at the same level can need very different actions: a seller who hasn't shipped needs a call, while a stuck parcel needs a carrier trace (issue #56, Description). |
| Outcome | Every at-risk order shows a plain-language reason for each rule it matches, built from a fixed sentence filled with its own facts as of `D`. The list shows the main reason; expanding a row shows all reasons, most severe first, and what information is missing for any rule that cannot be worked out. No AI is used. |
| Priority | Not stated in the issue. It is the second sub-story of #4; DR-06 (#58) and DR-07 (#59) depend on it (§14 OQ-11). |
| Size | Not stated in the issue (§14 OQ-11). |

## 2. Primary objective

For every at-risk order on the list, an operations user can read in plain words why it is at risk, so that they know what is wrong and whom to contact. Baseline: today the list shows only rule names, such as "Handover deadline missed" (§4). Target: 100% of at-risk orders show at least one reason, and their reasons match their matched rules exactly (issue AC3).

## 3. Target persona

| Type | Actor | Role | Goal | What they already know |
|---|---|---|---|---|
| Primary | Operations user | Follows up orders with sellers and carriers | Know, for each at-risk order, what is wrong and whether to contact the seller or the carrier | The at-risk orders list and its rules (OV-04, #55); their sellers, routes and carriers |
| Secondary | None | — | DR-07 (#59) will use these reasons to suggest an action, for the same user. |

## 4. Context and current state

Checked against the repository, the GitHub issues and a clean copy of the Olist data (built from the CSVs; `data/olist.db` holds 20 extra demo orders) on 2026-12-29. Figures are for `D` = 30 June 2018 (OV-04 BR21, v0.6).

| Aspect | Current state | Source |
|---|---|---|
| Parent and dependency | #4 has five sub-stories. OV-04 (#55) is done (intent, spec and plan `done`, Gate 4 approved by Shruthy on v0.9); its code is on `feature/OV-04-55-at-risk-orders` and not yet merged into `develop`. #56 depends only on #55, so it may start. | `tasks/work/OV-04/OV-04/`; issue #56 "Depends on" |
| What the list shows today | For each at-risk order: level (word), score, promised date, days left, main seller (short ID, state, "+N more seller(s)"), destination, the names of its matched rules ("Risks"), and "Not available: <missing>" for each rule that cannot be worked out. Six filters, paging, page `/risks/orders`. | OV-04 intent BR35, BR37, BR30 (v0.6); OV-04 spec §6.2 (v0.5) |
| Rules and `D` | RK1–RK9 with severities, `D` = 30 June 2018, and "Not available" are owned by OV-04 and are not changed here. | OV-04 intent BR21, BR25, BR30 (v0.6) |
| At-risk orders on `D` | 672 of 1,717 eligible orders. 562 match one rule, 97 match two, 13 match three. In 46 orders, two or more matched rules share the top severity. 160 orders have at least one rule that reads "Not available". | clean data (queried) |
| Matches per rule on `D` | RK7 466, RK6 132, RK8 92, RK3 42, RK2 32, RK4 14, RK5 11, RK1 6, RK9 0. | clean data (queried) |
| Cases the issue's example sentences do not cover | RK5: all 11 matches are payments that were approved, but late; none is still waiting (the issue's sentence is about waiting). RK8: 83 of the 92 matches are a heavy item only, 9 a slow category only, none both (the issue's sentence is about the category). RK4: no order has 0 days left on `D`, but the rule allows it. RK1: with ordinary rounding, 2 of the 6 matches would read "needs about 5 more days, but only 5 are left". | clean data (queried); §14 OQ-04 to OQ-07 |
| Same ID elsewhere | Issue #30 ("DR-04: Inspect an order and its risk factors", open, under #26) uses the same ID. Its AC3 (factors strongest first) and AC4 (the fact behind each factor) overlap this story. The order details page stays in #30 (issue #56, Overlaps with). | GitHub #30; §14 OQ-02, OQ-12 |
| AI | Not used. The issue says no AI is used. | Issue #56 |
| Does not exist yet | Any reason sentence, any expandable row on the list. | verified absent |

## 5. Scope

### 5.1 In scope

| ID | Item |
|---|---|
| S1 | One fixed reason sentence per risk rule RK1–RK9, filled with the order's own facts as of `D` (BR39). |
| S2 | A reason for every rule an order matches, and for no other rule (BR38). |
| S3 | The main reason shown in each row of the at-risk orders list (BR40, BR44). |
| S4 | Expanding a row to see all its reasons, most severe first, and what is missing for any rule that cannot be worked out (BR40, BR42, BR44). |
| S5 | The same wording wherever a reason is shown (BR45). |

### 5.2 Out of scope

| ID | Item | Owner or reason |
|---|---|---|
| O1 | AI-written text | Issue #56, Out of scope; BR43 |
| O2 | Evidence from past reviews | DR-06 (#58) |
| O3 | Suggested actions | DR-07 (#59) |
| O4 | The order details page | #30 (issue #56, Out of scope) |
| O5 | Changing the rules, thresholds, `D`, levels, scores or ranking | OV-04 (#55), done (constitution.md §4.8) |
| O6 | Removing or changing anything the list already shows | OV-04 (#55), done; this story only adds (BR46; §14 OQ-08) |
| O7 | Changing issue #30 | Its own story (§14 OQ-02) |

## 6. Inputs and preconditions

| Input | Required | Business validation rule | Source |
|---|---|---|---|
| The at-risk orders, their matched rules and "Not available" results as of `D` | Yes | As defined by OV-04 BR21–BR37 (v0.6) | OV-04 (#55) |
| The facts behind each matched rule as of `D` (days left, days past the handover deadline, days in transit, the route's usual transit time, approval delay, the seller's late-handover share, the route's states, item weight, order volume) | Yes | Only facts recorded on or before `D` (OV-04 BR29, v0.6) | Olist data |

**Preconditions**

- OV-04 (#55) is done.
- The Olist dataset is loaded.

## 7. Expected behavior (user view)

**Flow 1: See why an order is at risk**

1. The user opens the at-risk orders page.
2. Each row shows the order's main reason: the first of its reasons in the order of BR40 (S3).
3. The user sees, for example, "Seller is 4 days past the handover deadline." and knows to contact the seller.

**Flow 2: See all reasons for an order**

1. The user expands a row, with a mouse or the keyboard (BR44).
2. They see every reason for that order, most severe first (BR40).
3. Below them, for each rule that cannot be worked out, they see "Not available: <the missing information>", and no invented reason for it (BR42).
4. They collapse the row again.

**Flow 3: Filters, paging and messages**

1. Filters, paging, ranking and every message on the page work exactly as in OV-04 (#55); each row still has its main reason (BR46).

## 8. Business rules

Rule numbers continue the project-wide numbering. Rules owned by OV-04 are linked, not copied.

| ID | Rule |
|---|---|
| BR38 | Every at-risk order must have exactly one reason for each rule it matches (OV-04 BR24–BR25, v0.6), and no reason for any rule it does not match. (Issue AC3.) |
| BR39 | Each reason must be the fixed sentence for its rule in the table below, filled with the order's own facts as of `D` (OV-04 BR21, BR29, v0.6). Proposed wording, from the issue's examples, with additions for the cases they do not cover (§14 OQ-01, OQ-05 to OQ-07). |
| BR40 | An order's reasons must be ordered by their rule's severity, High first, then by rule number, RK1 first (§14 OQ-03). The main reason is the first. |
| BR41 | Numbers in reasons must be whole numbers, except item weights, which have one decimal place. RK1's "more days" must be rounded up, so it is always more than the days left; every other number is rounded to the nearest whole number (§14 OQ-04). A count of 1 must read "1 day", never "1 days". (Issue AC4.) |
| BR42 | For a rule that reads "Not available" for an order (OV-04 BR30, v0.6), the expanded row must show "Not available: <the missing information>", and must never show a reason sentence for that rule. (Issue AC5.) |
| BR43 | Reasons must be built from the fixed sentences without AI, and must show whether or not an AI service is set up. (Issue AC6.) |
| BR44 | Each row of the list must show its main reason. Each row must have an expand control that shows and hides all its reasons, and that works with the keyboard. (Issue In scope; Technical notes.) |
| BR45 | Every screen that shows a reason must use the same wording for the same order. (Issue Technical notes.) |
| BR46 | Everything the list shows and does in OV-04 (#55) must stay as it is; this story only adds the reasons (constitution.md §4.8.2; §14 OQ-08). |

| Rule | Risk (OV-04 BR25) | Reason sentence | Facts used |
|---|---|---|---|
| RK1 | Not enough travel time | "Needs about {n} more days, but only {d} are left." With 1 day left: "…but only 1 is left." With 0 days left: "Needs about {n} more days, but it is due today." | n = the route's usual transit time minus the days already in transit, rounded up; d = days left |
| RK2 | Handover deadline missed | "Seller is {n} days past the handover deadline." | n = days from the earliest handover deadline of its items to `D` |
| RK3 | Stuck in transit | "In transit for {n} days. This route usually takes {m}." | n = days in transit; m = the route's usual transit days |
| RK4 | Promised date near | "Promised in {n} days." With 0 days left: "Promised today." | n = days left |
| RK5 | Payment approved late | Still waiting: "Payment has been waiting for approval for {n} days." Approved late: "Payment took {n} days to be approved." (§14 OQ-05) | n = days from purchase to approval, or to `D` while waiting |
| RK6 | Seller often ships late | "This seller handed over {p}% of recent orders late." | p = the main seller's share of late handovers in the 180 days before `D` (§14 OQ-09) |
| RK7 | Long distance | "Orders from {seller state} to {customer state} are often late." | the main seller's state and the destination state |
| RK8 | Slow category or heavy item | Slow category: "This product category is often delivered late." Heavy item: "An item in this order weighs {w} kg." Both: "This product category is often delivered late, and an item in this order weighs {w} kg." (§14 OQ-06) | w = the heaviest item's weight in kg |
| RK9 | Busy period | "Order volume was {p}% higher than usual when this order was placed." | p = orders per day over the 7 days up to the purchase date, compared with the 28 days before them |

## 9. Missing context, edge cases and fallbacks

| Situation | Expected behavior | Related IDs |
|---|---|---|
| Invalid input | N/A: the user enters nothing new. Filters behave as in OV-04. | BR46 |
| Missing permission | N/A today: there is no sign-in. Reasons are shown to anyone who can reach the app, like the list itself (OV-04 OQ-04, answered). The seller's late-handover share is new seller-level data (§14 OQ-09). | BR35 (OV-04), §14 OQ-09 |
| Wrong state or conflict | N/A: reasons are only shown for orders OV-04 lists as at risk. | BR38 |
| Dependency unavailable | When the order data cannot be read, the page shows OV-04's unavailable message only, with no reasons. | BR46; OV-04 BR34 |
| Duplicate action | Expanding an expanded row collapses it; the same order always gives the same reasons. | BR44, BR45 |
| Several reasons share the top severity (46 orders on `D`) | Ordered by rule number; the first is the main reason. | BR40, §14 OQ-03 |
| A rule that matched is also partly missing information | Cannot happen: a rule either matches, does not match, or reads "Not available" (OV-04 BR30). | BR38, BR42 |
| A day count or other number is 1 | "1 day", "1 is left". | BR41, AC-49 |
| 0 days left | RK4: "Promised today."; RK1: "…but it is due today." | BR39, BR41, §14 OQ-07 |
| No AI service set up | Every reason still shows. | BR43, AC-51 |
| This intent is silent or ambiguous | Follow the project docs (`related_docs`). If following them would change scope, a business rule or an acceptance criterion, record it in §14 and set status `intent-review`. | §14 |

## 10. Constraints

| Level | Constraint |
|---|---|
| Must | Read the data only; never change it (constitution.md §2.1). |
| Must | Fixed sentences, no AI (issue #56). |
| Must | Use OV-04's rules, `D` and "Not available" results unchanged (issue #56; constitution.md §4.8). |
| Must | Only add to the at-risk orders list; never remove or change what OV-04 shows (constitution.md §4.8.2). |
| Must | Show any new seller-level figure only once it is approved (constitution.md §2.4; §14 OQ-09). |
| Should | Keep each reason to one short sentence a user can act on. |

## 11. User-facing messages

Proposed wording, to be confirmed (§14 OQ-01). The reason sentences are in BR39.

| Situation | Message shown |
|---|---|
| Expand control, collapsed | "Show all reasons" |
| Expand control, expanded | "Hide reasons" |
| A rule cannot be worked out (expanded row) | "Not available: <the missing information>", as in OV-04 §11 (v0.6) |
| Order data unavailable | OV-04's message, unchanged: "At-risk orders are not available right now." |

## 12. Acceptance criteria

| ID | Criterion | Covers |
|---|---|---|
| AC-46 | Given an order 4 days past its handover deadline, when it is listed, then its reason reads "Seller is 4 days past the handover deadline." (Issue AC1.) | S1, BR39 |
| AC-47 | Given an order matching several rules, when its row is expanded, then all its reasons show, ordered by severity, High first, and by rule number within a severity. (Issue AC2.) | S4, BR40 |
| AC-48 | Given any at-risk order, when it is listed, then it has at least one reason, and exactly one reason for each rule it matches and none for any other. (Issue AC3.) | S2, BR38 |
| AC-49 | Given a fact with the value 1, when a reason is written, then it says "1 day", not "1 days". (Issue AC4.) | BR41 |
| AC-50 | Given a rule that cannot be worked out for an order, when its row is expanded, then it shows "Not available: <the missing information>" and no reason sentence for that rule. (Issue AC5.) | S4, BR42 |
| AC-51 | Given no AI service is set up, when the list loads, then every reason still shows. (Issue AC6.) | BR43 |
| AC-52 | Given an order with several reasons, when it is listed, then its row shows the first reason in the BR40 order as its main reason. | S3, BR40, BR44 |
| AC-53 | Given one order for each of these cases, when it is listed, then its reason reads exactly as BR39 says: RK1 with 4.2 more days needed and 4 left ("Needs about 5 more days, but only 4 are left."); RK4 with 0 days left ("Promised today."); RK5 approved after 3 days ("Payment took 3 days to be approved."); RK8 with a 12.34 kg item and no slow category ("An item in this order weighs 12.3 kg."). | BR39, BR41 |
| AC-54 | Given the list, when the user reaches a row's expand control with the keyboard and presses Enter or Space, then all its reasons show, the control says whether it is expanded, and pressing it again hides them. | BR44 |
| AC-55 | Given the same order, when its reasons are shown in the list and in the expanded row, then the wording is identical. | BR45 |
| AC-56 | Regression: the at-risk orders list (OV-04, #55: ranking, filters, paging, columns and messages) and the overview (OV-01 to OV-03) behave exactly as before. | §4, BR46 |

## 13. Test evaluation cases

| Case | Setup | Input | Ideal output | Fail if | Covers |
|---|---|---|---|---|---|
| 1 | On `D`: order A matches RK2 (4 days past the deadline) and RK7 (SP to BA); order B matches RK6 (seller 24% late) and RK8 (heavy item, 12.3 kg); order C matches RK4 (1 day left) only | Open the list; expand A and B | A's main reason "Seller is 4 days past the handover deadline.", then "Orders from SP to BA are often late."; B's main reason "This seller handed over 24% of recent orders late.", then "An item in this order weighs 12.3 kg."; C "Promised in 1 day." | A reason is missing, extra, out of order, or says "1 days" | AC-46, AC-47, AC-48, AC-49, AC-52 |
| 2 | Order D matches RK3 and RK1 has "Not available: fewer than 30 past deliveries on this route" | Expand D | Its RK3 reason, then "Not available: fewer than 30 past deliveries on this route"; no RK1 sentence | An RK1 sentence appears, or the missing information is not named | AC-50 |
| 3 | No AI service set up | Open the list | Every at-risk order shows its main reason | Any row has no reason | AC-51 |
| 4 | The 672 at-risk orders on `D` | Compare each order's reasons with its matched rules | One reason per matched rule, for all 672 | Any order has a reason for a rule it does not match, or lacks one for a rule it matches | AC-48 |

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
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-29 | v0.1 |

On approval the human sets status: `intent-approved`.

---

## 14. Open questions and decisions

Columns follow constitution.md §5. The owner is the product owner unless stated.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | Is the wording approved: the reason sentences in BR39 and the messages in §11? (Issue open question 1.) | User-facing text, and AC-46 to AC-53. | non-blocking: the proposed wording applies until changed; must be settled before Gate 4 | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: the issue's example sentences, unchanged where they fit, plus the additions in BR39 for the cases they do not cover (OQ-05 to OQ-07), and "Show all reasons" / "Hide reasons" for the expand control (2026-12-29). Relied on by: BR39, §11, AC-46, AC-53, §13. |
| OQ-02 | Should #30 (DR-04 "Inspect an order and its risk factors") reuse these reasons and drop its AC3 and AC4? (Issue open question 2.) | Avoids writing the same reasons twice with different wording. | non-blocking: it changes #30, not this story (O7) | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: this story does not change #30. When #30 is worked on, it should reuse these reasons (BR45), and the decision on its AC3 and AC4 is recorded in #30's own intent (2026-12-29). Relied on by: O4, O7. |
| OQ-03 | When two or more of an order's reasons share the top severity (46 orders on `D`), which comes first, and so is the main reason? | Which reason the list shows (AC-47, AC-52). | non-blocking: changes only the order of reasons | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: by rule number, RK1 first, which follows OV-04's rule order (2026-12-29). Relied on by: BR40, AC-47, AC-52. |
| OQ-04 | How are numbers rounded in reasons? With ordinary rounding, 2 of the 6 RK1 matches on `D` would read "needs about 5 more days, but only 5 are left". | Whether a reason can contradict itself (AC-53). | non-blocking: changes only how figures read | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: whole numbers; RK1's "more days" rounded up so it is always more than the days left; others rounded to the nearest whole number; item weights to one decimal place (2026-12-29). Relied on by: BR41, AC-53. |
| OQ-05 | RK5 matches when approval took more than 2 days, or has been pending that long. The issue's sentence covers only "waiting"; all 11 RK5 matches on `D` were approved late. What should an approved-late reason say? | 11 orders on `D` would otherwise get a wrong reason. | non-blocking: wording only | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: "Payment took {n} days to be approved." for approved late; the issue's sentence while still waiting (2026-12-29). Relied on by: BR39, AC-53. |
| OQ-06 | RK8 matches on a slow category or a heavy item (over 10 kg). The issue's sentence covers only the category; 83 of the 92 RK8 matches on `D` are a heavy item only. What should a heavy-item reason say? | 83 orders on `D` would otherwise get a wrong reason. | non-blocking: wording only | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: "An item in this order weighs {w} kg." (heaviest item, one decimal), and both sentences joined when both apply (2026-12-29). Relied on by: BR39, AC-53, §13 case 1. |
| OQ-07 | What do RK1 and RK4 say with 0 days left? No order has 0 days left on `D`, but the rules allow it. | Avoids "Promised in 0 days" and "only 0 are left". | non-blocking: wording only | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: RK4 "Promised today."; RK1 "Needs about {n} more days, but it is due today." (2026-12-29). Relied on by: BR39, §9, AC-53. |
| OQ-08 | Should the main reason be added next to the list's existing "Risks" column (rule names), or replace it? OV-04 (#55) is done, so replacing it would change a completed story (constitution.md §4.8.3). | Whether this story only adds to OV-04 or changes it. | non-blocking: adding is allowed; replacing would need a change approved in OV-04 first | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: add, and keep every OV-04 column and behaviour unchanged (2026-12-29). Relied on by: BR46, O6, Flow 3, AC-56. |
| OQ-09 | May each at-risk order's RK6 reason show its seller's share of late handovers (e.g. "24%")? It is a new figure about an individual seller; OV-04 approved showing sellers' IDs and states, but no seller figures (constitution.md §2.4; OV-04 OQ-04). The issue's own example shows it. | A new kind of seller-level data on screen. | non-blocking: the intent can be approved; the spec must state and approve it before Gate 2 (constitution.md §2.4) | Agent / 2026-12-29 | Product owner | answered | Devika, 2026-12-29: "yes". The RK6 reason may show the seller's late-handover share (spec OQ-01). |
| OQ-10 | Who is the owner and Gate 1 approver of this intent? It is blank because no one was named in this run (OV-01 to OV-04: Devika). | Gate 1 needs an approver. | non-blocking: the approver is recorded at Gate 1, by the approver or the skill's gate command | Agent / 2026-12-29 | Product owner | answered | Devika, recorded at Gate 1 (2026-12-29): owner and Gate 1 approver Devika. |
| OQ-11 | What are this story's priority and size? | §1. | non-blocking: does not change behaviour | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: not set; it is next in #4's build order after OV-04 (2026-12-29). Relied on by: §1. |
| OQ-12 | This story shares the ID DR-04 with issue #30, so its folder is `tasks/work/OV-04/DR-04/` and its branch will need the issue number (constitution.md §4.1, §4.7.2). Should one of them get a new ID? | Traceability only. | non-blocking: the issue number identifies the story | Agent / 2026-12-29 | Product owner | open | (Story identity: no assumption is made, constitution.md §5.3.) |

## 15. Glossary

| Term | Meaning |
|---|---|
| Reason | A plain-language sentence saying why one matched rule applies to an order, filled with the order's facts as of `D` (BR39). |
| Main reason | An order's first reason in the BR40 order, shown in its row of the list. |
| Expanded row | A row opened to show all its reasons and what is missing for any rule that cannot be worked out. |
| Data date `D`, at risk, level, rule, main seller, route, days left, days in transit, handover, "Not available" | As defined in OV-04's glossary (`tasks/work/OV-04/OV-04/intent.md` §15, v0.6). |

## 16. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-29 | 0.1 | → draft | Agent | Created from issue #56 (sub-story of #4), with the repository, the linked issues and a clean copy of the Olist data checked (§4). Dependency OV-04 (#55) is done. |
| 2026-12-29 | 0.1 | draft → intent-review | Agent | 12 open questions: 9 `assumed` (OQ-01 to OQ-08, OQ-11), 3 `open` under constitution.md §5.3 (OQ-09 data exposure, OQ-10 approver, OQ-12 identity), none blocking Gate 1. Ready for Gate 1 review. |
| 2026-12-29 | 0.2 | intent-review → intent-approved | Agent | Approval recorded from the user's instruction ("set the status to intent-approved", confirmed "yes"; skill §2.1): Gate 1 "Approved", Devika, 2026-12-29, v0.1; checklist ticked; owner Devika. Assumptions OQ-01 to OQ-08 and OQ-11 accepted at Gate 1; OQ-10 answered. OQ-09 (seller late-handover share, data exposure) and OQ-12 (shared ID) stay open, non-blocking; OQ-09 must be settled before Gate 2. |
| 2026-12-29 | 0.3 | intent-approved → in-delivery | Agent | Created and linked `tasks/work/OV-04/DR-04/spec.md` v0.1 (`spec-review`). §§1–13 unchanged. Intent OQ-09 is carried into spec OQ-01 (open, blocking Gate 2: data exposure) and OQ-12 into spec OQ-02. |
| 2026-12-29 | 0.4 | — (in-delivery) | Agent | Recorded the owner's answer to OQ-09, "yes", from the user's feedback (constitution.md §5.7). Matches BR39 as approved; §§1–13 unchanged. |
| 2026-12-29 | 0.5 | — (in-delivery) | Agent | Delivery status (plan T9): built on `feature/DR-04-56-risk-reasons` as specified; §§1–13 unchanged. 672 at-risk orders on `D` checked: one reason per matched rule. |
