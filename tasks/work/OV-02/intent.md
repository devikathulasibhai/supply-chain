---
intent_id: OV-02
title: View fulfilment status
status: in-delivery
version: 0.5
owner: Devika
created: 2026-12-28
last_updated: 2026-12-28
spec: tasks/work/OV-02/spec.md
related_docs:
  - constitution.md
  - CLAUDE.md
  - docs/architecture.md
  - docs/domain.md
  - https://github.com/devikathulasibhai/supply-chain/issues/2   # OV-02, source of this intent
  - https://github.com/devikathulasibhai/supply-chain/issues/12  # Supply chain overview (parent): decisions D1–D10
  - https://github.com/devikathulasibhai/supply-chain/issues/10  # OV-10 filters (D9), delivers the status filter (OQ-08)
  - https://github.com/devikathulasibhai/supply-chain/issues/51  # OV-12 order list, takes over issue #2 AC5 (OQ-07)
  - tasks/work/OV-01/intent.md                                   # order total this intent must add up to
depends_on: [OV-01]
---

# View fulfilment status — Intent

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Paths adapted to tasks/work/<id>/ per constitution.md §4.1. -->

| Intent status | What the agent may do |
|---|---|
| `draft` / `intent-review` | Help write and refine this intent. Do not create a spec. Do not write code. |
| `intent-approved` | Create `tasks/work/OV-02/spec.md`, link it in `spec:`, set status `in-delivery`. Do not edit §§1–13. |
| `in-delivery` | Read-only, except §14 (Open questions) and §16 (Change log). |
| `done` / `rejected` / `on-hold` | No changes, except recording an owner's answer to an open question (constitution.md §5.6). |

1. Never approve Gate 1. Never set `intent-approved` or `done`. Never fill in an approver, a decision or an `owner`.
2. Write what and why only. No implementation detail: no design, technology, data structures or code.
3. Any change to scope, a business rule or an acceptance criterion comes back to this intent: record it in §14, then set status `intent-review`.
4. Never invent requirements. Where this intent is silent, apply §9; if that is not enough, raise a question in §14.

## 1. Summary

