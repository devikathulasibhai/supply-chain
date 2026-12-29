---
intent_id: OV-04
title: Find, score and rank at-risk orders
status: done
version: 0.6
owner: Devika
created: 2026-12-29
last_updated: 2026-12-29
spec: tasks/work/OV-04/OV-04/spec.md
issue: 55
parent: OV-04 (#4)
depends_on: []
related_docs:
  - constitution.md
  - CLAUDE.md
  - docs/architecture.md
  - docs/domain.md
  - https://github.com/devikathulasibhai/supply-chain/issues/55  # OV-04 Find, score and rank at-risk orders: source of this intent
  - https://github.com/devikathulasibhai/supply-chain/issues/4   # OV-04 View orders at risk of late delivery (parent)
  - https://github.com/devikathulasibhai/supply-chain/issues/12  # Supply chain overview: decisions D3 "late", D4 "at risk", D9, D10
  - https://github.com/devikathulasibhai/supply-chain/issues/28  # DR-02 Identify orders at risk of late delivery (overlaps, §14 OQ-13)
  - https://github.com/devikathulasibhai/supply-chain/issues/56  # DR-04, uses this story's rules
  - https://github.com/devikathulasibhai/supply-chain/issues/57  # OV-13, uses this story's rules
  - tasks/work/OV-02/intent.md                                   # BR8 Cancelled (v0.5)
  - tasks/work/OV-03/intent.md                                   # BR14 late, BR15 overdue (v0.5)
---

# Find, score and rank at-risk orders — Intent

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Paths adapted to tasks/work/<PARENT-ID>/<SUB-STORY-ID>/ per constitution.md §4.1. -->

| Intent status | What the agent may do |
|---|---|
| `draft` / `intent-review` | Help write and refine this intent. Do not create a spec. Do not write code. |
| `intent-approved` | Create `tasks/work/OV-04/OV-04/spec.md`, link it in `spec:`, set status `in-delivery`. Do not edit §§1–13. |
| `in-delivery` | Read-only, except §14 (Open questions) and §16 (Change log). |
| `done` / `rejected` / `on-hold` | No changes, except recording an owner's answer to an open question (constitution.md §5.6). |

1. Never approve Gate 1. Never set `intent-approved` or `done`. Never fill in an approver, a decision or an `owner`.
2. Write what and why only. No implementation detail: no design, technology, data structures or code.
3. Any change to scope, a business rule or an acceptance criterion comes back to this intent: record it in §14, then set status `intent-review`.
4. Never invent requirements. Where this intent is silent, apply §9; if that is not enough, raise a question in §14.

## 1. Summary

| Field | Value |
|---|---|
| Problem | Operations users only learn about a late order once its promised date has passed, when the promise is already broken. They have no way to see which open orders are likely to be late while there is still time to act, or which of those to act on first (issue #55, User story and Description). |
| Outcome | A list of open orders that are still within their promised date and that match at least one plain risk rule, each with a risk level and score, ranked most urgent first and filterable. It is judged as of a fixed past data date `D`, labelled "Estimate", and shows `D`. |
| Priority | Not stated in the issue. It is the first sub-story of #4: DR-04 (#56), OV-13 (#57), DR-06 (#58) and DR-07 (#59) all depend on it (§14 OQ-15). |
| Size | Not stated in the issue (§14 OQ-15). |

## 2. Primary objective

Operations users can see, for the data date `D`, every open order still within its promised date that matches a risk rule, ranked by level and score, so that they can work on the most urgent ones first. Baseline: not possible in the application today (§4). Target: the ranked list is available for `D`, and the share of orders at each level that went on to be late is measured on past dates and recorded (issue AC9). The issue gives no numeric target for that share (§14 OQ-06).

## 3. Target persona

| Type | Actor | Role | Goal | What they already know |
|---|---|---|---|---|
| Primary | Operations user | Follows up orders with sellers and carriers | Find the open orders most likely to miss their promised date, and act on the most urgent first | Their sellers, routes and carriers; what a promised date and a carrier handover are; the overview's order, fulfilment and delivery figures (OV-01 to OV-03) |
| Secondary | None | — | The issue names no other actor. Later stories (DR-04, OV-13, DR-07) use the results for the same user. |

## 4. Context and current state

Checked against the repository, the GitHub issues and `data/olist.db` (read-only) on 2026-12-29.

| Aspect | Current state | Source |
|---|---|---|
| Parent story | #4 (OV-04, "View orders at risk of late delivery") has five sub-stories. This is the first in build order. #4 itself has no artifacts. An earlier standalone OV-04 attempt for #4 (30% chance estimate, judged on 2018-10-17) was removed from the working tree, uncommitted, before this intent was written. | GitHub #4 sub-issues; `git status` |
| What the overview shows today | Order volumes (OV-01), fulfilment status (OV-02) and delivery performance with overdue orders (OV-03), all judged at the end of the data, 2018-10-17. OV-01 is merged into `develop` (completed). OV-02 (plan `in-review`) and OV-03 (plan `in-progress`) are not done. | `tasks/work/OV-0{1,2,3}/`; `git log origin/develop` |
| Late and overdue today | Late = delivered after the calendar day of the promised date (OV-03 BR14, v0.5). Overdue = open, and the reference day is after the promised date (OV-03 BR15, v0.5). Cancelled = status "canceled" or "unavailable", whatever the dates (OV-02 BR8, v0.5). | `tasks/work/OV-03/intent.md`; `tasks/work/OV-02/intent.md` |
| At the end of the data | On 2018-10-17, no open order in the Olist data is still within its promised date: 1,737 open orders, all past their promise. Risk judged on that day would show nothing (issue AC7). | `data/olist.db`, demo rows excluded (queried) |
| Data date 30 June 2018 (`D`, §14 OQ-20) | 1,717 orders are eligible (placed by `D`, not delivered by `D`, not cancelled or unavailable, promised on or after `D`). Of these, 101 (5.9%) were later delivered late or never delivered. 1,577 open orders are already past their promise on that day. | `data/olist.db` (queried) |
| Another candidate date | On 31 March 2018: 3,342 eligible, of which 996 (29.8%) were later late or never delivered. The choice of `D` changes the picture a great deal (§14 OQ-01). | `data/olist.db` (queried) |
| Three simple rules, as proposed, on 30 June 2018 | RK2 (handover deadline missed) matches 32 eligible orders, 6 later late; RK4 (promised in 0–3 days) 14, 11 later late; RK5 (payment approved late) 11, 1 later late. 54 match at least one of the three. RK1, RK3 and RK6–RK9 were not tried. | `data/olist.db` (queried; a rough check, not the test in AC9) |
| Busy-period rule (RK9) on 30 June 2018 | Orders per day over the 7 days to `D`: 205.6; over the previous 28 days: 192.6 (ratio 1.07, below the proposed 1.5). | `data/olist.db` (queried; §14 OQ-05) |
| Data gaps | 610 of 32,951 products have no category and 2 have no weight. 160 orders have no approval date. 1,278 orders have items from more than one seller. Every order item has a handover deadline (`shipping_limit_date`). No eligible order on 30 June 2018 has zero items. Olist records no cancellation date. | `data/olist.db` (queried) |
| Local database differs from the source | `data/olist.db` holds 20 orders (`demo-order-01` to `-20`), with 20 items and 20 customers, that are not in the Olist CSV files and that no code in the repository creates. They were placed in October 2018 and are open and within their promise on 2018-10-17. They do not affect 30 June 2018. Figures in this table exclude them (§14 OQ-14). | `data/olist.db` vs `data/raw/olist_orders_dataset.csv` |
| Individual records on screen | Today every figure is a count; no screen shows an individual order, seller or customer. Record-level data needs explicit approval (constitution.md §2.4). There is no sign-in (constitution.md §3.5). | `docs/domain.md` §6; constitution.md |
| Pages and menu | The app has one page, the overview. The menu shows Dashboard, Orders, Products, Sellers and Inventory; only Dashboard opens. | `docs/domain.md` §4.3 |
| AI | Not used. The issue says no AI is used. | Issue #55 |
| Does not exist yet | Any risk estimate, any list of orders, any filter on orders, any page other than the overview. | verified absent |

## 5. Scope

### 5.1 In scope

| ID | Item |
|---|---|
| S1 | Deciding which orders are eligible as of the data date `D` (BR21, BR22). |
| S2 | The nine risk rules RK1–RK9, each order's level and score (BR24–BR27). |
| S3 | A page listing at-risk orders, ranked, with each order's level, score, promised date, days left, seller and destination (BR28, BR35). |
| S4 | Filters on the list for level, risk rule, product category, seller, seller state and customer state, which combine (BR31). |
| S5 | Labelling the list as an estimate as of `D`, and stating that cancellation dates are not recorded (BR32, BR33). |
| S6 | A test of the levels on past dates not used to set the thresholds, with each level's late rate recorded (BR36). |
| S7 | A menu link to the page. |

### 5.2 Out of scope

| ID | Item | Owner or reason |
|---|---|---|
| O1 | The written reason for each order's risk | DR-04 (#56) |
| O2 | The at-risk count on the overview, and a breakdown by risk | OV-13 (#57) |
| O3 | Evidence from past reviews | DR-06 (#58) |
| O4 | Investigating and suggesting an action | DR-07 (#59) |
| O5 | AI of any kind | Issue #55, Out of scope |
| O6 | Predicting the exact delivery date | Issue #55, Out of scope |
| O7 | Changing the promised date, or any other data | Issue #4, Out of scope; constitution.md §2.1 |
| O8 | Building or training a statistical risk model | Issue #4, Out of scope |
| O9 | Changing which day OV-01 to OV-03 judge their figures on | Their own stories; see §14 OQ-02 |

## 6. Inputs and preconditions

| Input | Required | Business validation rule | Source |
|---|---|---|---|
| Data date `D` | Yes | One fixed date, inside the data. The user cannot change it (BR21; §14 OQ-01) | Product decision |
| Filters: level, risk rule, category, seller, seller state, customer state | No | Only values that exist; several combine (BR31; §14 OQ-12, OQ-21) | The user |
| Order, item, seller, customer-state and product records | Yes | As loaded from the Olist dataset | `data/olist.db` |

**Preconditions**

- The Olist dataset is loaded.
- `D` is decided (§14 OQ-01).

## 7. Expected behavior (user view)

**Flow 1: See the most urgent at-risk orders**

1. The user opens the at-risk orders page from the menu.
2. They see that the list is an estimate as of `D`, and the note that cancellation dates are not recorded (BR32, BR33).
3. They see the at-risk orders, highest level first, then highest score, then fewest days left, then order ID (BR28).
4. For each order they see its level, score, promised date, days left, seller and destination (BR35).
5. Where a rule could not be worked out for an order, that rule reads "Not available", and the order's other rules still count (BR30).

**Flow 2: Narrow the list**

1. The user sets one or more filters: level, risk rule, category, seller, seller state, customer state.
2. Only orders matching every filter remain, in the same order (BR31).
3. If none match, the page says so and offers to clear the filters (BR34).

**Flow 3: Nothing to show, or no data**

1. If no order is eligible on `D`, the page says "No open orders are still within their promised date" (BR34).
2. If the order data cannot be read, the page shows an unavailable message and no figures or zeros (BR34).

## 8. Business rules

Rule numbers continue the project-wide numbering. Rules owned by another story are linked, not copied.

| ID | Rule |
|---|---|
| BR21 | Risk must be judged as of one fixed data date `D`, which the user cannot change, using only facts recorded on or before the calendar day `D`. `D` is 30 June 2018 (§14 OQ-01, OQ-20). |
| BR22 | An order must be eligible only when, on `D`: it was placed on or before `D`; it has no delivery recorded on or before `D`; it is not Cancelled (OV-02 BR8, v0.5); and its promised date is on or after `D`. |
| BR23 | An order past its promised date on `D` (overdue as of `D`, as in OV-03 BR15 v0.5 but on `D`) must never be at risk. Delivered and Cancelled orders must never be at risk. (Issue #4 AC3.) |
| BR24 | An order must be at risk only when it is eligible and matches at least one of the rules RK1–RK9 in BR25. This replaces the 30% chance proposed in decision D4 (#12) (§14 OQ-03). |
| BR25 | The risk rules below. The thresholds are accepted as starting values, to be changed only after the AC-39 test (§14 OQ-06). The readings of "route", "days left", "days in transit", "late handover", "past deliveries" and item weight are confirmed (§14 OQ-08; §15). RK9 stays, and is judged for each order (§14 OQ-22). |

| Rule | Risk | Matches when | Severity |
|---|---|---|---|
| RK1 | Not enough travel time | The route's average transit days, minus the days already in transit, is more than the days left (route with 30 or more past deliveries) | High |
| RK2 | Handover deadline missed | No carrier handover recorded, and the earliest handover deadline of its items is before `D` | High |
| RK3 | Stuck in transit | In transit for more than 1.5 × the route's average (route with 30 or more past deliveries) | High |
| RK4 | Promised date near | 0 to 3 days left | Medium |
| RK5 | Payment approved late | Not handed over, and approval took, or has been pending, more than 2 days | Medium |
| RK6 | Seller often ships late | The seller handed over 20% or more of its orders late in the 180 days before `D` (20 or more orders) | Medium |
| RK7 | Long distance | Seller and customer are in different states, and the route's late rate is 1.5 × the overall late rate (30 or more deliveries) | Medium |
| RK8 | Slow category or heavy item | The category's late rate is 1.5 × the overall late rate (50 or more orders), or an item weighs more than 10 kg | Low |
| RK9 | Busy period | Orders per day over the 7 days up to the order's purchase date are 1.5 × the average of the 28 days before them | Low |

| ID | Rule |
|---|---|
| BR26 | An at-risk order's level must be the highest severity among the rules it matches: High, Medium or Low. |
| BR27 | An at-risk order's score must be the sum of the severities of the rules it matches, counting High as 3, Medium as 2 and Low as 1. |
| BR28 | The list must be ordered by level (High first), then score (highest first), then days left (fewest first), then order ID. |
| BR29 | Nothing recorded after `D` must change an order's eligibility, rules, level or score, including the past deliveries and late rates the rules compare against. (Issue AC5.) |
| BR30 | When a rule cannot be worked out for an order because information is missing, that rule must read "Not available" for that order, must not count as matched, and the order's other rules must still apply. (Issue AC6; §14 OQ-11.) |
| BR31 | Filters for level, risk rule, category, seller, seller state and customer state must combine: only orders matching all set filters are shown. (Issue AC4; §14 OQ-12, OQ-21.) |
| BR32 | The list must be labelled "Estimate" and must show `D`. (Issue #4 AC2, issue #55 Technical notes.) |
| BR33 | The page must state that Olist records no cancellation date, so orders cancelled after `D` are also left out. (Issue #55, Known limit.) |
| BR34 | When no order is eligible on `D`, when filters match nothing, or when the data cannot be read, the page must say so in words (§11) and must never show an empty list without a message, or a zero, in their place. (Issue AC7, AC8, AC10; constitution.md §2.2.) |
| BR35 | Each listed order must show its level, score, promised date, days left, seller (BR37) and destination. Individual orders may be shown to anyone who can reach the application, before sign-in exists. (Issue AC1; §14 OQ-04, OQ-07.) |
| BR36 | The late rate of each level must be measured on past dates that were not used to set the thresholds, and recorded. (Issue AC9; §14 OQ-06, OQ-16.) |
| BR37 | For an order with items from more than one seller, the seller shown and the seller RK6 uses must be its main seller: the seller with the most items in the order; on a tie, the one whose items are worth more; then the lower seller ID. The list must also show how many other sellers the order has. (§14 OQ-07.) |

## 9. Missing context, edge cases and fallbacks

| Situation | Expected behavior | Related IDs |
|---|---|---|
| Invalid input | A filter value that does not exist matches nothing, and the page shows the no-match message. Whether a bad value is refused instead is a spec decision. | BR31, BR34, AC-38 |
| Missing permission | N/A today: there is no sign-in. Individual orders are shown to anyone who can reach the app (§14 OQ-04, answered). | BR35 |
| Wrong state or conflict | An order whose status and dates disagree is judged by its dates as of `D`, except that "canceled" and "unavailable" orders are always Cancelled (OV-02 BR8, v0.5). | BR22, BR23 |
| Dependency unavailable | The order data cannot be read: unavailable message, no figures, no zeros. | BR34, AC-40 |
| Duplicate action | N/A: the page only reads. Opening it again, or setting the same filter twice, gives the same list. | — |
| Promised on `D` itself | Eligible, with 0 days left (RK4 matches). | BR22, BR25, AC-41 |
| Delivered on `D` itself | Not eligible. | BR22, AC-41 |
| Delivered after `D` | Eligible if the other conditions hold, because the delivery was not yet recorded on `D`. | BR22, BR29, AC-35 |
| Order cancelled after `D` | Left out, because Olist has no cancellation date. Stated on screen. | BR22, BR33 |
| Order with items from several sellers | The main seller is shown, with how many other sellers there are, and RK6 uses the main seller (BR37). 23 of the 1,717 eligible orders on 30 June 2018 have more than one seller. | BR37, AC-44 |
| Route, seller or category with too few past deliveries | The rule that needs them reads "Not available" (BR30; §14 OQ-11). | BR30, AC-36 |
| Order with no items, or a missing date | The rules that need them read "Not available"; the other rules still apply. | BR30, AC-36 |
| `D` is the end of the data (17 Oct 2018) | No order is eligible; the page says so. | BR34, AC-37 |
| This intent is silent or ambiguous | Follow the project docs (`related_docs`). If following them would change scope, a business rule or an acceptance criterion, record it in §14 and set status `intent-review`. | §14 |

## 10. Constraints

| Level | Constraint |
|---|---|
| Must | Read the data only; never change it (constitution.md §2.1). |
| Must | Use plain rules over the recorded data. No AI (issue #55). |
| Must | Keep estimates distinguishable from recorded facts (issue #4, Confirmed rules). |
| Must | Individual orders and sellers are shown to anyone who can reach the application until sign-in exists, as accepted by the product owner (constitution.md §2.4, §3.5.2; §14 OQ-04). The spec must still state and approve the record-level data. |
| Must | Use the same rules and `D` as DR-04, OV-13, DR-06 and DR-07, which depend on this story (issue #55, Shared rules). |
| Should | Keep the number of at-risk orders small enough to act on (§14 OQ-05). |

## 11. User-facing messages

Proposed wording, to be confirmed (§14 OQ-10).

| Situation | Message shown |
|---|---|
| Estimate label and data date | "Estimate · as of 30 June 2018" (with the decided `D`) |
| Known limit | "Olist does not record when an order was cancelled, so orders cancelled after 30 June 2018 are also left out." |
| No eligible order on `D` | "No open orders are still within their promised date." (Issue AC7.) |
| Filters match nothing | "No at-risk orders match these filters." with a "Clear filters" action. (Issue AC8.) |
| Order data unavailable | "At-risk orders are not available right now." (Issue AC10.) |
| A rule cannot be worked out | "Not available: <the missing information>", for example "Not available: no carrier handover date". (Issue AC6.) |

## 12. Acceptance criteria

Numbering continues after OV-03 (AC-30).

| ID | Criterion | Covers |
|---|---|---|
| AC-31 | Given an eligible order on `D` that matches at least one rule, when the list loads, then it shows the order's level, score, promised date, days left, seller and destination. (Issue AC1.) | S3, BR24, BR35 |
| AC-32 | Given orders on `D` that are delivered, Cancelled (including "unavailable") or past their promised date, when the list loads, then none of them appears. (Issue AC2; #4 AC3.) | S1, BR22, BR23 |
| AC-33 | Given several at-risk orders, when the list opens, then they are ordered by level, then score, then fewest days left, then order ID. (Issue AC3.) | S3, BR28 |
| AC-34 | Given an order matching one High and two Medium rules, when it is listed, then its level is High and its score is 7. | S2, BR26, BR27 |
| AC-35 | Given an event recorded after `D` (a delivery, a carrier handover, an approval, or a past delivery used for a route or seller average), when risk is worked out, then it has no effect on any order's eligibility, rules, level or score. (Issue AC5.) | S1, S2, BR21, BR29 |
| AC-36 | Given an order with no items or a missing date, when a rule cannot be worked out, then that rule reads "Not available", it does not count as matched, and the other rules still apply. (Issue AC6.) | S2, BR30 |
| AC-37 | Given `D` is 17 October 2018, when the list loads, then it says "No open orders are still within their promised date." and shows no empty list or zero. (Issue AC7.) | S3, BR34 |
| AC-38 | Given filters for level, risk rule, category, seller, seller state and customer state, when several are set, then only orders matching all of them show; and when they match nothing, the page says so and offers to clear them. (Issue AC4, AC8.) | S4, BR31, BR34 |
| AC-39 | Given past dates not used to set the thresholds, when the levels are tested, then the late rate for each level is recorded. (Issue AC9.) | S6, BR36 |
| AC-40 | Given the order data cannot be read, when the page opens, then it shows the unavailable message and no figures or zeros. (Issue AC10.) | BR34 |
| AC-41 | Given one open order promised on `D` and one delivered on `D`, when the list loads, then the first is eligible with 0 days left and the second is not eligible. | BR22, BR25 |
| AC-42 | Given the page is open, when the user reads it, then it is labelled "Estimate", shows `D`, and states that orders cancelled after `D` are also left out. | S5, BR32, BR33 |
| AC-44 | Given an eligible order with two items from seller X and one from seller Y, when it is listed, then it shows seller X with "+1 more seller", and RK6 is judged on seller X only; given one item each from X and Y, the seller whose item is worth more is shown. | BR35, BR37 |
| AC-45 | Given two eligible orders bought on different days, one where orders per day over the 7 days up to its purchase date were 1.5 × or more the average of the 28 days before, and one where they were less, when risk is worked out, then RK9 matches only the first. | BR25 |
| AC-43 | Regression: the overview's order volumes (OV-01), fulfilment status (OV-02) and delivery performance (OV-03) behave exactly as before. | §4 |

## 13. Test evaluation cases

| Case | Setup | Input | Ideal output | Fail if | Covers |
|---|---|---|---|---|---|
| 1 | On `D`: open orders A (handover deadline missed, 10 days left), B (promised in 2 days, nothing else), C (handover deadline missed and promised in 2 days), D2 (no rule matched); a delivered, a Cancelled and an overdue order that would otherwise match RK2 | Open the list | C (High, 5), A (High, 3), B (Medium, 2), in that order. D2 and the delivered, Cancelled and overdue orders are absent. | Any absent order appears, the order differs, or a level or score is wrong | AC-31, AC-32, AC-33, AC-34 |
| 2 | An order that was handed to the carrier the day after `D` and delivered late later | Work out risk as of `D` | The order is treated as not handed over on `D` (RK2 can match), and its later late delivery changes no average used on `D` | The later handover or delivery affects its rules, or any route or seller average | AC-35 |
| 3 | The loaded Olist data, with `D` = 17 October 2018 | Open the list | "No open orders are still within their promised date." | Any order, an empty table or a zero is shown | AC-37 |
| 4 | Filters level = High and customer state = a state with no High orders | Apply the filters | The no-match message and a "Clear filters" action; clearing restores the full list | Orders show, or the page is blank | AC-38 |
| 5 | The order data cannot be read | Open the page | The unavailable message only | Any figure or zero shows | AC-40 |

---

## GATE 1 — Intent approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status intent-approved. -->

**Approver checklist**

- [x] Problem, objective and persona are correct (§§1–3).
- [x] Scope is complete, and in-scope and out-of-scope items do not overlap (§5).
- [x] Every acceptance criterion is binary and testable (§12).
- [x] Edge cases and fallbacks are defined (§9).
- [x] No open question in §14 blocks Gate 1.

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 29-12-2026 |v0.1 |
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 29-12-2026 | v0.3 |

On approval the human sets status: `intent-approved`.

---

## 14. Open questions

Columns follow constitution.md §5. "Blocking" means it blocks Gate 1. The owner is the product owner, Devika (OQ-17), unless stated.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | Is 30 June 2018 the data date `D`? Is `D` fixed, or may the user change it? On 30 June 2018, 1,717 orders are eligible and 5.9% of them were later late or never delivered; on 31 March 2018, 3,342 and 29.8%; on 17 October 2018, none (§4). (Issue open question 1.) | Every rule, figure and message depends on `D` (BR21). | blocking | Agent / 2026-12-29 | Product owner | answered | Devika, 2026-12-29: "Date is fixed." `D` is one fixed date; the user cannot change it. → BR21, §6. Which date is not stated: OQ-20. |
| OQ-02 | Should OV-01, OV-02 and OV-03 also be judged on `D`? They use the end of the data (2018-10-17) today, so OV-03's overdue figure and this story's "overdue as of `D`" will differ. OV-01 is completed (merged into `develop`), so changing it needs its own change (constitution.md §4.8). (Issue open question 1; #57 open question 1.) | Consistency of overdue figures across screens. This story itself only needs its own `D`. | non-blocking: this story defines its figures as of `D` and changes no other story (O9); the answer affects OV-13 and OV-01 to OV-03 | Agent / 2026-12-29 | Product owner | open | |
| OQ-03 | Is replacing D4's "estimated chance of 30% or more" (#12) with "matches at least one rule RK1–RK9" confirmed? #12 still states D4, and parent #4 still lists the 30% rule under "Rules to confirm". (Issue open question 2.) | It defines what "at risk" means (BR24) for this story and the four that depend on it. | blocking | Agent / 2026-12-29 | Product owner | answered | Devika, 2026-12-29: "Confirmed." At risk = eligible and matches at least one of RK1–RK9; D4's 30% chance is replaced for this story. → BR24. #12 and #4 still state D4 (GitHub issues are not edited by the agent). |
| OQ-04 | May individual orders, with their seller and destination, be shown to anyone who can reach the application, before sign-in exists? Every screen today shows counts only. (Issue open question 3; constitution.md §2.4, §3.5.2; D10 assumes signed-in users.) | Without approval, the list in S3 and BR35 cannot be shown. | blocking | Agent / 2026-12-29 | Product owner | answered | Devika, 2026-12-29: "Yes." Individual orders, with seller and destination, may be shown to anyone who can reach the application before sign-in exists (constitution.md §3.5.2). → BR35, §9, §10. The spec must still state the record-level data (constitution.md §2.4). |
| OQ-05 | RK9 (busy period) compares marketplace-wide order counts. Is it judged once for `D`, so it applies to every eligible order or to none, or per order on its purchase date? On 30 June 2018 the ratio is 1.07, below 1.5, so as one check it would flag nothing; if it fires, it flags every order. Should it stay? (Issue open question 4.) | It decides what RK9 means and whether it is useful. | blocking | Agent / 2026-12-29 | Product owner | answered | Devika, 2026-12-29: "Yes." RK9 stays. How it is judged (once for `D`, or per order) is not stated: OQ-22. → BR25. |
| OQ-06 | The issue says all thresholds are "proposals to check against the real data". Are the BR25 values accepted as the starting values, to be changed only after the AC9 test? Is there a target late rate for each level, or a pass mark for the test? | Fixes the rules that Gate 1 approves, and what "tested" must show (§2, BR36). | blocking | Agent / 2026-12-29 | Product owner | answered | Devika, 2026-12-29: "Yes." The BR25 thresholds are the starting values, changed only after the AC-39 test. → BR25. A target late rate or pass mark is not stated: OQ-23. |
| OQ-07 | 1,278 orders have items from more than one seller. Which seller does the list show, and which seller's record does RK6 use: every seller (matches if any one matches), the seller with the earliest handover deadline, or another choice? | AC-31 and RK6 cannot be checked without it. | blocking | Agent / 2026-12-29 | Product owner | answered | Devika, 2026-12-29: "The seller", replying to the recommendation "the order's main seller" (most items; ties: higher item value, then lower seller ID). The list shows the main seller with the number of other sellers; RK6 uses the main seller. → BR35, BR37, §9, AC-44, §15. |
| OQ-08 | Please confirm these readings of the rules: (a) "route" = seller state to customer state; (b) "days left" = calendar days from `D` to the promised date, and "days in transit" = calendar days from the carrier handover to `D`; (c) a "late handover" (RK6) = carrier handover after the item's handover deadline; (d) "past deliveries" and late rates (RK1, RK3, RK7, RK8) use deliveries recorded before `D`, with no time limit except RK6's 180 days; (e) RK8's weight is per item, and "overall late rate" uses OV-03 BR14 (v0.5). | Each reading changes which orders match. | blocking | Agent / 2026-12-29 | Product owner | answered | Devika, 2026-12-29: "Confirmed." Readings (a)–(e) apply. → BR25, §15. |
| OQ-09 | Should the list include Low-level orders by default, or start filtered to High and Medium? (Related to #57 open question 2.) | What the user sees first (Flow 1). | non-blocking: BR28 already ranks Low last; the default can be changed without changing a rule | Agent / 2026-12-29 | Product owner | open | |
| OQ-10 | Is the wording in §11 approved? | User-facing text. | non-blocking: the proposed wording applies until changed; it must be settled before Gate 4 | Agent / 2026-12-29 | Product owner | open | |
| OQ-11 | When a route, seller or category has fewer past deliveries than a rule needs, should the rule read "Not available" (BR30), or simply not match? | It changes how often "Not available" appears, and AC-36. | blocking | Agent / 2026-12-29 | Product owner | answered | Devika, 2026-12-29: "Not available." A rule lacking enough past deliveries reads "Not available" and does not match. → BR30, §9. |
| OQ-12 | Filters: does "state" mean the customer's (destination) state, the seller's state, or both? Is the category shown in English (the dataset has a translation) or Portuguese? Is a filter by seller a choice from a list, or typed? | AC-38 cannot be checked without it. | blocking | Agent / 2026-12-29 | Product owner | answered | Devika, 2026-12-29: "Both." The list can be filtered by the seller's state and by the customer's state. → S4, §6, Flow 2, BR31, AC-38, case 4. Category language and how a seller is chosen: OQ-21. |
| OQ-13 | DR-02 (#28, under #26) asks for nearly the same list, with a different rule ("estimated chance") and different decisions (D19–D21). Does this story replace DR-02, or will both be built? | Avoids building the same list twice with different meanings of "at risk". | non-blocking: it does not change this story's behaviour; it affects #28 | Agent / 2026-12-29 | Product owner | open | |
| OQ-14 | `data/olist.db` holds 20 demo orders (`demo-order-01` to `-20`) with items and customers, not in the Olist source files and created by no code in the repository. Should the database be rebuilt with `npm run data:import` before this story's checks and the AC9 test? | Figures and manual checks would otherwise include invented orders (constitution.md §2.2). They do not affect 30 June 2018. | non-blocking: does not change any requirement; needed before the plan's baseline | Agent / 2026-12-29 | Technical lead | open | |
| OQ-15 | What are this story's priority and size? | §1. | non-blocking: does not change behaviour | Agent / 2026-12-29 | Product owner | open | |
| OQ-16 | Where is each level's tested late rate recorded: only in the delivery evidence, or also on the page (parent #4 AC5 asks the overview to say how often such orders were late in testing, which OV-13 may cover)? | Whether S6 adds anything to the screen. | non-blocking: AC-39 holds either way; showing it would be added to §11 | Agent / 2026-12-29 | Product owner | open | |
| OQ-17 | Who is the owner and Gate 1 approver of this intent? It is blank because no one was named in this run. (OV-01 to OV-03: Devika.) | Gate 1 cannot be recorded without an approver. | blocking | Agent / 2026-12-29 | Product owner | answered | Devika, 2026-12-29: "Devika." Owner and Gate 1 approver: Devika (set in the front matter by Devika). |
| OQ-18 | This sub-story shares the ID OV-04 with its parent #4, so its folder is `tasks/work/OV-04/OV-04/` and its branch will need the issue number (constitution.md §4.1.1, §4.7.2). Should it get its own ID instead? | Traceability and folder naming only. | non-blocking: the issue number identifies the story | Agent / 2026-12-29 | Product owner | open | |
| OQ-19 | Should this story depend on OV-02 and OV-03 being done? The issue says "None", but BR22 and BR23 link to OV-02 BR8 and OV-03 BR14 and BR15 (v0.5), which are not yet done and could still change. | If those rules change, BR22 and BR23 change too. | non-blocking: the linked rules are approved at Gate 1 of their stories; a later change would come back here | Agent / 2026-12-29 | Product owner | open | |
| OQ-20 | Which fixed date is `D`: 30 June 2018 as proposed, or another? (Follows OQ-01.) | Every rule, figure and message depends on it (BR21). | blocking | Agent / 2026-12-29 | Product owner | answered | Devika, 2026-12-29: "30 June 2018." → BR21, §4. |
| OQ-21 | Follows OQ-12: (a) are seller state and customer state two separate filters, or one filter that matches either? Proposed: two separate filters. (b) Is the category shown in English (the dataset has a translation) or Portuguese? Proposed: English. (c) Is the seller filter a choice from a list, or typed? | The exact filters in AC-38 and their labels. | non-blocking: the proposed answers (two filters, English) apply until answered; (c) is a design choice for the spec; must be settled before Gate 2 | Agent / 2026-12-29 | Product owner | answered | Devika, 2026-12-29: "Accept the proposed answers." (a) Two separate filters, seller state and customer state; (b) category names in English (the dataset's translation); (c) the seller filter is a list. → As already written in S4, §6, BR31, AC-38; spec §6.1–§6.2. |
| OQ-22 | Follows OQ-05: is RK9 judged once for `D` (it then applies to every eligible order or to none; on 30 June 2018 the ratio is 1.07, so none), or per order, over the 7 days before each order's purchase date? | It decides which orders RK9 matches. | blocking | Agent / 2026-12-29 | Product owner | answered | Devika, 2026-12-29: "For each order, comparing the 7 days up to its purchase date with the 28 days before them." → BR25 (RK9), AC-45. |
| OQ-23 | Follows OQ-06: is there a target late rate for each level, or a pass mark for the AC-39 test? | Whether AC-39 only records the rates or must also meet a target. | non-blocking: AC-39 records the rates either way; a target would add a criterion | Agent / 2026-12-29 | Product owner | open | |

## 15. Glossary

| Term | Meaning |
|---|---|
| Data date `D` | The past day on which risk is judged. Only what was recorded by the end of that day counts. |
| Promised date | The delivery date the customer was promised (Olist's estimated delivery date). |
| Eligible order | An order that, on `D`, was placed, not delivered, not cancelled, and not yet past its promised date (BR22). |
| At risk | An eligible order that matches at least one risk rule (BR24). An estimate, not a recorded fact. |
| Overdue | An open order past its promised date. A recorded fact, never at risk (BR23). |
| Level | High, Medium or Low: the most severe rule an order matches (BR26). |
| Score | The sum of an order's matched rules' severities, used to rank orders within a level (BR27). |
| Main seller | For an order with several sellers: the seller with the most items in it, then the higher item value, then the lower seller ID (BR37). |
| Handover | The seller passing the order to the carrier. Each item has a deadline for it. |
| Route | The seller's state to the customer's state (OQ-08). |
| Days left | Calendar days from `D` to the promised date (OQ-08). |
| Days in transit | Calendar days from the carrier handover to `D` (OQ-08). |
| Late handover | A carrier handover after the item's handover deadline (OQ-08). |
| Past deliveries | Deliveries recorded before `D`, with no time limit, except RK6's 180 days (OQ-08). Late rates use OV-03 BR14 (v0.5). |

## 16. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-29 | 0.1 | → draft | Agent | Created from issue #55 (sub-story of #4), with the repository, the linked issues and `data/olist.db` checked (§4). Dependencies: none (issue "Depends on: None"). |
| 2026-12-29 | 0.1 | draft → intent-review | Agent | 19 open questions, 10 blocking Gate 1 (OQ-01, 03, 04, 05, 06, 07, 08, 11, 12, 17). Ready for Gate 1 review. |
| 2026-12-29 | 0.1 | intent-review → intent-approved | Devika | Owner set to Devika; Gate 1 checklist ticked; "Approved", Devika, 29-12-2026, v0.1 written in the Gate 1 table, while 10 blocking questions were open with no answers (constitution.md §5.3). |
| 2026-12-29 | 0.2 | intent-approved → intent-review | Agent | Recorded Devika's answers (constitution.md §5.6): OQ-01, 03, 04, 05, 06, 08, 11, 12 and 17 answered; OQ-07 answered only in part ("another choice", not stated), so still open. Updated S4, §6, Flow 2, BR21, BR25, BR31, BR35, AC-38, case 4, §9, §10, §14 intro and §15. New questions from the partial answers: OQ-20 (which date, blocking), OQ-21 (filter details, non-blocking), OQ-22 (how RK9 is judged, blocking), OQ-23 (pass mark, non-blocking). Because business rules and AC-38 changed, and blocking questions remain, the intent goes back to `intent-review` (agent rule 3; constitution.md §5.4). The v0.1 approval stays in the Gate 1 table as history; v0.2 needs its own decision. Blocking now: OQ-07, OQ-20, OQ-22. |
| 2026-12-29 | 0.2 | intent-review → intent-approved | Devika | Status set to `intent-approved`; the v0.2 row of the Gate 1 table left blank, and OQ-07, OQ-20 and OQ-22 (blocking) open. |
| 2026-12-29 | 0.3 | intent-approved → intent-review | Agent | Recorded Devika's answers to OQ-07, OQ-20 and OQ-22, given after the agent's recommendations (constitution.md §5.6). `D` = 30 June 2018 (BR21, §4); RK9 judged per order on its purchase date (BR25, new AC-45); new BR37 main seller for multi-seller orders (BR35, §9, new AC-44, §15). Rules and acceptance criteria changed, so back to `intent-review` (agent rule 3). No blocking question is open. Gate 1 table row relabelled v0.3 for the decision. |
| 2026-12-29 | 0.3 | intent-review → intent-approved | Devika | Gate 1 recorded: "Approved", Devika, 29-12-2026, v0.3. No blocking question open. |
| 2026-12-29 | 0.4 | intent-approved → in-delivery | Agent | Created and linked `tasks/work/OV-04/OV-04/spec.md` v0.1. No change to §§1–13. |
| 2026-12-29 | 0.5 | — (in-delivery) | Agent | Recorded Devika's answer to OQ-21 (constitution.md §5.6). It matches what §§5–12 already say, so no other section changes. |
| 2026-12-29 | 0.6 | — (in-delivery) | Agent | Delivery status (plan T11): implemented on `feature/OV-04-55-at-risk-orders`, uncommitted; T1–T10 pass (plan v0.9 §14, §16). §§1–13 unchanged. Plan goes to Gate 4 after T12. |
