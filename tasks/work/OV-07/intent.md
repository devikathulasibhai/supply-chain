---
intent_id: OV-07
title: View demand trends
status: in-delivery
version: 0.6
owner: Devika
created: 2026-12-30
last_updated: 2026-12-30
spec: tasks/work/OV-07/spec.md
issue: 7
parent: null
depends_on: []
related_docs:
  - constitution.md
  - CLAUDE.md
  - docs/architecture.md
  - docs/domain.md
  - https://github.com/devikathulasibhai/supply-chain/issues/7   # OV-07 View demand trends: source of this intent
  - https://github.com/devikathulasibhai/supply-chain/issues/12  # Supply chain overview: decisions D1, D9, D10
  - https://github.com/devikathulasibhai/supply-chain/issues/13  # Demand outlook: decisions D13, D14
  - https://github.com/devikathulasibhai/supply-chain/issues/8   # OV-08 View expected demand: same data date and demand measure
  - https://github.com/devikathulasibhai/supply-chain/issues/10  # OV-10 Narrow the overview with filters
  - https://github.com/devikathulasibhai/supply-chain/issues/14  # DM-01 View historical demand: the full demand page
  - https://github.com/devikathulasibhai/supply-chain/issues/18  # DM-05 Find products and categories with changing demand
  - tasks/work/OV-01/intent.md                                   # §14 Q4, Q5, Q6, Q17, Q18 (v0.2)
  - tasks/work/OV-02/intent.md                                   # BR8 Cancelled (v0.5)
  - tasks/work/OV-04/OV-04/intent.md                             # BR21 data date D (v0.6)
---

# View demand trends — Intent

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Paths adapted to tasks/work/<STORY-ID>/ per constitution.md §4.1. -->

| Intent status | What the agent may do |
|---|---|
| `draft` / `intent-review` | Help write and refine this intent. Do not create a spec. Do not write code. |
| `intent-approved` | Create `tasks/work/OV-07/spec.md`, link it in `spec:`, set status `in-delivery`. Do not edit §§1–13. |
| `in-delivery` | Read-only, except §14 (Open questions and decisions) and §16 (Change log). |
| `done` / `rejected` / `on-hold` | No changes, except recording an owner's answer to an open question (constitution.md §5.7). |

1. Never approve Gate 1. Never set `intent-approved` or `done`. Never fill in an approver, a decision or an `owner`.
2. Write what and why only. No implementation detail: no design, technology, data structures or code.
3. Any change to scope, a business rule or an acceptance criterion comes back to this intent: record it in §14, then set status `intent-review`.
4. Never invent requirements. Where this intent is silent, apply §9; if that is not enough, raise a question in §14 with your best matching assumption, and mark the assumption wherever it is used.
5. **Assume visibly, never silently** (constitution.md §5). If anything is unclear, missing or conflicting, raise an open question with your best matching assumption (status `assumed`) and carry on. Stop only for the cases in constitution.md §5.3, which stay `open`.

## 1. Summary