| Field | Value |
|---|---|
| Problem | Operations users cannot see where orders stand between purchase and delivery, so they cannot tell whether work is building up with sellers or with carriers. Each needs a different response (issue #2, Context). |
| Outcome | The overview shows how many of the orders placed in the selected period are in each fulfilment stage. The stage counts add up to the OV-01 order total. Opening the orders behind a count comes later, with OV-12 (#51). |
| Priority | Not stated in the issue. Proposed P0: OV-02 is in the first group of the parent's build order (#12). See §14 OQ-10. |
| Size | Not stated in the issue. See §14 OQ-10. |

## 2. Primary objective

Operations users can see the spread of orders across fulfilment stages for a period directly on the overview, without exporting or adding up raw records.

- Baseline: not possible in the application today (verified absent, §4).
- Target: available for the default period and for any period the user selects.

The issue gives no numeric success measure.

## 3. Target persona

| Type | Actor | Role | Goal | What they already know |
|---|---|---|---|---|
| Primary | Operations user | Watches the pressure that orders put on sellers, warehouses and carriers | See where orders are building up (with sellers or with carriers) | Their part of the business; the OV-01 order-volume section; how to read a count per category |
| Secondary | None | — | — | The issue names no other actor. |

## 4. Context and current state

Checked against the repository (branch `feature/OV-01-order-volumes`, with its uncommitted layout change) and `data/olist.db` on 2026-12-28.

| Aspect | Current state | Source |
|---|---|---|
| Order dates | Each order has a purchase date and up to three later dates: approved, handed to the carrier, delivered to the customer. Missing dates: 160 orders have no approval date, 1,783 no carrier date, 2,965 no delivery date. There is no cancellation date. | `olist_orders` in `data/olist.db` (queried); `docs/domain.md` §4.1 |
| Order statuses | Eight recorded statuses: delivered 96,478; shipped 1,107; canceled 625; unavailable 609; invoiced 314; processing 301; created 5; approved 2. | `data/olist.db` (queried); `docs/domain.md` §7 |
| Status compared with the furthest recorded date | Most statuses agree with the dates: shipped → handed to carrier (1,107); invoiced, processing, approved → approved only (617); created → no approval date (5); delivered → delivery date (96,470). They disagree for: **canceled** (141 no approval date, 409 approved only, 69 handed to carrier, 6 delivered); **unavailable** (all 609 approved only); **delivered** without a delivery date (7 handed to carrier, 1 approved only). | `data/olist.db` (queried) |
| Dates out of sequence | 1,359 orders have a carrier hand-over date earlier than their approval date. 23 have a delivery date earlier than their carrier date. No approval date is earlier than the purchase date. | `data/olist.db` (queried) |
| Default period | The OV-01 default period (2018-09-20 to 2018-10-17) holds 8 orders, all canceled, none approved. | `data/olist.db` (queried); OV-01 intent §14 Q4 |
| Order volume (OV-01) | The overview shows the number of orders placed in the selected period (every order once, whatever its status), the change from the previous period and a daily chart. The user picks the period with start and end dates. Built and tested, not yet released. | `tasks/work/OV-01/`; `docs/domain.md` §5; `GET /api/orders/volume` |
| Status selection | OV-01 decided the status selection will offer the five D2 stages, and that the filters come with OV-10. No filter exists yet. | OV-01 intent §14 Q6, Q9; issue #10 |
| Order list | None. No page or endpoint lists individual orders. The layout under review shows an "Orders" menu item, dimmed and not selectable. OV-12 (#51) will deliver one. | `docs/domain.md` §4.3, §5; `docs/architecture.md` §A4; issue #12 |
| Identity | No sign-in, users or roles. Everyone sees the same thing. OV-01 was accepted as open to anyone until sign-in exists. | `docs/domain.md` §3; OV-01 intent §14 Q14 |
| Does not exist yet | Any fulfilment-stage figure; any status filter; any order list. | Verified absent: `apps/web/src/`, `apps/api/app/main.py` |

## 5. Scope

### 5.1 In scope

| ID | Item |
|---|---|
| S1 | The number of orders in each fulfilment stage, for the orders placed in the selected period. |
| S2 | Every stage shown with its name and number, including stages with 0. |
| S3 | A statement of the limit that Olist records no cancellation date. |
| S4 | The stage rules in §8 (BR6 to BR10), so every order placed in the period is in exactly one stage. |

### 5.2 Out of scope

| ID | Item | Owner or reason |
|---|---|---|
| O1 | Changing an order's status | Excluded by issue #2. |
| O2 | The order detail page | Excluded by issue #2 (section 3.4 of the brief). |
| O3 | Tracking individual parcels live | Excluded by issue #2. |
| O4 | Late, delayed and at-risk orders | OV-03, OV-04 (#12). |
| O5 | Comparing stage counts with the previous period, or showing stage counts per day | Not asked for in issue #2. |
| O6 | Category, seller and location filters | OV-10 (#10). |
| O7 | Labels for how current the data is | OV-11 (#11). |
| O8 | Opening the order list from a stage count (issue #2 AC5). In OV-02 the stage counts are not clickable. | OV-12 (#51), decided in §14 OQ-07. |
| O9 | Narrowing the view by order status (the status filter) | OV-10 (#10), decided in §14 OQ-08. In OV-02 all five stages are always shown. |

## 6. Inputs and preconditions

| Input | Required | Business validation rule | Source |
|---|---|---|---|
| Date range (period) | No; the OV-01 default applies | The same period as OV-01, with the same rules: whole days, start on or before end, the default is the 28 days ending on the latest order date. | The user, through the OV-01 period fields |
| Order records | Yes | Each order placed in the period is in exactly one stage (BR6 to BR10). | Olist dataset, `olist_orders` in `data/olist.db` |

OV-02 takes no status selection: the status filter comes with OV-10 (O9).

**Preconditions**

- The Olist data has been loaded (`npm run data:import`).
- The OV-01 order-volume section is in place, because the stage counts must add up to its total.

## 7. Expected behavior (user view)

**Flow 1: See fulfilment stages for the default period**

1. The user opens the overview.
2. Beside the order volume, they see each fulfilment stage with its name and number of orders, for the orders placed in the default period (S1, S2, AC-9, AC-11, AC-12).
3. The stage counts add up to the order total shown by OV-01 (AC-10).
4. They see a note that Olist records no cancellation date (S3, AC-15).

**Flow 2: Choose another period**

1. The user changes the period in the OV-01 period fields.
2. The stage counts change to the orders placed in the new period, and still add up to the new total (AC-10).

The stage counts are not clickable in OV-02. Opening the orders behind a count comes with OV-12 (O8, AC-20).

## 8. Business rules

| ID | Rule |
|---|---|
| BR3 | The overview must show order fulfilment status. (Issue #2, confirmed rule.) |
| BR4 | The fulfilment view must be able to be narrowed by order status. (Issue #2, confirmed rule.) OV-10 delivers this filter; in OV-02 all five stages are always shown (§14 OQ-08). |
| BR5 | The stage counts for a period must add up to the OV-01 order total for the same period and selections. (Issue #2, AC2.) |
| BR6 | The stages must be exactly, in this order: Awaiting approval, With seller, With carrier, Delivered, Cancelled. (D2; §14 OQ-01.) |
| BR7 | Every order placed in the period must be in exactly one stage. (Issue #2, rule to confirm, decided by BR8 to BR10.) |
| BR8 | An order with status "canceled" or "unavailable" must be in Cancelled, whatever dates it has recorded. (§14 OQ-02, OQ-03.) |
| BR9 | Any other order must be in the furthest stage whose date is recorded, whatever its status and whatever the order of its dates in time: a delivery date → Delivered; else a carrier hand-over date → With carrier; else an approval date → With seller; else Awaiting approval. (§14 OQ-04, OQ-05.) |
| BR10 | An order's stage must be the stage it is in at the end of the data, not at the end of the selected period. (§14 OQ-06.) |

Numbering continues from OV-01 (BR1, BR2).

## 9. Missing context, edge cases and fallbacks

| Situation | Expected behavior | Related IDs |
|---|---|---|
| Invalid input | The OV-01 rule applies: a start after the end is refused with the OV-01 message, and the last valid figures stay on screen. | OV-01 AC, §11 |
| Missing permission | N/A — there is no sign-in or role today (§4). Whether OV-02 is open to anyone like OV-01 is §14 OQ-12. | §14 OQ-12 |
| Wrong state or conflict | An order whose status and dates disagree (§4) is placed by BR8 and BR9: Cancelled for canceled and unavailable orders, otherwise the dates decide. It is never counted twice or left out. | AC-10, AC-18, AC-19 |
| Dependency unavailable | If the order data cannot be read, the section says so and shows no counts, rather than zeros. Wording: §11, §14 OQ-11. | AC-16, constitution.md §2.2 |
| Duplicate action | N/A — this is a read-only view. | — |
| A stage with no orders | It shows 0 and is not hidden. | AC-11 |
| A period with no orders | Every stage shows 0. | AC-11 |
| An order with no date for a later stage | It stays in its last known stage. | AC-14 |
| A cancelled order | Cancelled, whatever its dates, including the 69 with a carrier date and the 6 with a delivery date (BR8). | AC-18 |
| An "unavailable" order | Cancelled, although its dates put it With seller (BR8). | AC-18 |
| An order marked "delivered" with no delivery date | The dates decide: With carrier if it has a carrier date, otherwise With seller (BR9). | AC-14, AC-19 |
| Dates out of sequence | The furthest stage recorded decides, whatever the order of the dates in time (BR9). | AC-19 |
| The user tries to select a stage count | Nothing happens: the counts are not clickable in OV-02 (O8). | AC-20 |
| This intent is silent or ambiguous | Follow the project docs (`related_docs`). If following them would change scope, a business rule or an acceptance criterion, record it in §14 and set status `intent-review`. | §14 |

## 10. Constraints

| Level | Constraint |
|---|---|
| Must | Stages are worked out only from recorded Olist order data. Nothing is estimated or simulated. |
| Must | The stage counts add up to the OV-01 total for the same period and selections (BR5). |
| Must | The view is read-only: nothing in OV-02 changes any order (O1). |
| Must | Each stage is identified by its name and number, never by colour alone (issue #2, AC4). |
| Must | The OV-01 order-volume section and the existing routes keep working unchanged (AC-17). |
| Should | Follow the parent issue's proposed decisions D2, D9 and D10 (#12) until they are decided otherwise. |

## 11. User-facing messages

| Situation | Message shown |
|---|---|
| The cancellation-date limit | Proposed: "Olist does not record when an order was cancelled, so cancelled and unavailable orders are counted as Cancelled by their status." (§14 OQ-09) |
| The order data is not available | Proposed: "Fulfilment status is not available right now." (§14 OQ-11) |
| The start date is after the end date | The OV-01 message: "The start date must be on or before the end date." |

## 12. Acceptance criteria

Numbering continues from OV-01 (AC-1 to AC-8). Issue #2's AC1–AC6 map to AC-9 to AC-14. AC-13 (issue AC5) moved to OV-12 (#51) by §14 OQ-07; its ID is retired, not reused.

| ID | Criterion | Covers |
|---|---|---|
| AC-9 | Given orders placed in the selected period, when the user views the overview, then it shows the number of those orders in each fulfilment stage. (Issue AC1.) | S1, BR3 |
| AC-10 | Given any selected period, when the user views the overview, then the stage counts add up to the OV-01 order total for that period. (Issue AC2.) | S1, BR5 |
| AC-11 | Given a stage with no orders in the selected period, when the user views the overview, then that stage shows 0 and is not hidden. (Issue AC3.) | S2 |
| AC-12 | Given the stage counts are shown, when the user reads them, then each stage shows its name and its number as text, so colour is never the only signal. (Issue AC4.) | S2 |
| AC-14 | Given an order with no date for a later stage, when its stage is worked out, then it stays in its last known stage. (Issue AC6.) | S1, S4, BR9 |
| AC-15 | Given the stage counts are shown, when the user views them, then the cancellation-date limit is stated on screen (§11). | S3 |
| AC-16 | Given the order data cannot be read, when the user views the overview, then the fulfilment section shows the unavailable message (§11) and no counts. | §9, constitution.md §2.2 |
| AC-17 | Regression: the OV-01 order-volume section (AC-1 to AC-7) and AC-8 still work unchanged. | §4 |
| AC-18 | Given an order with status "canceled" or "unavailable", whatever dates it has, when its stage is worked out, then it is counted in Cancelled. | S4, BR8 |
| AC-19 | Given an order not canceled or unavailable, when its stage is worked out, then it is in the furthest stage whose date is recorded, even when its status says otherwise or its dates are out of sequence in time. | S4, BR9 |
| AC-20 | Given the stage counts are shown, when the user selects or clicks a stage, then nothing opens: the counts are not links or buttons. | O8 |

## 13. Test evaluation cases

The expected counts below follow BR6 to BR10. Each stage is worked out at the end of the data (BR10).

| Case | Setup | Input | Ideal output | Fail if | Covers |
|---|---|---|---|---|---|
| 1 | Orders placed in the period: 1 with no approval date; 1 approved only; 1 handed to carrier; 1 delivered; 1 canceled after approval | Select the period | Awaiting approval 1, With seller 1, With carrier 1, Delivered 1, Cancelled 1; total 5 | Any order is counted twice or missed, or the counts do not add up to 5 | AC-9, AC-10, AC-14 |
| 2 | The loaded Olist data | Select the default period (2018-09-20 to 2018-10-17) | Cancelled 8; the other four stages show 0 and are visible; the counts add up to the OV-01 total of 8 | A stage with 0 is hidden, or the counts do not add up to 8 | AC-10, AC-11, AC-12 |
| 3 | The loaded Olist data | Select 2018-08-01 to 2018-08-28 | Awaiting approval 0, With seller 23, With carrier 47, Delivered 6,340, Cancelled 83 (76 canceled + 7 unavailable); total 6,493, the OV-01 total | The counts differ, or do not add up to 6,493 | AC-9, AC-10, AC-18 |
| 4 | An order with status "delivered", a carrier date and no delivery date | Select a period that includes it | It is counted under With carrier | It is counted as Delivered, or not at all | AC-14, AC-19 |
| 5 | The order data cannot be read | Open the overview | The fulfilment unavailable message, no counts | Zeros or an error page are shown | AC-16 |
| 6 | The application as it is today | Use the OV-01 section; call `GET /api/health` and `GET /api/dataset` | Unchanged behaviour | Any of them changes | AC-17 |
| 7 | Three orders in the period: "canceled" with a delivery date; "unavailable" with an approval date; "delivered" with a carrier date earlier than its approval date and a delivery date | Select the period | Cancelled 2, Delivered 1; the other stages 0 | The canceled order is Delivered, the unavailable order is With seller, or the third order is not Delivered | AC-18, AC-19 |
| 8 | The loaded Olist data | Select 2016-09-04 to 2018-10-17 (all the data) | Awaiting approval 5, With seller 618, With carrier 1,114, Delivered 96,470, Cancelled 1,234; total 99,441 | The counts differ, or do not add up to 99,441 | AC-9, AC-10, AC-18, AC-19 |
| 9 | The stage counts are shown | Click, tap or press Enter on a stage count | Nothing opens; the counts are plain text | Anything opens or the page changes | AC-20 |

---

## GATE 1 — Intent approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status intent-approved. -->

**Approver checklist**

- [x] Problem, objective and persona are correct (§§1–3).
- [x] Scope is complete, and in-scope and out-of-scope items do not overlap (§5).
- [x] Every acceptance criterion is binary and testable (§12).
- [x] Edge cases and fallbacks are defined (§9).
- [x] No blocking open question in §14 is still open.

| Decision | Approver | Date | Notes |
|---|---|Devika|28-12-2026|
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-28 | v0.2 |

On approval the human sets status: `intent-approved`.

---

## 14. Open questions

Columns follow constitution.md §5. "Blocking" means it blocks Gate 1. Questions marked non-blocking must still be answered before Gate 2 or before the feature is done.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | Are the stages exactly the five in D2 (#12): Awaiting approval, With seller, With carrier, Delivered, Cancelled, with these names and in this order? | It defines S1 and every count. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: yes. → BR6. |
| OQ-02 | Cancelled has no recorded date, so the rule "one stage, based on its latest recorded date" cannot place it. Proposed: an order with status "canceled" is in Cancelled whatever its dates. That includes 69 cancelled orders with a carrier date and 6 with a delivery date. | It decides 625 orders and the meaning of the latest-date rule. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: yes. → BR8. |
| OQ-03 | Are the 609 "unavailable" orders Cancelled, or With seller? (Their dates all put them With seller.) OV-01 Q3 asked this for volume only. | It moves up to 609 orders between two stages. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: Cancelled. → BR8. |
| OQ-04 | Does "latest recorded date" mean the furthest stage whose date is recorded (approved → carrier → delivered), or the date that is latest in time? 1,359 orders have a carrier date earlier than their approval date, and 23 a delivery date earlier than their carrier date. Proposed: the furthest stage recorded. | It decides the stage of up to 1,382 orders. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: the furthest stage recorded. → BR9. |
| OQ-05 | When an order's status and dates disagree, do the dates decide (except for Cancelled, OQ-02)? For example, 8 orders marked "delivered" have no delivery date. Issue AC6 suggests they stay in their last known stage (7 With carrier, 1 With seller). This is also an open question in `docs/domain.md` §7. | It decides which source rules the stage. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: yes, the dates decide, except for Cancelled and Unavailable (OQ-02, OQ-03). → BR8, BR9. |
| OQ-06 | Is each order's stage the stage it is in now (at the end of the data), or the stage it was in at the end of the selected period? Proposed: now, for the orders placed in the period, so the counts add up to the OV-01 total. | It changes every count for past periods. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: the end of the data. → BR10. |
| OQ-07 | Issue AC5 needs an order list, which does not exist and which no overview story in #12 delivers (§4). Does OV-02 build a basic order list, does AC-13 wait for another story (which one?), or is AC-13 dropped from OV-02? | It decides the size and scope of OV-02. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: remove AC-13 from OV-02 and move it to a new story, OV-12 View order list (created as #51). For now the stage counts are not clickable. → O8, AC-20. |
| OQ-08 | The confirmed rule "the view can be narrowed by order status" (BR4): does OV-02 deliver the status filter, or does it come with OV-10, as OV-01 decided for its filters (OV-01 Q6)? If it is in OV-02, when a stage is selected, do the other stages show 0 or disappear? | It decides whether OV-02 has a status filter. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: OV-10 delivers it. In OV-02 all five stages are always shown. → BR4, O9. |
| OQ-09 | What exact wording states the cancellation-date limit, and where does it appear? A proposal is in §11. | It decides the AC-15 text. | non-blocking: wording only, needed before Gate 2 | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: accepted: "Olist does not record when an order was cancelled, so cancelled and unavailable orders are counted as Cancelled by their status." |
| OQ-10 | What are this intent's priority and size? Proposed P0, from the parent's build order (#12). | Planning only. | non-blocking: does not change scope or behaviour | Agent / 2026-12-28 | Product owner | open | |
| OQ-11 | What exactly does the user see when the order data is unavailable? A proposal is in §11. | It decides the AC-16 text. | non-blocking: wording only, needed before Gate 2 | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: accepted: "Fulfilment status is not available right now." |
| OQ-12 | Is OV-02 open to anyone who can reach the application until sign-in exists, as OV-01 is? Constitution.md §3.5.2 requires the product owner to accept this. | Visibility of the counts. OV-02 shows only counts; record-level visibility moved to OV-12 with the order list. | non-blocking: needed before Gate 2; the counts are aggregates | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: yes, open to anyone who can reach the application until sign-in exists, as OV-01. |
| OQ-13 | Who is this intent's owner and Gate 1 approver? `owner` is blank because none was named. | Gate 1 cannot be recorded without one. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: yes, Devika (`owner:` set by Devika). |

## 15. Glossary

| Term | Meaning |
|---|---|
| Fulfilment stage | Where an order stands between purchase and delivery, at the end of the data. One of the five stages in BR6. |
| Awaiting approval | The order is placed, but its payment is not yet approved. |
| With seller | Approved, but not yet handed to the carrier. |
| With carrier | Handed to the carrier, but not yet delivered to the customer. |
| Delivered | Delivered to the customer. |
| Cancelled | The order has status "canceled" or "unavailable" (BR8). Olist records no cancellation date. |
| Order list | A page listing individual orders. It does not exist yet; OV-12 (#51) delivers it. |
| D1 … D10 | Decisions proposed in parent issue #12. |
| S, O, BR, AC, OQ | IDs used here for in-scope items, out-of-scope items, business rules, acceptance criteria and open questions. |
| Gate 1 | The human review that approves this intent before a spec is written. |

## 16. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-28 | 0.1 | → draft | Agent | Created from GitHub issue #2 (OV-02), checked against the repository and `data/olist.db`. |
| 2026-12-28 | 0.1 | draft → intent-review | Agent | Every section filled in. 13 open questions: 9 block Gate 1, 4 non-blocking. Ready for Gate 1 review. |
| 2026-12-28 | 0.1 | intent-review → intent-approved | Devika | Status set, `owner` set, Gate 1 checklist and "Approved" ticked. Approver and date not written in the Gate 1 table, and 9 blocking questions were still open. |
| 2026-12-28 | 0.2 | intent-approved → intent-review | Agent | Recorded Devika's answers to OQ-01–OQ-08 and OQ-13. Scope changed (rule 3): AC-13 moved to OV-12 (#51, created); the status filter left to OV-10; S4–S5 replaced; O8, O9, BR6–BR10, AC-18–AC-20 and test cases 7–9 added; case 3 updated. The Gate 1 ticks above were made on v0.1 and need re-confirming on v0.2, with the approver and date written in. |
| 2026-12-28 | 0.2 | intent-review → intent-approved | Devika | Gate 1 checklist re-ticked; "Approved", Devika, 2026-12-28, v0.2 written in the Gate 1 table. All blocking questions answered. |
| 2026-12-28 | 0.3 | intent-approved → in-delivery | Agent | Spec `tasks/work/OV-02/spec.md` created (status `spec-review`) and linked. No content change: §§1–13 are as approved at v0.2. |
| 2026-12-28 | 0.4 | — (in-delivery) | Agent | Recorded Devika's answers to OQ-09, OQ-11 and OQ-12 in §14 (constitution.md §5.6): the proposed wordings in §11 are accepted as written, and OV-02 is open to anyone until sign-in exists. §§1–13 unchanged (read-only while in-delivery). |
| 2026-12-28 | 0.5 | — (in-delivery) | Agent | Plan T7: implementation done through T6 and the M2 check signed off by Devika; `GET /api/orders/stages` added to CLAUDE.md. §§1–13 unchanged. |
