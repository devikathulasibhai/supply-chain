---
intent_id: OV-03
title: View delivery performance
status: in-delivery
version: 0.5
owner: Devika
created: 2026-12-28
last_updated: 2026-12-28
spec: tasks/work/OV-03/spec.md
related_docs:
  - constitution.md
  - CLAUDE.md
  - docs/architecture.md
  - docs/domain.md
  - https://github.com/devikathulasibhai/supply-chain/issues/3   # OV-03, source of this intent
  - https://github.com/devikathulasibhai/supply-chain/issues/12  # Supply chain overview (parent): decisions D1–D10, D3 "late"
  - https://github.com/devikathulasibhai/supply-chain/issues/4   # OV-04 at-risk orders (out of scope here)
  - https://github.com/devikathulasibhai/supply-chain/issues/10  # OV-10 filters (D9)
  - tasks/work/OV-01/intent.md                                   # period selection this intent shares
  - tasks/work/OV-02/intent.md                                   # stage rules BR6–BR10 (Delivered, Cancelled)
depends_on: [OV-01, OV-02]
---

# View delivery performance — Intent

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Paths adapted to tasks/work/<id>/ per constitution.md §4.1. -->

| Intent status | What the agent may do |
|---|---|
| `draft` / `intent-review` | Help write and refine this intent. Do not create a spec. Do not write code. |
| `intent-approved` | Create `tasks/work/OV-03/spec.md`, link it in `spec:`, set status `in-delivery`. Do not edit §§1–13. |
| `in-delivery` | Read-only, except §14 (Open questions) and §16 (Change log). |
| `done` / `rejected` / `on-hold` | No changes, except recording an owner's answer to an open question (constitution.md §5.6). |

1. Never approve Gate 1. Never set `intent-approved` or `done`. Never fill in an approver, a decision or an `owner`.
2. Write what and why only. No implementation detail: no design, technology, data structures or code.
3. Any change to scope, a business rule or an acceptance criterion comes back to this intent: record it in §14, then set status `intent-review`.
4. Never invent requirements. Where this intent is silent, apply §9; if that is not enough, raise a question in §14.

## 1. Summary