| Field | Value |
|---|---|
| Problem | Operations users cannot see how product demand has moved recently, or which categories are driving the change, so they cannot prepare for growth or decline (issue #7, User story and Business need). The overview shows order counts (OV-01), but units sold can move differently from orders, and daily sales swing by weekday, so one busy day says nothing about a trend (issue #7, Context). |
| Outcome | The overview has a demand section that shows units sold per day for at least the last 8 weeks, the total units for the last 28 days with the change from the 28 days before, and the categories with the clearest increase or decrease. Categories with too little data are never labelled. Selecting a category opens a demand page for it. Every value in the chart is also available as a table. The trend is judged as of the fixed data date `D` (§14 OQ-01). |
| Priority | P1, from the parent's suggested build order (#12: OV-07 comes after OV-01 to OV-03 and OV-10, OV-11) (§14 OQ-12). |
| Size | Not stated in the issue (§14 OQ-12). |

## 2. Primary objective

Operations users can tell, from the overview alone, whether demand over the last 28 days rose or fell compared with the 28 days before, and which categories drove the change, without being misled by small or random movements. Baseline: not possible in the application today (§4). Target: the figures, the change and the category lists for `D` are shown, and every category labelled increasing or decreasing meets BR101. The issue gives no numeric success measure (§14 OQ-12).

## 3. Target persona

| Type | Actor | Role | Goal | What they already know |
|---|---|---|---|---|
| Primary | Operations user | Plans stock and capacity for the marketplace's sellers | See the direction of demand and which categories drive it, so that they can prepare for growth or decline | Product categories and their usual seasons; the overview's order figures (OV-01 to OV-03); that the data is a historical snapshot |
| Secondary | None | — | The issue names no other actor. OV-08 and DM-01 to DM-05 later build on the same demand figures for the same user. |

## 4. Context and current state

Checked against the repository, the GitHub issues and `data/olist.db` (read-only) on 2026-12-30.

| Aspect | Current state | Source |
|---|---|---|
| Story type | Standalone. #7 has no parent sub-issue link and no sub-issues; #12 lists it only in a task list. Its "Depends on" section says "None". | GitHub #7, #12 |
| What the overview shows today | Order volumes (OV-01), fulfilment status (OV-02), delivery performance (OV-03) and orders at risk (OV-04 and its sub-stories). No demand or unit figure exists. | `tasks/work/`; `CLAUDE.md` |
| Default period elsewhere | OV-01 ends its default 28-day period on the latest order date in the data (2018-10-17), 28 days including the end day, compared with the 28 days immediately before (OV-01 §14 Q4, Q5, v0.2). OV-04 and OV-08 instead judge as of a fixed data date of 30 June 2018, because Olist sales almost stop before the data ends (OV-04 BR21, v0.6; issue #8, Data date). | `tasks/work/OV-01/intent.md`; `tasks/work/OV-04/OV-04/intent.md`; GitHub #8 |
| How units are recorded | Olist records one order-item line per unit sold; there is no quantity column. 112,670 lines in all; 13,984 are a second or later unit on the same order. | `data/olist.db` (queried); docs/domain.md §4.1 |
| Units at the end of the data | Real sales fall from about 300 units a day in mid-August 2018 to almost none after 29 August 2018. The 28 days ending 2018-10-17 hold 0 real units (only the 20 demo items, §14 OQ-11) against 568 in the 28 days before. Judged there, the trend would read about −100%, which is the data ending, not demand. | `data/olist.db` (queried) |
| Units as of 30 June 2018 | 28 days to 30 June: 6,709 units. 28 days before (6 May–2 June): 6,791 units, a change of −1.2%. Every one of the 56 days has sales (112 to 423 units a day). | `data/olist.db` (queried) |
| Weekday pattern | In the 8 weeks to 30 June 2018, units average 300 on Mondays and 170 on Saturdays. Two 28-day periods each hold exactly four of every weekday, so their comparison is not skewed by weekdays. | `data/olist.db` (queried) |
| Cancelled orders | 42 of the 13,500 units in the 8 weeks to 30 June 2018 are on orders later Cancelled (status "canceled" or "unavailable", OV-02 BR8, v0.5). 549 in the whole data. | `data/olist.db` (queried) |
| Categories | 73 product categories; 71 have an English name. 67 had sales in the 8 weeks to 30 June 2018, and 20 of those had fewer than 20 units in the 8 weeks. 57 units in that time are of products with no category. | `data/olist.db` (queried) |
| Rough category check, 30 June 2018 | With the proposed rule (at least 15% change, at least 20 units in 8 weeks, and a rough test that the change is unlikely to be chance), 6 categories increase (largest: health & beauty, 623 → 853 units, +37%) and 6 decrease (largest: furniture & decor, 526 → 379, −28%). | `data/olist.db` (queried; a rough check only, the method is a spec decision) |
| Filters | No category, seller or location filter exists on the overview. OV-10 (#10) owns them, and OV-01 and OV-02 left them to OV-10 (OV-01 §14 Q6, v0.2; OV-02 BR4, v0.5). OV-10 proposes that the date range affects the demand chart only (D9). | GitHub #10; `tasks/work/OV-01/intent.md` |
| Demand page | No demand page exists. DM-01 (#14) owns the full demand page (period choice, product view) and depends on OV-10. | GitHub #14; verified absent |
| Related labels | DM-05 (#18) owns the full list of increasing, decreasing and variable categories and products, using D13 and D14 (#13). OV-08 (#8) and DM-01 say they use OV-07's measure of demand. | GitHub #8, #13, #14, #18 |
| Does not exist yet | Any unit or demand figure, any category trend, any demand page, any overview filter other than the date range. | verified absent |

## 5. Scope

### 5.1 In scope

| ID | Item |
|---|---|
| S1 | A demand section on the overview, showing units sold per day for at least the 8 weeks ending on `D` (issue AC1; §14 OQ-01, OQ-04). |
| S2 | The total units for the 28 days ending on `D`, and the change from the 28 days before (issue AC2; BR99). |
| S3 | A list of the categories with the clearest increase and the clearest decrease, and only those that meet BR101 (issue AC3, AC4; §14 OQ-05, OQ-06, OQ-07). |
| S4 | From a listed category, a demand page for that category, showing the same daily chart, total and change for that category alone (issue AC5; §14 OQ-08). |
| S5 | The values behind every chart available as a table (issue AC6). |
| S6 | The chart's earliest day follows the start of the overview's selected date range when that reaches further back than 8 weeks before `D`; the totals, the change and the category lists do not change with it, and the section says so (issue #7 Rules to confirm; D9; §14 OQ-04). |
| S7 | The data date `D` and the two 28-day periods are stated in the section (§14 OQ-01). |

### 5.2 Out of scope

| ID | Item | Owner or reason |
|---|---|---|
| O1 | Explaining why demand changed | Excluded by issue #7. |
| O2 | Price or promotion analysis | Excluded by issue #7. |
| O3 | Trends for a single product | Excluded by issue #7 (brief §3.2); DM-01 and DM-05. |
| O4 | Category, seller and location filters | OV-10 (#10). Once they exist, this section must follow them (BR106; §14 OQ-09). |
| O5 | Choosing the period on the demand page, or narrowing it to a product | DM-01 (#14). |
| O6 | The full list of every category's label, and "variable" labels | DM-05 (#18). |
| O7 | Expected or forecast demand | OV-08 (#8). |
| O8 | "Recorded", "Estimate" and "Simulated" labels and the data refresh date | OV-11 (#11). |
| O9 | Alerts or exceptions for changing demand | Not asked for in issue #7; EX-01 per #18. |
| O10 | Revenue figures | Not asked for in issue #7: demand is in units (BR97). |

## 6. Inputs and preconditions

| Input | Required | Business validation rule | Source |
|---|---|---|---|
| Overview date range (start) | No | Changes only how far back the chart goes (BR104). Validated as in OV-01 (§14 Q12, v0.2). | The user, through the overview's existing date range |
| Category on the demand page | Yes, for the demand page | Must be a category that exists in the data, or "Uncategorised" (BR105, §9). | The user, by selecting a listed category |

**Preconditions**

- The Olist orders, order items, products and category names are loaded.
- `D` is fixed and known to the application (BR98; §14 OQ-01).

## 7. Expected behavior (user view)

**Flow 1: See the demand trend on the overview**

1. The user opens the overview.
2. The demand section states `D` and shows a daily chart of units sold for the 8 weeks ending on `D` (S1, S7).
3. Beside it, the total units for the 28 days ending on `D` and the change from the 28 days before, as a signed whole percentage (S2; BR99, BR100).
4. Below, up to five categories with the clearest increase and up to five with the clearest decrease, each with its units in both periods and its change, the label written in words (S3; BR101–BR103).
5. If no category qualifies in a direction, the section says so for that direction (§11).

**Flow 2: See the values as a table**

1. The user chooses to see the chart's values as a table.
2. A table lists every day shown, with its date and units, and the same totals as the chart (S5; BR107).

**Flow 3: Look further back**

1. The user sets the overview's date range to start earlier than 8 weeks before `D`.
2. The chart now starts on that day and still ends on `D`; the total, change and category lists stay the same, and the section states that the date range changes only the chart (S6; BR104). If the range starts before the first day with recorded orders, the chart starts on that first day instead, and the section says so (§14 OQ-15).

**Flow 4: Open a category's demand page**

1. The user selects a listed category.
2. A demand page opens for that category, showing `D`, the category's units per day for the 8 weeks ending on `D`, its 28-day total and change, and the same values as a table (S4; BR105).
3. The user can return to the overview.

## 8. Business rules

| ID | Rule |
|---|---|
| BR97 | Demand must be measured in units ordered: each order-item line counts as one unit, on the calendar day its order was placed, as recorded (OV-01 §14 Q17, v0.2). Units on orders later Cancelled (OV-02 BR8, v0.5) must be included. Orders are never counted instead of units. (Issue #7 Context and Rules to confirm; §14 OQ-02, OQ-03.) |
| BR98 | The trend must be judged as of one fixed data date `D`, the same date as OV-04 (OV-04 BR21, v0.6), which the user cannot change; no sale placed after `D` may change any figure in this story. `D` is 30 June 2018 (§14 OQ-01). |
| BR99 | The "last 28 days" must be the 28 days ending on `D`, including `D`, and the "28 days before" the 28 days immediately before them, with no gap (D1, as read in OV-01 §14 Q5, v0.2). The comparison must always use these two periods, whatever date range is selected. (Issue #7 Rules to confirm.) |
| BR100 | The change must be shown as a whole percentage with its sign, as in OV-01 (§14 Q10, v0.2). When the 28 days before hold no units, no percentage is shown and the section says there is nothing earlier to compare with (§11). |
| BR101 | A category must be labelled "Increasing" or "Decreasing" only when all of these hold: it had at least 20 units across the two periods together (D14); its units changed by at least 15% between the two periods; and the change is unlikely to be chance, meaning a change at least this large would arise less than 1 time in 20 if demand had not really changed (D13; §14 OQ-05, OQ-06). |
| BR102 | A category with fewer units than BR101 requires must never be labelled increasing or decreasing, however large its percentage change. (Issue AC4.) |
| BR103 | The overview must list at most five increasing and at most five decreasing categories meeting BR101, each ordered by the size of its change in units, largest first, then by category name. Each must show its units in both periods, its change and its label in words, never by colour or arrow alone. (Issue AC3; §14 OQ-07.) |
| BR104 | The overview's date range must change only how far back the chart goes: the chart ends on `D` and starts on the earlier of the range's start and the 56th day before `D` counting `D` (so it never shows fewer than 8 weeks). The total, the change and the category lists must not change with the date range, and the section must say so beside them. The chart must never start before the first day with recorded orders (4 September 2016 in the current data): when the range starts earlier, the chart starts on that day and the section says so (§14 OQ-15). (Issue #7 Rules to confirm; D9; OV-10 AC4; §14 OQ-04.) |
| BR105 | Selecting a listed category must open a demand page for that category alone, using BR97–BR100 for that category, with its daily values also as a table. Products with no category count as one category, "Uncategorised"; a category without an English name shows its original name (OV-01 §14 Q18, v0.2). (Issue AC5; §14 OQ-08.) |
| BR106 | Once the overview offers category, seller or location filters (OV-10), every figure in this story must follow them; until then, the figures cover the whole marketplace. (Issue #7 Confirmed rules; §14 OQ-09.) |
| BR107 | Every value shown in a chart must also be available as text or a table, with the same totals. Days with no units must appear with 0, not be skipped. (Issue AC6; DM-01 AC4.) |
| BR108 | When the demand data cannot be read, the section or page must say so in words (§11) and must never show a zero, an empty chart or an empty list in its place. (Constitution.md §2.2.) |
| BR109 | Only Olist marketplace orders count; the separate store inventory data is never used (as in OV-01 §14 Q19, v0.2). |

## 9. Missing context, edge cases and fallbacks

| Situation | Expected behavior | Related IDs |
|---|---|---|
| Invalid input | An invalid overview date range is handled as in OV-01 (§14 Q12, v0.2). A category on the demand page that does not exist shows the "category not found" message, with a way back to the overview. | BR104, BR105, AC-111 |
| Missing permission | N/A: there is no sign-in. The section and page are visible to anyone who can reach the application, as OV-01 decided for D10 (§14 Q14, v0.2) (§14 OQ-10). They show only totals per day and per category, never individual orders, customers or sellers. | — |
| Wrong state or conflict | A date range that starts after the 8 weeks before `D` (as the overview's default does) leaves the chart at 8 weeks. | BR104 |
| Date range starts before the first recorded order | The chart starts on the first day with recorded orders, not on the range's start, and shows the "chart start limited" message; the total, change and lists stay the same (§14 OQ-15). | BR104, AC-111 |
| Dependency unavailable | The demand data cannot be read: the section shows "Demand trends are not available right now." and no figures; the rest of the overview still works. The demand page shows its own message. | BR108, AC-112 |
| Duplicate action | N/A: the section only reads. Opening it again gives the same figures. | — |
| No category qualifies | The list for that direction says so in words (§11); no category is labelled to fill it. | BR101, BR103 |
| A category has units in the last 28 days but none in the 28 before | It has no percentage change; it can still be labelled Increasing only if it meets BR101's volume and chance tests, and the change reads "New in this period" (§14 OQ-06). | BR100, BR101 |
| Orders with no items | They hold no units and add nothing (BR97). | BR97 |
| Demo orders in the local database | They are placed after `D`, so they never count (BR98; §14 OQ-11). | BR98 |
| This intent is silent or ambiguous | Follow the project docs (`related_docs`). If following them would change scope, a business rule or an acceptance criterion, record it in §14 and set status `intent-review`. | §14 |

## 10. Constraints

| Level | Constraint |
|---|---|
| Must | The application only reads the imported data and never changes it (constitution.md §2.1). |
| Must | Only totals per day and per category are shown; no individual order, customer or seller (constitution.md §2.4). |
| Must | No AI is used: the issue does not ask for it (constitution.md §3.4.7). |
| Must | The measure of demand and the data date `D` are shared with OV-08 and DM-01, which say they use OV-07's measure (issue #8, #14). |
| Should | The wording of labels and messages matches OV-01 and DM-05 where they cover the same thing, so that the overview and the demand pages read the same. |

## 11. User-facing messages

| Situation | Message shown |
|---|---|
| Section heading context | "Units ordered, as of 30 June 2018" (the date is `D`) |
| Period shown beside the total | "Last 28 days (3–30 June 2018) compared with the 28 days before (6 May–2 June 2018)" |
| Date range note | "The date range changes only how far back the chart goes." |
| Chart start limited (range starts before the first recorded order) | "The chart starts on 4 September 2016, the first day with recorded orders." (the date is that first day) |
| Nothing earlier to compare | "No earlier units to compare" |
| No increasing category | "No category shows a clear increase." |
| No decreasing category | "No category shows a clear decrease." |
| Category new in the period | "New in this period" |
| Meaning of the labels | "Increasing or decreasing: a change of at least 15% on at least 20 units, too large to be chance." |
| Demand data unavailable (overview) | "Demand trends are not available right now." |
| Demand data unavailable (demand page) | "Demand for this category is not available right now." |
| Category not found | "This category was not found." with "Back to overview" |

## 12. Acceptance criteria

| ID | Criterion | Covers |
|---|---|---|
| AC-104 | Given the overview with no date range chosen beyond the default, when the user views the demand section, then it shows units ordered per day for exactly the 56 days ending on `D` (30 June 2018), one value per day, with 0 on any day without units, and states `D`. (Issue AC1.) | S1, S7, BR97, BR98, BR107 |
| AC-105 | Given orders with several units and orders later Cancelled in the period, when the user views the section, then each unit counts once on the day its order was placed, Cancelled orders' units included, and orders with no items add nothing. | BR97 |
| AC-106 | Given the data, when the user views the section, then it shows the total units for the 28 days ending on `D` and the signed whole-percentage change from the 28 days immediately before; for the current data, 6,709 units and "−1%" against 6,791. (Issue AC2.) | S2, BR99, BR100 |
| AC-107 | Given categories that meet BR101, when the user views the section, then at most five increasing and at most five decreasing are listed, ordered by size of change in units, each with both periods' units, its change and its label in words. (Issue AC3.) | S3, BR101, BR103 |
| AC-108 | Given a category with fewer than 20 units across the two periods, or a change under 15%, or a change that could well be chance, when the user views the section, then that category is never labelled Increasing or Decreasing. (Issue AC4.) | S3, BR101, BR102 |
| AC-109 | Given a listed category, when the user selects it, then a demand page for that category opens, showing `D`, its units per day for the 56 days ending on `D`, its 28-day total and change, and a way back to the overview. (Issue AC5.) | S4, BR105 |
| AC-110 | Given any chart in this story, when the user asks for its values, then every day's date and units are available as a table, and they add up to the totals shown. (Issue AC6.) | S5, BR107 |
| AC-111 | Given the overview's date range starts before the 56 days ending on `D`, when the user views the section, then the chart starts on the range's start (or, if the range starts before the first day with recorded orders, on that first day, with the "chart start limited" message) and ends on `D`, and the total, change and category lists are unchanged, with the note that the date range changes only the chart. Given a demand page for a category that does not exist, then "This category was not found." shows. | S6, BR104, BR105 |
| AC-112 | Given the demand data cannot be read, when the user opens the overview or a demand page, then the §11 message shows in place of the figures, no zero or empty chart is shown, and the rest of the overview still works. | BR108 |
| AC-113 | Given sales placed after `D` (including the demo orders), when any figure in this story is worked out, then they change nothing. | BR98 |
| AC-114 | Regression: existing behavior described in §4 still works unchanged: `GET /api/health`, `GET /api/dataset`, the order volume (OV-01), fulfilment (OV-02), delivery (OV-03) and at-risk (OV-04, DR-04, OV-13, DR-06, DR-07) figures and pages. | §4 |

## 13. Test evaluation cases

| Case | Setup | Input | Ideal output | Fail if | Covers |
|---|---|---|---|---|---|
| 1 | The current database | Open the overview | 56 daily values ending 30 June 2018; 6,709 units, "−1%" against 6,791; health & beauty among the increasing categories and furniture & decor among the decreasing (subject to the spec's chance test) | Orders are counted instead of units; the period ends on 2018-10-17; the change reads near −100% | AC-104, AC-106, AC-107 |
| 2 | A category with 3 units in the earlier period and 9 in the last (+200%) | Open the overview | The category is not labelled and not listed | It shows as Increasing | AC-108 |
| 3 | An order of two units of one product placed on `D`, later cancelled | Open the overview | It adds 2 to `D`'s value and to the 28-day total | It adds 1, or 0 | AC-105 |
| 4 | Overview date range starting 1 January 2018 | Open the overview | Chart from 1 January to 30 June 2018; total, change and lists unchanged; the date range note shown | The total or change follows the range; the chart ends after `D` | AC-111 |
| 5 | Database unreadable | Open the overview | "Demand trends are not available right now."; other sections still load | A zero, an empty chart or a broken page | AC-112 |
| 6 | Select "health & beauty" in the list | Open its demand page | That category's 56 daily values, total and change, and a table of the same values | The whole marketplace's figures show | AC-109, AC-110 |
| 7 | Overview date range starting 1 January 2000 | Open the overview | Chart from 4 September 2016 to 30 June 2018; the "chart start limited" message and the date range note shown; total, change and lists unchanged | The chart starts in 2000, or the response is very large or slow | AC-111 |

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
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-30 | v0.1 |
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-30 | v0.4 |

On approval the human sets status: `intent-approved`.

---

## 14. Open questions and decisions

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | What date do "the last 28 days" end on? D1 as applied in OV-01 ends on the latest order date (2018-10-17), but real sales almost stop after 29 August 2018: the 28 days to 2018-10-17 hold 0 real units against 568 before, a misleading −100% (constitution.md §2.2). OV-04 and OV-08 use a fixed data date of 30 June 2018. | Every figure, the chart window and the category lists (BR98, BR99; S1, S7). OV-08 shows "the actual total for the 28 days ending on `D`" beside its estimate, so the two should agree. | non-blocking: a fixed date that can be changed later without changing a rule | Agent / 2026-12-30 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-30). Assumed by agent: `D` is 30 June 2018, the same fixed data date as OV-04 (BR21, v0.6) and OV-08, shown on screen; the user cannot change it (2026-12-30). |
| OQ-02 | Is demand units ordered, counting units on orders later cancelled? (Issue #7 Rules to confirm.) | What every figure counts (BR97). 42 of 13,500 units in the 8 weeks to `D` are on Cancelled orders. | non-blocking: a small, reversible counting choice | Agent / 2026-12-30 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-30). Assumed by agent: yes, as the issue proposes and as OV-08 and DM-01 expect; Cancelled as in OV-02 BR8, v0.5 (2026-12-30). |
| OQ-03 | Is one order-item line one unit? Olist has no quantity column; it records one line per unit. | How units are counted (BR97). | non-blocking: matches how the source records units | Agent / 2026-12-30 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-30). Assumed by agent: yes, each order-item line is one unit, counted on its order's purchase date as recorded (2026-12-30). |
| OQ-04 | How does the date range affect the chart? The issue says it "changes only how far back the chart goes", but AC1 needs at least 8 weeks, and the overview's default range (28 days ending 2018-10-17) lies wholly after `D`. | The chart window (BR104; S6) and how OV-10 later labels the section. | non-blocking: affects only the chart's start | Agent / 2026-12-30 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-30). Assumed by agent: the chart always ends on `D` and starts on the earlier of the range's start and 56 days before `D`; the range's end is ignored; the totals, change and lists never follow the range, and the section says so (2026-12-30). |
| OQ-05 | What does "unlikely to be chance" mean, in a form a user can check? (Issue #7 Rules to confirm; D13.) | Which categories are labelled (BR101; AC-108). | non-blocking: the exact test is a spec decision within this rule | Agent / 2026-12-30 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-30). Assumed by agent: a change at least this large would arise less than 1 time in 20 if demand had not really changed; the spec chooses the test (2026-12-30). |
| OQ-06 | What is "too little data" (issue AC4), and how is a category with no units in the earlier period treated? | Which categories can be labelled (BR101, BR102; §9). | non-blocking: a threshold that can be tuned | Agent / 2026-12-30 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-30). Assumed by agent: fewer than 20 units across the two 28-day periods together, from D14 (#13); a category with no earlier units shows "New in this period" and can be labelled Increasing only if it passes the volume and chance tests (2026-12-30). |
| OQ-07 | How many categories are listed, and what does "clearest" rank by? (Issue AC3.) | What the user sees first (BR103). | non-blocking: a display choice | Agent / 2026-12-30 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-30). Assumed by agent: at most five in each direction, ranked by size of change in units, largest first, because the business need is "which categories are driving it"; then by name (2026-12-30). |
| OQ-08 | Issue AC5 asks for "the demand page for that category", but the full demand page is DM-01 (#14), which depends on OV-10 and is not built. Does OV-07 deliver a category demand page? | Scope (S4, O5) and whether OV-07 must wait for DM-01. | non-blocking: OV-07's page is a subset of DM-01's, which DM-01 can extend | Agent / 2026-12-30 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-30). Assumed by agent: OV-07 delivers a simple demand page for one category, with the same chart, total, change and table as the overview section, for that category; DM-01 later adds the period choice, product view and filters (2026-12-30). |
| OQ-09 | The confirmed rule says the view can be narrowed by date range, category, seller and location, but those filters are OV-10's, and #7 depends on nothing. Does OV-07 deliver them? | Scope (S6, O4; BR106). | non-blocking: follows the decision taken for OV-01 and OV-02 | Agent / 2026-12-30 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-30). Assumed by agent: OV-07 uses only the overview's existing date range (for the chart); the category, seller and location filters come with OV-10, and this section must follow them from then on, as OV-01 decided (§14 Q6, v0.2) (2026-12-30). |
| OQ-10 | Is the section open to anyone who can reach the application until sign-in exists? (D10; constitution.md §3.5.2.) | Visibility (§9). | non-blocking: only totals are shown, as in OV-01 | Agent / 2026-12-30 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-30). Assumed by agent: yes, as decided for OV-01 (§14 Q14, v0.2); only daily and category totals are shown (2026-12-30). |
| OQ-11 | `data/olist.db` holds 20 demo orders (`demo-order-01` to `-20`, October 2018) not in the Olist source files (OV-04 §14 OQ-14). Do they matter here? | Whether any figure includes invented sales (constitution.md §2.2). | non-blocking: they are placed after `D` | Agent / 2026-12-30 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-30). Assumed by agent: they never count, because they are after `D` (BR98); no rebuild is needed for this story (2026-12-30). |
| OQ-12 | What are the priority, size and any numeric success measure? The issue states none. | §§1–2. | non-blocking: planning only | Agent / 2026-12-30 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-30). Assumed by agent: P1 from #12's build order; size left for the owner; the qualitative objective in §2 (2026-12-30). |
| OQ-13 | Should the chart also show a smoothed line (for example a 7-day average) so the weekday swing (300 units on Mondays, 170 on Saturdays) does not hide the trend? The issue notes the swing but asks only for daily units. | What the chart shows (S1). | non-blocking: can be added later | Agent / 2026-12-30 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-30). Assumed by agent: no; the chart shows daily units only, and the trend is judged on the two 28-day totals, which each hold four of every weekday (2026-12-30). |
| OQ-14 | DM-05 (#18) will label every category with the same D13 and D14 rules. Which story owns the label rule (BR101)? | Shared rules are linked, not copied (constitution.md §4.3.6). | non-blocking: affects later stories only | Agent / 2026-12-30 | Product owner | answered | Assumption accepted at Gate 1 by Devika (2026-12-30). Assumed by agent: OV-07 owns BR101 (it is built first, per #13's note that OV-07 and OV-08 summarise demand on the overview); DM-05 links to it (2026-12-30). |
| OQ-15 | How far back may the chart go? BR104 lets the date range start on any day, so a very early start (e.g. year 1) gives hundreds of thousands of empty days (found by code review during implementation; spec §13 OQ-10). | BR104, AC-111 and the chart's size and speed. | blocking: changes an approved business rule and acceptance criterion | Agent (code review) / 2026-12-30 | Product owner | answered | Devika (2026-12-30): start the chart no earlier than 4 September 2016, the first day with recorded orders, and say so on screen. BR104, Flow 3, §9, §11, AC-111 and §13 case 7 revised to match; needs Gate 1 re-approval. |

## 15. Glossary

| Term | Meaning |
|---|---|
| Unit | One item of a product on an order. An order of three items is three units. |
| Demand | Units ordered, counted on the day the order was placed, including units on orders later cancelled (BR97). |
| `D` (data date) | The fixed day the trend is judged on: 30 June 2018 (BR98). The data runs on to October 2018, but sales almost stop after August 2018. |
| Last 28 days / 28 days before | 3–30 June 2018, and 6 May–2 June 2018 (BR99). |
| Increasing / Decreasing | A category whose units changed by at least 15% between the two periods, on at least 20 units, by more than chance would explain (BR101). |
| Uncategorised | Products with no category recorded, counted together as one category. |
| Demand page | A page showing one category's demand alone (BR105). |

## 16. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-30 | 0.1 | → intent-review | Agent | Created from issue #7. Checked against the repository, the related issues (#8, #10, #12, #13, #14, #18) and `data/olist.db` (read-only). 14 questions raised, all `assumed` and non-blocking; none open. Ready for Gate 1. |
| 2026-12-30 | 0.2 | intent-review → intent-approved | Agent | Approval recorded from the user's instruction: Gate 1 approved by Devika (v0.1). Owner set to Devika; checklist ticked; OQ-01 to OQ-14 recorded as answered (assumptions accepted at Gate 1). |
| 2026-12-30 | 0.3 | intent-approved → in-delivery | Agent | Spec created at `tasks/work/OV-07/spec.md` (v0.1, `spec-review`) and linked. No change to §§1–13. |
| 2026-12-30 | 0.4 | in-delivery → intent-review | Agent | OQ-15 answered by Devika: the chart never starts before the first day with recorded orders (4 September 2016) and says so. Revised BR104, Flow 3, §9 (new row), §11 (new message), AC-111 and §13 (new case 7). Back to Gate 1 (agent rule 3). |
| 2026-12-30 | 0.5 | intent-review → intent-approved | Agent | Approval recorded from the user's instruction: Gate 1 re-approved by Devika (v0.4, the OQ-15 start-of-chart limit). Checklist stays ticked; no assumed questions to accept. |
| 2026-12-30 | 0.6 | intent-approved → in-delivery | Agent | Spec updated to match v0.5 (spec v0.6, `spec-review`). No change to §§1–13. |
