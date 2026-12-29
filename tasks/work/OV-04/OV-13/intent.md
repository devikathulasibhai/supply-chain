---
intent_id: OV-13
title: Clickable risk count and risk breakdown page
status: in-delivery
version: 0.4
owner: Devika
created: 2026-12-29
last_updated: 2026-12-29
spec: tasks/work/OV-04/OV-13/spec.md
issue: 57
parent: OV-04 (#4)
depends_on: ["OV-04 (#55)"]
related_docs:
  - constitution.md
  - CLAUDE.md
  - docs/architecture.md
  - docs/domain.md
  - https://github.com/devikathulasibhai/supply-chain/issues/57  # OV-13 Clickable risk count and risk breakdown page: source of this intent
  - https://github.com/devikathulasibhai/supply-chain/issues/4   # OV-04 View orders at risk of late delivery (parent)
  - https://github.com/devikathulasibhai/supply-chain/issues/10  # OV-10 Narrow the overview with filters (out of scope here)
  - tasks/work/OV-04/OV-04/intent.md                             # BR21–BR37 (v0.6, done): D, rules RK1–RK9, levels, the at-risk list
  - tasks/work/OV-04/OV-04/spec.md                               # the at-risk list and its risk filter (v0.5, done)
  - tasks/work/OV-03/intent.md                                   # BR15 overdue, BR17 no outcome recorded (v0.5, merged)
---

# Clickable risk count and risk breakdown page — Intent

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

(Paths: this story's spec goes in `tasks/work/OV-04/OV-13/spec.md`, per constitution.md §4.1, not `docs/specs/`.)

## 1. Summary

| Field | Value |
|---|---|
| Problem | The at-risk orders list (OV-04, #55) shows each order, but nowhere shows how many orders are at risk, or which risks cause most of them. The overview says nothing about risk at all. A user cannot see the size of the problem, or its biggest cause, without paging through the list (issue #57, User story and Description). |
| Outcome | The overview shows the number of orders at risk on `D`, labelled "Estimate", as a control that opens a risk breakdown page. That page shows, for each of the nine risks, how many at-risk orders it affects and its severity, with a link to the list filtered to that risk; the counts by level; and, separately, the orders already overdue on `D`. No AI is used. |
| Priority | Not stated in the issue. It is the third sub-story of #4 in build order (§14 OQ-12). |
| Size | Not stated in the issue (§14 OQ-12). |

## 2. Primary objective

An operations user can see, from the overview, how many orders are at risk on `D`, and in one step see which risks are behind them, biggest first, so that they can start with the biggest cause. Baseline: no screen shows any at-risk count today (§4). Target: the overview total, the level counts and the risk counts always agree with the at-risk list for the same `D` (issue AC7, AC8).

## 3. Target persona

| Type | Actor | Role | Goal | What they already know |
|---|---|---|---|---|
| Primary | Operations user | Follows up orders with sellers and carriers | See how big the risk is and which cause to tackle first, then open the orders behind that cause | The overview (OV-01 to OV-03); the at-risk orders list, its rules and levels (OV-04, #55) |
| Secondary | None | — | The issue names no other actor. |

## 4. Context and current state

Checked against the repository, the GitHub issues and a clean copy of the Olist data (built from the CSVs; `data/olist.db` holds 20 extra demo orders, placed in October 2018, which do not affect `D`) on 2026-12-29. Figures are for `D` = 30 June 2018 (OV-04 BR21, v0.6), worked out with the OV-04 rules as built.

| Aspect | Current state | Source |
|---|---|---|
| Parent and dependency | #4 has five sub-stories. OV-04 (#55) and DR-04 (#56) are `done` (intent, spec and plan). OV-04's code is on `feature/OV-04-55-at-risk-orders` and DR-04's is uncommitted on `feature/DR-04-56-risk-reasons`; neither is merged into `develop` yet. #57 depends only on #55, so it may start. | `tasks/work/OV-04/`; issue #57 "Depends on" |
| What the overview shows today | Order volumes (OV-01), fulfilment status (OV-02) and delivery performance (OV-03), all for the chosen period, judged at the end of the data (17 October 2018). All three are merged into `develop` (completed). Nothing about risk. | `tasks/work/OV-0{1,2,3}/`; `git log origin/develop` |
| The at-risk list | Page `/risks/orders`: the at-risk orders on `D`, ranked, labelled "Estimate · as of 30 June 2018", with filters including one risk (RK1–RK9), each order's reasons (DR-04), and paging (50 a page). A link such as `/risks/orders?risk=RK2` already opens it filtered to RK2. It shows "Page 1 of 14" but not the number of matching orders. | OV-04 intent BR31, BR32 (v0.6); OV-04 spec §6.2 (v0.5); `apps/web/src/pages/AtRiskOrdersPage.tsx` |
| Rules, levels and `D` | RK1–RK9 with their names and severities, the levels High, Medium and Low, and `D` are owned by OV-04 and are not changed here. | OV-04 intent BR21, BR24–BR27 (v0.6) |
| At-risk orders on `D` | 672 orders: High 75, Medium 543, Low 54. 562 match one risk, 97 two and 13 three. | clean data (queried) |
| Orders per risk on `D` | RK7 Long distance 466, RK6 Seller often ships late 132, RK8 Slow category or heavy item 92, RK3 Stuck in transit 42, RK2 Handover deadline missed 32, RK4 Promised date near 14, RK5 Payment approved late 11, RK1 Not enough travel time 6, RK9 Busy period 0. They add up to 795, more than 672, because one order can have several risks. | clean data (queried) |
| Overdue on `D` | 1,577 open orders were past their promised date on `D`. 155 of them were 1 to 45 days past it, and 1,422 more than 45 days past. OV-03 counts an order more than 45 days past as "No outcome recorded", not overdue (OV-03 BR17, v0.5). | clean data (queried); §14 OQ-03 |
| Overdue on the overview today | OV-03 judges overdue at the end of the data (17 October 2018): 4 overdue and 1,733 with no outcome recorded. A figure as of `D` will differ from it (issue open question 1). | OV-03 BR15, BR17 (v0.5); clean data (queried); §14 OQ-01 |
| Opening a page by its address | In development, every address opens the app, so `/risks/orders` and a new `/risks` page open directly and on refresh. Nothing serves the app in production yet, for any page. | `docs/architecture.md` §A7; §14 OQ-10 |
| Pages and menu | Two pages: the overview and the at-risk orders list. The menu has Dashboard and At-risk orders; Orders, Products, Sellers and Inventory are shown but cannot be opened. | `apps/web/src/components/AppLayout.tsx` |
| Data exposure | This story shows only counts: no order, seller or customer. | Issue #57; constitution.md §2.4 |
| AI | Not used. The issue lists AI as out of scope. | Issue #57 |
| Does not exist yet | Any at-risk count, any count by risk or by level, any overdue figure as of `D`, the `/risks` page. | verified absent |

## 5. Scope

### 5.1 In scope

| ID | Item |
|---|---|
| S1 | The number of orders at risk on `D`, on the overview, labelled "Estimate" with `D`, opening the risk breakdown page (BR47, BR48, BR49). |
| S2 | A risk breakdown page at `/risks` with, for each of the nine risks, its name, the number of at-risk orders it affects and its severity in words (BR50, BR51). |
| S3 | The counts by level (High, Medium, Low) and the total on that page (BR47, BR52). |
| S4 | A link from each risk with orders to the at-risk list filtered to that risk (BR53). |
| S5 | A separate figure for orders already overdue on `D`, not part of the total (BR54). |
| S6 | The messages for no orders at risk and for data that cannot be read (BR55, BR56). |

### 5.2 Out of scope

| ID | Item | Owner or reason |
|---|---|---|
| O1 | New risk rules, or changes to the rules, thresholds, levels, scores or `D` | OV-04 (#55), done (issue #57, Out of scope; constitution.md §4.8) |
| O2 | Trends over time | Issue #57, Out of scope |
| O3 | Overview filters, and making the at-risk figures follow the overview's period | OV-10 (#10) (issue #57, Out of scope) |
| O4 | AI of any kind | Issue #57, Out of scope |
| O5 | Changing what the overview's existing sections show, including OV-03's overdue figure and its date | OV-01 to OV-03, completed (constitution.md §4.8; §14 OQ-01) |
| O6 | Changing the at-risk list, including showing its number of matching orders | OV-04 (#55), done (§14 OQ-07) |
| O7 | Setting up how the app is served in production | Not decided for any page (`docs/architecture.md` §A7; §14 OQ-10) |
| O8 | Links from the level counts or the overdue figure | Not asked for in the issue (§14 OQ-06) |

## 6. Inputs and preconditions

| Input | Required | Business validation rule | Source |
|---|---|---|---|
| The at-risk orders on `D`, with their levels and matched risks | Yes | As defined by OV-04 BR21–BR30 (v0.6), unchanged | OV-04 (#55) |
| The open orders past their promised date on `D` | Yes | OV-03 BR15 and BR17 (v0.5), with `D` as the reference day (§14 OQ-01, OQ-03) | Olist data |
| A risk chosen on the breakdown page | No | Only a risk with at least one order can be chosen (BR53) | The user |

**Preconditions**

- OV-04 (#55) is done.
- The Olist dataset is loaded.

## 7. Expected behavior (user view)

**Flow 1: From the overview to the breakdown**

1. The user opens the overview. Below the existing sections (§14 OQ-08), they see "Orders at risk" with the total, labelled "Estimate · as of 30 June 2018" (BR48).
2. They select the total with the mouse, or reach it with the keyboard and press Enter or Space. It shows that it can be selected when hovered or focused (BR49).
3. The risk breakdown page opens at `/risks`. Back returns them to the overview (BR49).

**Flow 2: Read the breakdown**

1. The page shows the total, labelled "Estimate" with `D`, and the counts for High, Medium and Low, which add up to the total (BR52).
2. It lists all nine risks, biggest count first (§14 OQ-05), each with its name, count and severity in words, including risks with 0 (BR50).
3. It says "One order can have more than one risk, so these counts can add up to more than the total." (BR51).
4. Separately, it shows "Overdue as of 30 June 2018" with its count, and says that these orders are not in the total (BR54).

**Flow 3: Open the orders behind a risk**

1. The user selects a risk with orders.
2. The at-risk orders list opens, filtered to that risk; it holds as many orders as the risk's count (BR53).
3. A risk with 0 orders cannot be selected (BR53).

**Flow 4: Nothing at risk, or no data**

1. If no order is at risk on `D`, the overview reads "No orders at risk", which cannot be selected; `/risks` still opens and says the same (BR55).
2. If risk cannot be worked out, the overview's figure reads "Not available" with the reason, and the overview's other sections still work; `/risks` shows its unavailable message and no counts (BR56).

## 8. Business rules

Rule numbers continue the project-wide numbering (DR-04 ends at BR46). Rules owned by other stories are linked, not copied.

| ID | Rule |
|---|---|
| BR47 | The total must be the number of orders at risk on `D` (OV-04 BR24, v0.6), each counted once, at every level, Low included (§14 OQ-02). |
| BR48 | On the overview, the total must be labelled "Estimate" and must show `D` beside it (OV-04 BR32, v0.6). (Issue AC1.) |
| BR49 | When the total is more than 0, selecting it with the mouse, Enter or Space must open `/risks`, it must look selectable when hovered or focused, and Back must return to the overview. (Issue AC2, AC4.) |
| BR50 | `/risks` must show every one of the nine risks RK1–RK9, each with its name and severity in words as in OV-04 BR25 (v0.6), and the number of at-risk orders that match it, including risks with 0. They are listed by count, highest first, then by rule number (§14 OQ-05). (Issue AC5.) |
| BR51 | An order must count once in the total and once under each risk it matches, and the page must say "One order can have more than one risk, so these counts can add up to more than the total." (Issue AC6.) |
| BR52 | The orders under all nine risks, each counted once, must be the same orders as the total; and the High, Medium and Low counts (OV-04 BR26, v0.6) must add up to the total. (Issue AC7.) |
| BR53 | Selecting a risk with at least one order must open the at-risk orders list filtered to that risk (OV-04 BR31, v0.6), holding exactly that risk's count of orders. A risk with 0 orders must not be selectable. (Issue AC8; §14 OQ-06.) |
| BR54 | `/risks` must show, apart from the total, the number of orders overdue as of `D`: open orders past their promised date on `D` (OV-03 BR15, v0.5, with `D` as the reference day) and not more than 45 days past it (OV-03 BR17, v0.5). It must be labelled "Overdue as of 30 June 2018" (with `D`), and these orders must never be in the total (OV-04 BR23, v0.6). (Issue AC10; §14 OQ-01, OQ-03.) |
| BR55 | When no order is at risk on `D`, the overview must read "No orders at risk" and must not be selectable, and `/risks` must still open and say "No orders at risk". (Issue AC9; constitution.md §2.2.) |
| BR56 | When risk cannot be worked out, the overview's figure must read "Not available" with the reason (§11), no number or zero must be shown in its place, and the overview's other sections must work as before. `/risks` must show its unavailable message and no counts. (Issue AC11; constitution.md §2.2.) |
| BR57 | Opening `/risks` directly by its address, or refreshing it, must show the same page as arriving from the overview. (Issue AC3; §14 OQ-10.) |
| BR58 | The total, the level counts and the risk counts must always agree with the at-risk orders list for the same `D`. (Issue Technical notes.) |

## 9. Missing context, edge cases and fallbacks

| Situation | Expected behavior | Related IDs |
|---|---|---|
| Invalid input | N/A: the user enters nothing. Only risks with orders can be selected. | BR53 |
| Missing permission | N/A today: there is no sign-in. Only counts are shown, to anyone who can reach the app. | constitution.md §2.4, §3.5 |
| Wrong state or conflict | N/A: the page only reads, as of the fixed `D`. | BR58 |
| Dependency unavailable | The risk data cannot be read: the overview figure reads "Not available" with the reason, the other overview sections still work, and `/risks` shows its unavailable message only. | BR56, AC-67 |
| Duplicate action | Selecting the total or a risk again opens the same page; the counts are the same each time. | BR58 |
| No order at risk on `D` (including no eligible order at all) | "No orders at risk" on the overview, not selectable; `/risks` says the same, still lists the nine risks with 0, none selectable, and still shows the overdue figure. | BR50, BR55, AC-65 |
| A risk with 0 orders (RK9 on `D`) | Listed with 0, not selectable. | BR50, BR53 |
| Two risks with the same count | Listed by rule number. | BR50, §14 OQ-05 |
| An order more than 45 days past its promise on `D` (1,422 on `D`) | Not counted as overdue (OV-03 BR17); shown as "No outcome recorded" (§14 OQ-03). Never in the total. | BR54 |
| No overdue order on `D` | The overdue figure shows 0. | BR54 |
| A rule reads "Not available" for an order | The order is not counted under that risk, as in the list (OV-04 BR30). | BR52, BR58 |
| `/risks` opened directly or refreshed | The same page. | BR57 |
| The overview's period changes | The at-risk figure does not change: it is always as of `D`, and says so. | BR48, O3 |
| This intent is silent or ambiguous | Follow the project docs (`related_docs`). If following them would change scope, a business rule or an acceptance criterion, record it in §14 and set status `intent-review`. | §14 |

## 10. Constraints

| Level | Constraint |
|---|---|
| Must | Read the data only; never change it (constitution.md §2.1). |
| Must | Use OV-04's rules, levels, `D` and "Not available" results unchanged, and the same at-risk orders as the list (issue #57; constitution.md §4.8). |
| Must | Only add to the overview and the app; never change what OV-01 to OV-04 and DR-04 show or do (constitution.md §4.8.2). |
| Must | Show counts only: no order, seller or customer (constitution.md §2.4). |
| Must | No AI (issue #57). |
| Should | Keep the risk figures clearly separate from the overview's period-based figures, since they are judged on a different day. |

## 11. User-facing messages

Proposed wording, to be confirmed (§14 OQ-04). The sentence in BR51 is the issue's own.

| Situation | Message shown |
|---|---|
| Overview: section heading | "Orders at risk" |
| Overview: label beside the total | "Estimate · as of 30 June 2018" (as on the at-risk list, OV-04 §11) |
| Overview: what selecting the total does (for screen readers) | "{n} orders at risk: see the risks behind them" |
| No order at risk (overview and `/risks`) | "No orders at risk" (issue AC9) |
| Overview: risk cannot be worked out | "Not available: the order data cannot be read right now." |
| `/risks`: page title | "Risk breakdown" |
| `/risks`: total | "{n} orders at risk", with "Estimate · as of 30 June 2018" |
| `/risks`: counts by level | "High {n} · Medium {n} · Low {n}" |
| `/risks`: one risk | "{risk name}", "{severity}", "{n} orders" ("1 order" for one) |
| `/risks`: counting note | "One order can have more than one risk, so these counts can add up to more than the total." (issue AC6) |
| `/risks`: overdue | "Overdue as of 30 June 2018: {n}", with "Open orders already past their promised date. They are not in the total." |
| `/risks`: no outcome recorded | "No outcome recorded: {n}", with "Open orders more than 45 days past their promised date. They are not counted as overdue." (§14 OQ-03) |
| `/risks`: data cannot be read | "The risk breakdown is not available right now." |

## 12. Acceptance criteria

Numbering continues after DR-04 (AC-56).

| ID | Criterion | Covers |
|---|---|---|
| AC-57 | Given at-risk orders exist on `D`, when the overview loads, then it shows the total as a selectable control labelled "Estimate", with `D` beside it. (Issue AC1.) | S1, BR47, BR48 |
| AC-58 | Given the total on the overview, when the user selects it with the mouse, or focuses it with the keyboard and presses Enter or Space, then `/risks` opens; and the control looks different when hovered and when focused. (Issue AC2.) | S1, BR49 |
| AC-59 | Given `/risks` is opened directly by its address, or refreshed, when it loads, then it shows the same content as when opened from the overview. (Issue AC3.) | BR57 |
| AC-60 | Given the user opened `/risks` from the overview, when they press Back, then the overview shows again. (Issue AC4.) | BR49 |
| AC-61 | Given `/risks` loads, when the risks are shown, then all nine appear, each with its name, its count and its severity in words, including those with 0, ordered by count, highest first, then by rule number. (Issue AC5.) | S2, BR50 |
| AC-62 | Given an order that matches two risks, when the counts are shown, then it counts once in the total and once under each of the two risks, and the page says "One order can have more than one risk, so these counts can add up to more than the total." (Issue AC6.) | S2, BR51 |
| AC-63 | Given the orders under all nine risks, when duplicates are removed, then they are exactly the orders in the total; and the High, Medium and Low counts add up to the total. (Issue AC7.) | S3, BR52 |
| AC-64 | Given a risk with orders, when the user selects it, then the at-risk orders list opens filtered to that risk and holds exactly that many orders; and a risk with 0 orders cannot be selected. (Issue AC8.) | S4, BR53 |
| AC-65 | Given no order is at risk on `D`, when the overview loads, then it reads "No orders at risk" and cannot be selected; and `/risks` still opens and says "No orders at risk". (Issue AC9.) | S6, BR55 |
| AC-66 | Given orders overdue on `D`, when `/risks` loads, then they show separately as "Overdue as of 30 June 2018" with their count, are not in the total, and an order more than 45 days past its promise is not counted as overdue. (Issue AC10.) | S5, BR54 |
| AC-67 | Given risk cannot be worked out, when the overview loads, then the figure reads "Not available" with the reason and no number, and the order volumes, fulfilment status and delivery performance still work; and `/risks` shows its unavailable message and no counts. (Issue AC11.) | S6, BR56 |
| AC-68 | Given the data on `D`, when the overview, `/risks` and the at-risk list are compared, then the total, each level count and each risk count equal the number of orders the list holds with no filter, with that level, and with that risk. | BR58 |
| AC-69 | Regression: the overview's order volumes (OV-01), fulfilment status (OV-02) and delivery performance (OV-03), and the at-risk orders list with its reasons (OV-04, DR-04), behave exactly as before. | §4, §10 |

## 13. Test evaluation cases

| Case | Setup | Input | Ideal output | Fail if | Covers |
|---|---|---|---|---|---|
| 1 | The clean Olist data, `D` = 30 June 2018 | Open the overview | "Orders at risk" 672, "Estimate · as of 30 June 2018", selectable | Another number, no label or date, or not selectable | AC-57 |
| 2 | As case 1 | Select the total with Enter, then press Back | `/risks` opens; Back shows the overview | The page does not open, or Back does not return | AC-58, AC-60 |
| 3 | As case 1 | Open `/risks` | Total 672; High 75 · Medium 543 · Low 54; RK7 466, RK6 132, RK8 92, RK3 42, RK2 32, RK4 14, RK5 11, RK1 6, RK9 0, in that order, each with its severity; the counting note; "Overdue as of 30 June 2018: 155"; "No outcome recorded: 1,422" | A risk is missing, a count, order or severity differs, the note is missing, or overdue is in the total | AC-61, AC-62, AC-63, AC-66 |
| 4 | As case 1 | Select RK2 | The list opens filtered to RK2, with 32 orders (one page); RK9 cannot be selected | The list is not filtered, holds another number of orders, or RK9 can be selected | AC-64, AC-68 |
| 5 | Order A matches RK2 and RK4; order B matches RK4 only | Open `/risks` | Total 2; RK2 1, RK4 2; High 1, Medium 1 | A counts twice in the total, or is missing under RK2 or RK4 | AC-62, AC-63 |
| 6 | No order at risk on `D` | Open the overview, then `/risks` directly | "No orders at risk", not selectable; `/risks` says the same, lists nine risks with 0 | A 0 is shown as a link, or `/risks` fails | AC-65, AC-59 |
| 7 | The risk data cannot be read | Open the overview | "Not available: the order data cannot be read right now."; the other three sections still show | A number or zero shows, or another section fails | AC-67 |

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
| OQ-01 | OV-03 counts overdue orders at the end of the data (17 October 2018: 4 overdue), so its figure will differ from this page's unless both use `D`. Which date should apply? (Issue open question 1; also OV-04 intent OQ-02, open.) | Two overdue figures on two screens. OV-03 is completed, so changing its date would change a completed story (constitution.md §4.8.3). | non-blocking: this story changes no other story (O5); each figure names its own date | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: this page uses `D` and labels its figure "Overdue as of 30 June 2018"; OV-03's overview figure stays as it is. Making OV-01 to OV-03 use `D` would be its own change, under OV-04 intent OQ-02 (2026-12-29). Relied on by: BR54, O5, §6, AC-66. |
| OQ-02 | Should the total include Low orders? (Issue open question 2; related to OV-04 intent OQ-09, open.) | The total and the level counts (issue AC7). | non-blocking: changes only which levels are counted | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: yes. The at-risk list includes Low orders, and issue AC7 says the low, medium and high counts add up to the total (2026-12-29). On `D`: 54 Low of 672. Relied on by: BR47, BR52, AC-63, §13 case 3. |
| OQ-03 | OV-03 counts an open order more than 45 days past its promise as "No outcome recorded", not overdue (BR17). On `D`, 155 orders are 1–45 days past and 1,422 more than 45. Does "Overdue as of `D`" follow that limit, and is the no-outcome number shown too? | Whether the overdue figure is 155 or 1,577, and whether 1,422 open orders are shown at all. | non-blocking: it changes one figure and one line, not the rest of the page | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: yes to both, as OV-03 does on the overview: overdue as of `D` is 155, and "No outcome recorded: 1,422" is shown beside it as a limitation; neither is in the total (2026-12-29). Relied on by: BR54, §9, §11, AC-66, §13 case 3. |
| OQ-04 | Is the wording in §11 approved? | User-facing text. | non-blocking: the proposed wording applies until changed; must be settled before Gate 4 | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: the wording in §11, using the issue's own sentences where it gives them ("Estimate", "No orders at risk", the counting note, "Overdue as of [D]", "Not available") and OV-04's estimate label (2026-12-29). Relied on by: §11, BR48, BR51, BR54–BR56, AC-57, AC-62, AC-65 to AC-67, §13. |
| OQ-05 | In what order are the nine risks listed: by count, biggest first, or by rule number RK1–RK9? | What the user sees first (AC-61). | non-blocking: changes only the order | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: by count, highest first, so the biggest cause is first, as the user story asks; ties by rule number (2026-12-29). Relied on by: BR50, Flow 2, AC-61, §13 case 3. |
| OQ-06 | Should the High, Medium and Low counts, and the overdue figure, also be selectable? The issue asks for links from each risk only. The list can already be filtered by level, but it never holds overdue orders. | Whether the page offers more links than the issue asks for. | non-blocking: adds links only | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: no; only risks with orders are selectable, as the issue says (O8). A level link could be added later without changing a rule (2026-12-29). Relied on by: BR53, O8. |
| OQ-07 | Issue AC8 says the filtered list's "row count matches". The list shows 50 orders a page and, with no filter, "Page 1 of 14", not the number of orders it holds. Should the list show that number? | How a user can check that the counts match. | non-blocking: AC-64 can be checked without it; showing it would change OV-04, which is done (constitution.md §4.8.3) | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: no change to the list (O6). The match is checked as the number of orders the filtered list holds across its pages (AC-64, AC-68). Showing the number would be a change to OV-04, approved there first (2026-12-29). Relied on by: O6, BR53, AC-64, AC-68. |
| OQ-08 | Where on the overview does "Orders at risk" go: above the existing sections, or below them? | Layout only. | non-blocking: changes no figure | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: below the existing sections, so nothing OV-01 to OV-03 show moves (2026-12-29). Relied on by: Flow 1. |
| OQ-09 | Does `/risks` get its own menu item? The issue does not ask for one. | How users find the page other than from the overview. | non-blocking: adds a link only | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: no new menu item; the page is reached from the overview and by its address (2026-12-29). Relied on by: Flow 1. |
| OQ-10 | The issue says production must serve the app for `/risks`, or opening its address directly will fail. Nothing serves the app in production yet, for any page, including `/risks/orders` (`docs/architecture.md` §A7). Is setting that up part of this story? | AC-59 outside development. | non-blocking: AC-59 holds wherever the app is served as it is today | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: no (O7). `/risks` must open directly wherever `/risks/orders` does; the production serving decision stays with `docs/architecture.md` §A7 and applies to every page at once (2026-12-29). Relied on by: BR57, O7, AC-59. |
| OQ-11 | Who is the owner and Gate 1 approver of this intent? It is blank because no one was named in this run (OV-04 and DR-04: Devika). | Gate 1 needs an approver. | non-blocking: the approver is recorded at Gate 1, by the approver or the skill's gate command | Agent / 2026-12-29 | Product owner | answered | Devika, recorded at Gate 1 (2026-12-29): owner and Gate 1 approver Devika. |
| OQ-12 | What are this story's priority and size? | §1. | non-blocking: does not change behaviour | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-29). Assumed by agent: not set; it is next in #4's build order after DR-04 (2026-12-29). Relied on by: §1. |

## 15. Glossary

| Term | Meaning |
|---|---|
| Total | The number of orders at risk on `D`, each counted once (BR47). |
| Risk | One of the nine risk rules RK1–RK9, with its name and severity (OV-04 BR25). |
| Risk breakdown | The `/risks` page: the total, the counts by level and by risk, and the overdue figure. |
| Overdue as of `D` | An open order past its promised date on `D`, and not more than 45 days past it (BR54). Never at risk. |
| No outcome recorded | An open order more than 45 days past its promised date on `D` (OV-03 BR17, with `D`). |
| Data date `D`, at risk, level, severity, "Estimate", "Not available" | As defined in OV-04's glossary (`tasks/work/OV-04/OV-04/intent.md` §15, v0.6). |

## 16. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-29 | 0.1 | → draft | Agent | Created from issue #57 (sub-story of #4), with the repository, the linked issues and a clean copy of the Olist data checked (§4). Dependency OV-04 (#55) is done. |
| 2026-12-29 | 0.1 | draft → intent-review | Agent | 12 open questions: 11 `assumed` (OQ-01 to OQ-10, OQ-12), 1 `open` under constitution.md §5.3 (OQ-11, the approver), none blocking Gate 1. Ready for Gate 1 review. |
| 2026-12-29 | 0.2 | intent-review → intent-approved | Agent | Approval recorded from the user's instruction (`/supply-chain 57 approve intent`, confirmed "yes"; skill §2.1): Gate 1 "Approved", Devika, 2026-12-29, v0.1; checklist ticked; owner Devika. Assumptions OQ-01 to OQ-10 and OQ-12 accepted at Gate 1; OQ-11 answered. |
| 2026-12-29 | 0.3 | intent-approved → in-delivery | Agent | Created and linked `tasks/work/OV-04/OV-13/spec.md` v0.1 (`spec-review`). §§1–13 unchanged. |
| 2026-12-29 | 0.4 | in-delivery (no change) | Agent | Delivery status: built on `feature/OV-13-risk-breakdown` (plan T2–T7); M2, the look at the running app, signed off by Devika (2026-12-29). §§1–15 unchanged. |