| Field | Value |
|---|---|
| Problem | Operations users cannot tell whether delivery promises are being kept. Late orders fall into two groups that need different responses: orders already delivered late, which cannot be changed, and orders still open past their promised date, which need action today (issue #3, Context). |
| Outcome | The overview shows how many orders were delivered on time, how many were delivered late, and how many are still open past their promised date, with the on-time rate. Overdue orders are clearly separate from late deliveries, and orders with no recorded outcome are shown as a limitation, not as overdue. |
| Priority | Not stated in the issue. Proposed P0: OV-03 is in the first group of the parent's build order (#12). See §14 OQ-12. |
| Size | Not stated in the issue. See §14 OQ-12. |

## 2. Primary objective

Operations users can judge, directly on the overview, whether delivery promises are being kept, and see which late orders still need action.

- Baseline: not possible in the application today (verified absent, §4).
- Target: available for the default period and for any period the user selects.

The issue gives no numeric success measure.

## 3. Target persona

| Type | Actor | Role | Goal | What they already know |
|---|---|---|---|---|
| Primary | Operations user | Watches whether orders reach customers by the date they were promised | Judge whether delivery promises are kept, and find the late orders that still need action | Their part of the business; the OV-01 order-volume and OV-02 fulfilment sections; what a promised delivery date is |
| Secondary | None | — | — | The issue names no other actor. |

## 4. Context and current state

Checked against the repository (branch `feature/OV-02-fulfilment-status`) and `data/olist.db` on 2026-12-28. Counts below treat Cancelled as OV-02 does (status "canceled" or "unavailable", BR8) and use calendar days.

| Aspect | Current state | Source |
|---|---|---|
| Promised date | Every order (99,441) has an estimated delivery date, always at midnight (a date with no time of day). It runs from 2016-09-30 to 2018-11-12. It is the only promise-like date in the data, and is taken as the promised date (§14 OQ-02). | `olist_orders.order_estimated_delivery_date` (queried); `docs/domain.md` §4.1 |
| Delivery date | 96,476 orders have a delivery date: 96,470 with status "delivered" and 6 with status "canceled". 8 orders marked "delivered" have none. No delivery date is earlier than its purchase date. The latest delivery date is 2018-10-17. | `data/olist.db` (queried) |
| On time and late, all data | Of the 96,470 orders with a delivery date that are not Cancelled: 89,936 arrived on or before the promised day (1,292 of them on the promised day itself) and 6,534 after it. On-time rate 93.2%. | `data/olist.db` (queried) |
| Open orders | 1,737 orders are neither delivered nor Cancelled: shipped 1,107; invoiced 314; processing 301; delivered with no delivery date 8; created 5; approved 2. Their promised dates run from 2016-10-20 to 2018-09-18, so every one is past its promised date by the end of the data (2018-10-17). | `data/olist.db` (queried) |
| How far past the promise | Measured at the end of the data (2018-10-17): 4 open orders are 29 to 43 days past their promised date; 1,733 are more than 45 days past. Measured at today's date (2026-12-28), all 1,737 would be more than 45 days past. OV-03 measures at the end of the data (§14 OQ-01). | `data/olist.db` (queried) |
| Default period | The OV-01 default period (2018-09-20 to 2018-10-17) holds 8 orders by purchase date, all Cancelled, so none delivered. Counted by delivery date instead, 8 orders were delivered in that period. OV-03 counts by purchase date (§14 OQ-04). | `data/olist.db` (queried); OV-01, OV-02 intents |
| Order volume (OV-01) | Orders placed in the selected period, the change from the previous period and a daily chart. The user picks the period with start and end dates. | `tasks/work/OV-01/`; `docs/domain.md` §5 |
| Fulfilment status (OV-02) | Stage counts for the orders placed in the selected period. Delivered means a delivery date is recorded; Cancelled means status "canceled" or "unavailable", whatever the dates (OV-02 BR8, BR9). Built and tested, awaiting its final human check. | `tasks/work/OV-02/` |
| Filters | None. Category, seller, location and status filters come with OV-10. D9 (#12) proposes that the date range does not change overdue figures. | Issue #10, #12 |
| Identity | No sign-in, users or roles. OV-01 and OV-02 were accepted as open to anyone until sign-in exists. | `docs/domain.md` §3; OV-02 intent §14 OQ-12 |
| Does not exist yet | Any on-time, late, overdue or on-time-rate figure; any use of the promised date. | Verified absent: `apps/web/src/`, `apps/api/app/` |

## 5. Scope

### 5.1 In scope

| ID | Item |
|---|---|
| S1 | The number of orders delivered on time and delivered late, for the selected period. |
| S2 | The on-time rate, from delivered orders only, with "No deliveries yet" when there are none. |
| S3 | The number of overdue orders (still open past their promised date), visually separate from late deliveries, counted whatever the selected period, with a statement on screen that it ignores the period. |
| S4 | The number of open orders with no recorded outcome, shown as a limitation and not as overdue. |

### 5.2 Out of scope

| ID | Item | Owner or reason |
|---|---|---|
| O1 | Predicting lateness, at-risk orders | OV-04 (#4), excluded by issue #3. |
| O2 | Comparing sellers or categories | Section 3.4 of the brief, excluded by issue #3. |
| O3 | Contacting customers or carriers | Excluded by issue #3. |
| O4 | Category, seller, location and status filters | OV-10 (#10). OV-03 has no filters other than the OV-01 period. |
| O5 | Labels for how current the data is | OV-11 (#11). |
| O6 | Listing the individual orders behind a figure | OV-12 (#51) delivers an order list. In OV-03 the figures are not clickable. |
| O7 | Comparing delivery figures with the previous period, or showing them per day | Not asked for in issue #3. |
| O8 | Changing an order or its promised date | The application is read-only (constitution.md §2.1). |

## 6. Inputs and preconditions

| Input | Required | Business validation rule | Source |
|---|---|---|---|
| Date range (period) | No; the OV-01 default applies | The same period as OV-01 and OV-02, with the same rules: whole days, start on or before end, the default is the 28 days ending on the latest order date. It applies to on-time and late deliveries and the on-time rate, by purchase date (BR19), not to overdue or no-outcome orders (S3, BR18). | The user, through the OV-01 period fields |
| Order records | Yes | Each order counts in at most one of: delivered on time, delivered late, overdue, no outcome recorded (BR13). | Olist dataset, `olist_orders` in `data/olist.db` |

**Preconditions**

- The Olist data has been loaded (`npm run data:import`).
- The OV-01 period selection is in place, because OV-03 follows it.

## 7. Expected behavior (user view)

**Flow 1: See delivery performance for the default period**

1. The user opens the overview.
2. They see the number of orders delivered on time and delivered late in the period, and the on-time rate (S1, S2, AC-21, AC-22).
3. Separately from the late deliveries, they see the number of overdue orders, with a statement that this count covers every open order, whatever the period (S3, AC-24, AC-25).
4. They see the number of orders with no recorded outcome, presented as a limitation of the data (S4, AC-27).

**Flow 2: Choose another period**

1. The user changes the period in the OV-01 period fields.
2. The on-time and late counts and the on-time rate change to the new period.
3. The overdue and no-outcome counts do not change (AC-25).

**Flow 3: A period with no deliveries**

1. The user selects a period in which no order was delivered.
2. The on-time rate reads "No deliveries yet", not 0% (AC-26).

## 8. Business rules

Numbering continues from OV-02 (BR3 to BR10).

| ID | Rule |
|---|---|
| BR11 | The overview must show completed and delayed orders where the available data supports it. (Issue #3, confirmed rule.) |
| BR12 | Missing information must be shown as a limitation, never presented as fact. (Issue #3, confirmed rule.) |
| BR13 | Each order must count in at most one of: delivered on time, delivered late, overdue, no outcome recorded. An order is delivered when it is in the OV-02 Delivered stage (a delivery date recorded, not Cancelled), and open when it is in Awaiting approval, With seller or With carrier. Cancelled orders (OV-02 BR8) are in none of the figures. (§14 OQ-03.) |
| BR14 | A delivered order must count as on time when it was delivered on or before the calendar day of its promised date, and as late otherwise. The promised date is Olist's estimated delivery date; calendar days are compared as recorded, ignoring the time of day. (Issue #3 AC3, D3; §14 OQ-02, OQ-05.) |
| BR15 | An open order must count as overdue when the reference day is a calendar day after its promised date. The reference day is the end of the data (the latest order date), not today's date. (D3; §14 OQ-01, OQ-05.) |
| BR16 | The on-time rate must be the orders delivered on time divided by all orders delivered, in the selection, shown as a whole percentage rounded half away from zero. (Issue #3 AC2; §14 OQ-06.) |
| BR17 | An open order more than 45 days (46 days or more) past its promised date on the reference day must be reported as "No outcome recorded" and not as overdue. Like overdue, this count covers every open order, whatever the selected period. (Issue #3; §14 OQ-07.) |
| BR18 | The overdue count must include every open order that matches the other filters, whatever the selected period. (Issue #3 AC5, D9.) |
| BR19 | A delivered order must count in the selected period when it was placed (purchased) in that period, as OV-01 and OV-02 count orders. (§14 OQ-04.) |
| BR20 | Open orders not yet past their promised date must not be shown as a figure in OV-03. (§14 OQ-08.) |

## 9. Missing context, edge cases and fallbacks

| Situation | Expected behavior | Related IDs |
|---|---|---|
| Invalid input | The OV-01 rule applies: a start after the end is refused with the OV-01 message, and the last valid figures stay on screen. | OV-01 AC, §11 |
| Missing permission | N/A — there is no sign-in or role today (§4). Whether OV-03 is open to anyone like OV-01 and OV-02 is §14 OQ-11. | §14 OQ-11 |
| Wrong state or conflict | An order whose status and dates disagree (for example "delivered" with no delivery date, or "canceled" with one) is counted by BR13: a "canceled" order with a delivery date is in no figure; a "delivered" order with no delivery date is open. Never twice. | BR13 |
| Dependency unavailable | If the order data cannot be read, the section says so and shows no figures, rather than zeros. Wording: §11, §14 OQ-10. | AC-29, constitution.md §2.2 |
| Duplicate action | N/A — this is a read-only view. | — |
| No orders delivered in the selection | The on-time rate reads "No deliveries yet"; the on-time and late counts show 0. | AC-26 |
| Delivered on the promised day | On time. | AC-23 |
| An open order exactly 45 days past its promised date | Overdue; from 46 days, "No outcome recorded" (BR17). | AC-28 |
| No open orders past their promise | Overdue shows 0 and is not hidden. | AC-24 |
| An open order not yet past its promised date | Not overdue, and not shown as a figure (BR20). | BR20 |
| The user tries to select a figure | Nothing happens: the figures are not clickable in OV-03 (O6). | — |
| This intent is silent or ambiguous | Follow the project docs (`related_docs`). If following them would change scope, a business rule or an acceptance criterion, record it in §14 and set status `intent-review`. | §14 |

## 10. Constraints

| Level | Constraint |
|---|---|
| Must | Every figure is worked out only from recorded Olist order data. Nothing is estimated or predicted (prediction is OV-04). |
| Must | Overdue orders are visually separate from orders already delivered late (issue #3 AC4). |
| Must | Each figure is identified by its name and number as text, never by colour alone (as OV-02 AC-12). |
| Must | The view is read-only: nothing in OV-03 changes any order (O8). |
| Must | The OV-01 and OV-02 sections and the existing routes keep working unchanged (AC-30). |
| Should | Follow the parent issue's proposed decisions D1, D3, D9 and D10 (#12) until they are decided otherwise. |

## 11. User-facing messages

| Situation | Message shown |
|---|---|
| No orders delivered in the selection | "No deliveries yet" (issue #3 AC6). |
| The overdue count ignores the period | Proposed: "Overdue includes every open order past its promised date, whatever the period." (§14 OQ-09) |
| Orders with no recorded outcome | Proposed: "No outcome recorded: open orders more than 45 days past their promised date. Olist has no later record of them." (§14 OQ-09) |
| The order data is not available | Proposed: "Delivery performance is not available right now." (§14 OQ-10) |
| The start date is after the end date | The OV-01 message: "The start date must be on or before the end date." |

## 12. Acceptance criteria

Numbering continues from OV-02 (AC-9 to AC-20). Issue #3's AC1–AC7 map to AC-21 to AC-27.

| ID | Criterion | Covers |
|---|---|---|
| AC-21 | Given the selected period, when the user views the overview, then it shows the number of orders delivered on time, delivered late, and overdue. (Issue AC1.) | S1, S3, BR11 |
| AC-22 | Given orders delivered in the selection, when the user views the overview, then it shows the on-time rate, calculated from delivered orders only. (Issue AC2.) | S2, BR16 |
| AC-23 | Given an order delivered on the calendar day of its promised date, when it is counted, then it counts as on time. (Issue AC3.) | S1, BR14 |
| AC-24 | Given the delivery figures are shown, when the user views them, then overdue orders are visually separate from orders already delivered late, and each figure shows its name and number as text. (Issue AC4.) | S3, §10 |
| AC-25 | Given open orders past their promised date placed outside the selected period, when the user views the overview, then the overdue count includes them, the count does not change when the period changes, and the screen says so (§11). (Issue AC5.) | S3, BR18 |
| AC-26 | Given no orders delivered in the selection, when the user views the overview, then the on-time rate reads "No deliveries yet" and not 0%. (Issue AC6.) | S2, BR16 |
| AC-27 | Given open orders more than 45 days past their promised date, when the user views the overview, then their number is shown as "No outcome recorded", as a limitation, and not as overdue. (Issue AC7.) | S4, BR12, BR17 |
| AC-28 | Given an open order exactly 45 days past its promised date, and another 46 days past, when they are counted, then the first is overdue and the second has no outcome recorded. | BR15, BR17 |
| AC-29 | Given the order data cannot be read, when the user views the overview, then the delivery section shows the unavailable message (§11) and no figures. | §9, constitution.md §2.2 |
| AC-30 | Regression: the OV-01 order-volume section (AC-1 to AC-7), the OV-02 fulfilment section (AC-9 to AC-20) and AC-8 still work unchanged. | §4 |

## 13. Test evaluation cases

Cases 3 to 5 use the loaded data, with the rules decided in §14: the end of the data as the reference day (OQ-01), the OV-02 stages (OQ-03) and the purchase date (OQ-04).

| Case | Setup | Input | Ideal output | Fail if | Covers |
|---|---|---|---|---|---|
| 1 | Orders in the period: one delivered the day before its promised date; one delivered on the promised day; one delivered the day after | Select the period | On time 2, late 1, on-time rate 67% | The order delivered on the promised day is late, or the rate is not from these 3 orders | AC-21, AC-22, AC-23 |
| 2 | Open orders: one past its promise and placed inside the period; one past its promise and placed long before the period; one 46 days past its promise | Select the period, then another period | Overdue 2 in both periods, no outcome recorded 1, and the statement that overdue ignores the period | The overdue count changes with the period, or the 46-day order is overdue | AC-25, AC-27, AC-28 |
| 3 | The loaded Olist data | Select the default period (2018-09-20 to 2018-10-17) | On time 0, late 0, on-time rate "No deliveries yet"; overdue 4; no outcome recorded 1,733 | The rate shows 0%, or a figure is hidden | AC-21, AC-26, AC-27 |
| 4 | The loaded Olist data | Select 2018-08-01 to 2018-08-28 | On time 5,947, late 393, on-time rate 94%; overdue and no outcome as in case 3 | The figures differ | AC-21, AC-22, AC-25 |
| 5 | The loaded Olist data | Select 2016-09-04 to 2018-10-17 (all the data) | On time 89,936, late 6,534, on-time rate 93% | The figures differ | AC-21, AC-22 |
| 6 | No order delivered in the period, open orders past their promise exist | Select the period | "No deliveries yet"; overdue still shown | 0% is shown, or overdue disappears | AC-26, AC-25 |
| 7 | The order data cannot be read | Open the overview | The delivery unavailable message, no figures | Zeros or an error page are shown | AC-29 |
| 8 | The application as it is today | Use the OV-01 and OV-02 sections; call `GET /api/health` and `GET /api/dataset` | Unchanged behaviour | Any of them changes | AC-30 |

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
|---|---|---|---|
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-28 | v0.3 |

On approval the human sets status: `intent-approved`.

---

## 14. Open questions

Columns follow constitution.md §5. "Blocking" means it blocks Gate 1. Questions marked non-blocking must still be answered before Gate 2 or before the feature is done.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | On which day is "still open past the promised date" measured: the end of the data (2018-10-17, the latest order date, as the OV-01 default period uses), or today's date? Proposed: the end of the data. With today's date, all 1,737 open orders are more than 45 days past, so overdue is always 0. | It decides every overdue and no-outcome figure (BR15, BR17). | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: the end of the data (2018-10-17). → BR15. |
| OQ-02 | Is Olist's estimated delivery date the date the customer was promised? It is the only promise-like date in the data (§4). | Every on-time, late and overdue figure rests on it. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: yes, the estimated delivery date is the promised date. → BR14. |
| OQ-03 | Which orders count as delivered, and which as open? Proposed, following OV-02: delivered = the OV-02 Delivered stage (a delivery date recorded, not Cancelled); open = Awaiting approval, With seller and With carrier; Cancelled orders are in none of the figures. This means the 6 "canceled" orders with a delivery date are left out, and the 8 "delivered" orders with no delivery date are open. | It decides which orders each figure counts (BR13). | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: follow the OV-02 stages, as proposed. → BR13. |
| OQ-04 | Which date puts a delivered order in the selected period: its purchase date (as OV-01 and OV-02 count orders), or its delivery date? Default period: 0 deliveries by purchase date, 8 by delivery date. 2018-08-01 to 2018-08-28: 6,340 by purchase date, 7,554 by delivery date. | It changes the on-time and late counts and the rate for every period. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: purchase date. → BR19. |
| OQ-05 | Is "late" confirmed as D3 proposes: delivered, or still open, on a calendar day after the promised date, comparing calendar days as recorded (the delivery time of day is ignored)? | It defines late and overdue (BR14, BR15). | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: yes, calendar days, time of day ignored. → BR14, BR15. |
| OQ-06 | Is the on-time rate confirmed as orders delivered on time ÷ all delivered orders in the selection? How is it shown: a whole percentage, rounded half away from zero, as OV-01 shows its change? | It defines S2 and its display. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: yes, shown as a whole percentage. → BR16. |
| OQ-07 | Is the 45-day rule confirmed: an open order more than 45 days past its promised date (so 46 days or more) is "No outcome recorded", not overdue? Like overdue, does the no-outcome count ignore the selected period? | It decides AC-27, AC-28 and moves up to 1,733 orders out of overdue. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: yes (46 days or more), and the no-outcome count ignores the selected period. → BR17. |
| OQ-08 | Are open orders not yet past their promised date shown anywhere (for example "Not yet due")? The issue does not ask for it. At the end of the data there are none; with today's date there would be none either. | It may add a figure to the scope. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: no. → BR20. |
| OQ-09 | What exact wording states that overdue ignores the period (AC-25), and explains "No outcome recorded" as a limitation (AC-27)? Proposals are in §11. | It decides the AC-25 and AC-27 text. | non-blocking: wording only, needed before Gate 2 | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: accepted as proposed in §11. |
| OQ-10 | What exactly does the user see when the order data is unavailable? A proposal is in §11. | It decides the AC-29 text. | non-blocking: wording only, needed before Gate 2 | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: accepted as proposed in §11. |
| OQ-11 | Is OV-03 open to anyone who can reach the application until sign-in exists, as OV-01 and OV-02 are? Constitution.md §3.5.2 requires the product owner to accept this. | Visibility of the figures. OV-03 shows only counts and a rate. | non-blocking: needed before Gate 2; the figures are aggregates | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: yes, open to anyone who can reach the application until sign-in exists, as OV-01 and OV-02. |
| OQ-12 | What are this intent's priority and size? Proposed P0, from the parent's build order (#12). | Planning only. | non-blocking: does not change scope or behaviour | Agent / 2026-12-28 | Product owner | open | |
| OQ-13 | Who is this intent's owner and Gate 1 approver? `owner` is blank because none was named in this run. | Gate 1 cannot be recorded without one. | blocking | Agent / 2026-12-28 | Product owner | answered | Devika, 2026-12-28: Devika is the owner and Gate 1 approver (`owner:` set at her request). |

## 15. Glossary

| Term | Meaning |
|---|---|
| Promised date | The date the customer was told to expect delivery. Olist records it as the estimated delivery date (BR14). |
| Delivered on time | Delivered on or before the calendar day of the promised date. |
| Delivered late | Delivered on a calendar day after the promised date. It cannot be changed. |
| Overdue | Still open on a calendar day after the promised date, and not more than 45 days past it. It needs action. |
| No outcome recorded | Still open more than 45 days past the promised date. The data has no later record, so it is shown as a limitation, not as overdue. |
| Open order | An order in the OV-02 stages Awaiting approval, With seller or With carrier (BR13). |
| On-time rate | Orders delivered on time ÷ all orders delivered, in the selection. |
| Reference day | The day on which "past the promised date" is measured: the end of the data, the latest order date (BR15). |
| D1 … D10 | Decisions proposed in parent issue #12. |
| S, O, BR, AC, OQ | IDs used here for in-scope items, out-of-scope items, business rules, acceptance criteria and open questions. |
| Gate 1 | The human review that approves this intent before a spec is written. |

## 16. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-28 | 0.1 | → draft | Agent | Created from GitHub issue #3 (OV-03), checked against the repository and `data/olist.db`. The earlier draft of this file had been removed from the working tree (never committed); this is a fresh draft with the same content, data re-checked. |
| 2026-12-28 | 0.1 | draft → intent-review | Agent | Every section filled in. 13 open questions: 9 block Gate 1, 4 non-blocking. Ready for Gate 1 review. |
| 2026-12-28 | 0.2 | — (intent-review) | Agent | At Devika's request, set `owner: Devika` and recorded it as the answer to OQ-13 (constitution.md §5.6). Not done: setting `intent-approved` and ticking the Gate 1 checklist, because an agent never approves (constitution.md §4.2.4) and 8 blocking questions (OQ-01–OQ-08) are still open (§5.3). Status stays `intent-review`. |
| 2026-12-28 | 0.2 | intent-review → intent-approved | Devika | Gate 1 checklist ticked; "Approved", Devika, 2026-12-28, v0.3 written in the Gate 1 table, while OQ-01–OQ-08 (blocking) were still open. |
| 2026-12-28 | 0.3 | intent-approved → intent-review | Agent | Recorded Devika's answers to OQ-01–OQ-08 (constitution.md §5.6), all as proposed. Settled BR13–BR17 and §§4, 6, 9, 13, 15 that pointed to them; added BR19 (purchase date) and BR20 (no "Not yet due" figure). No change to scope or acceptance criteria. Status returned to `intent-review` because the Gate 1 approval was recorded before these answers (§5.3); it needs re-confirming on v0.3. OQ-09–OQ-12 remain open, non-blocking. |
| 2026-12-28 | 0.3 | intent-review → intent-approved | Devika | Status set back to `intent-approved` on v0.3; Gate 1 table ("Approved", Devika, 2026-12-28, v0.3) and checklist stand. No blocking question open. |
| 2026-12-28 | 0.4 | intent-approved → in-delivery | Agent | Spec `tasks/work/OV-03/spec.md` created (status `spec-review`) and linked. No content change: §§1–13 are as approved at v0.3. OQ-09, OQ-10 and OQ-11 carried to spec §13 as blocking Gate 2. |
| 2026-12-28 | 0.5 | — (in-delivery) | Agent | Recorded Devika's answers to OQ-09, OQ-10 and OQ-11 in §14 (constitution.md §5.6): the §11 wordings are accepted as written, and OV-03 is open to anyone until sign-in exists. §§1–13 unchanged (read-only while in-delivery). |
