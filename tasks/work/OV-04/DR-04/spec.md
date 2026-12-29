---
spec_id: DR-04
title: State the reason for the risk
intent: tasks/work/OV-04/DR-04/intent.md
plan: tasks/work/OV-04/DR-04/plan.md
status: done
version: 0.6
author: Agent
spec_approver: Devika
created: 2026-12-29
last_updated: 2026-12-29
issue: 56
parent: OV-04 (#4)
depends_on: ["OV-04 (#55)"]
---

# State the reason for the risk — Technical Specification

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Paths adapted to tasks/work/<PARENT-ID>/<SUB-STORY-ID>/ per constitution.md §4.1. -->

Before acting, check the intent's status; if it isn't `intent-approved` or `in-delivery`, stop and report.

| Spec status | What the agent may do |
|---|---|
| `draft` | Read the intent, the project docs and the code. Fill in Parts A–B. Do not write code. |
| `spec-review` | Wait. Revise only when a reviewer asks. |
| `spec-approved` | Create `tasks/work/OV-04/DR-04/plan.md`, link it in `plan:`, set status `in-delivery`. Do not edit Parts A–B. |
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

| Field | Value |
|---|---|
| Intent | [DR-04 (#56)](intent.md) v0.2 |
| Approved on | 2026-12-29 |
| Approved by | Devika |
| Objective | For every at-risk order on the list, an operations user can read in plain words why it is at risk, so that they know what is wrong and whom to contact. Baseline: today the list shows only rule names, such as "Handover deadline missed" (§4). Target: 100% of at-risk orders show at least one reason, and their reasons match their matched rules exactly (issue AC3). |
| Out of scope | O1 (AI-written text), O2 (review evidence, DR-06), O3 (suggested actions, DR-07), O4 (the order details page, #30), O5 (changing the rules, thresholds, `D`, levels, scores or ranking), O6 (removing or changing anything the list already shows), O7 (changing issue #30). These must not be designed or built. |

**Answers this design relies on** (intent §14, accepted at Gate 1): the wording in BR39 and §11 (OQ-01); ties ordered by rule number (OQ-03); rounding (OQ-04); RK5 approved-late, RK8 heavy-item and 0-days-left sentences (OQ-05 to OQ-07); add to the list, never replace (OQ-08). The seller's late-handover share may be shown (intent OQ-09, §13 OQ-01: answered by Devika, 2026-12-29).

**Linked rules and contracts (owned by OV-04, done, not copied):** OV-04 intent BR21 (`D`), BR24–BR27 (rules, severities, level), BR29 (facts recorded by `D`), BR30 ("Not available"), BR37 (main seller), v0.6; OV-04 spec §6.1 `GET /api/risks/orders`, §6.2 the list, §7.1 the rules, v0.5.

## 2. Requirement mapping

| Intent ref (S/BR/AC) | Technical requirement | Design section |
|---|---|---|
| S1 | One sentence builder per rule RK1–RK9 on the server, filled with the order's facts as of `D` | §6.1, §7.1 |
| S2 | A reason for each `matched` rule of the order, and none for `not_matched` or `not_available` rules | §7 step 2 |
| S3 | Each row shows `reasons[0].text` as the main reason | §6.2 |
| S4 | A toggle shows a full-width row with every reason in order, then "Not available: <missing>" for each `not_available` rule | §6.2 |
| S5 | The text is built only on the server and the web shows it unchanged | §6.1, §6.2, §9 |
| BR38 | `reasons` holds exactly one entry per `matched` rule in `rules`; built from the same rule results that set the level | §7 steps 1–2 |
| BR39 | The sentence table in §7.1, one function per rule, with the facts computed from the same facts, route figures and thresholds as the rule | §7.1 |
| BR40 | `reasons` is sorted by severity (High 3, Medium 2, Low 1) descending, then rule number; the main reason is the first | §7 step 3 |
| BR41 | Rounding and plural rules in §7.2 | §7.2 |
| BR42 | No reason for a `not_available` rule; its `missing` text (OV-04 `rules[].missing`) is shown in the expanded row as "Not available: <missing>" | §6.2, §7 step 2 |
| BR43 | No OpenAI call; the risks module never imports `app/core/llm.py`; reasons do not depend on `OPENAI_API_KEY` | §9 |
| BR44 | Main reason and a keyboard-operable toggle button in each row | §6.2, §10 |
| BR45 | One source of text (`reasons[].text`); the web never builds or changes reason text | §6.1, §6.2 |
| BR46 | Additive changes only to OV-04's API contract, columns and behaviour; OV-04's tests pass unchanged | §4, §10 |
| AC-46 | An order whose earliest handover deadline is 4 days before `D` and that is not handed over gets "Seller is 4 days past the handover deadline." | §7.1 |
| AC-47 | `reasons` order per BR40; the expanded row lists them in that order | §7 step 3, §6.2 |
| AC-48 | The set of `reasons[].rule` equals the set of `matched` rules, for every at-risk order (all 672 on `D` included) | §7 step 2 |
| AC-49 | The `_days` helper writes "1 day" for 1; RK1 writes "1 is left" | §7.2 |
| AC-50 | The expanded row shows "Not available: <missing>" for each `not_available` rule and no sentence for it | §6.2 |
| AC-51 | Reasons are present with `OPENAI_API_KEY` unset | §9 |
| AC-52 | The row's main reason is `reasons[0].text` | §6.2 |
| AC-53 | RK1 4.2 needed and 4 left → "Needs about 5 more days, but only 4 are left."; RK4 0 days → "Promised today."; RK5 approved after 3 days → "Payment took 3 days to be approved."; RK8 12,340 g, no slow category → "An item in this order weighs 12.3 kg." | §7.1, §7.2 |
| AC-54 | A `<button>` with `aria-expanded` and `aria-controls`; Enter and Space toggle it (native button) | §6.2, §10 |
| AC-55 | The main reason and the first expanded reason are the same string from `reasons[0].text` | §6.2 |
| AC-56 | OV-04's and OV-01 to OV-03's API and web tests pass unchanged | §10 |

---

# Part B — Technical design

## 3. Design overview

The reasons are built on the server, inside the existing cached scoring of OV-04, so that they are computed once per database file and every screen gets the same text (BR45). A new pure module `risks/reasons.py` takes an eligible order's facts, the history as of `D` and its nine rule results, and returns one reason for each matched rule: its rule, severity, sentence and the figures in the sentence, sorted most severe first (BR40). `service.score()` adds them to each `AtRiskOrder` as a new `reasons` field, so `GET /api/risks/orders` gains a field and changes nothing else. On the web, a new `RiskReasons` component shows the main reason and a "Show all reasons" button inside the existing Risks cell, and the full list in a row below when expanded; every OV-04 column stays as it is (§13 OQ-03). No AI is used.

```mermaid
flowchart LR
    S["risks/service.py<br/>score(): rules → level"] --> R["risks/reasons.py<br/>build_reasons(facts, history, rules)"]
    R --> S
    S --> C["cached Scoring<br/>AtRiskOrder.reasons"]
    C --> A["GET /api/risks/orders<br/>+ reasons[]"]
    A --> T["RiskTable.tsx<br/>Risks cell"]
    T --> RR["RiskReasons.tsx<br/>main reason + toggle,<br/>expanded row"]
```

## 4. Architecture impact

| Layer/module | Impact | Pattern followed | Doc reference |
|---|---|---|---|
| `apps/api/app/modules/risks/reasons.py` | new: `build_reasons(order, history, rules) -> list[Reason]`, one sentence function per rule, the rounding and plural helpers (§7) | Business logic in the module's service layer, pure functions, no SQL (constitution.md §3.2.1) | `docs/architecture.md` A2, A3 |
| `apps/api/app/modules/risks/schemas.py` | modified (addition): model `Reason`; field `reasons: list[Reason] = []` on `AtRiskOrder` (§6.1). Nothing else changes. From OV-04 (completed). | Pydantic response models | OV-04 spec §6.1 (v0.5) |
| `apps/api/app/modules/risks/service.py` | modified (addition): `score()` passes `reasons=build_reasons(facts, history, rules)` when it builds each `AtRiskOrder`. Rules, thresholds, level, score, ranking, cache, filters and paging are unchanged. From OV-04 (completed). | — | OV-04 spec §7 (v0.5) |
| `apps/api/app/modules/risks/router.py`, `evaluate.py` | none | — | — |
| `apps/api/app/main.py`, `app/db/*`, `app/core/*` | none | — | — |
| `apps/web/src/features/risks/api.ts` | modified (addition): type `Reason`; optional `reasons?: Reason[]` on `AtRiskOrder` (§13 OQ-07). The fetch, validator and formats are unchanged. From OV-04 (completed). | One API module per feature (constitution.md §3.3) | OV-04 spec §6.1 |
| `apps/web/src/features/risks/RiskReasons.tsx` | new: `RiskReasons` (main reason and toggle) and `RiskReasonList` (expanded list) | Feature components in `src/features/<area>/` | `CLAUDE.md` |
| `apps/web/src/features/risks/RiskTable.tsx` | modified (addition): in the Risks cell, after the rule-name list, renders `RiskReasons`; holds which rows are expanded; renders the expanded row below an expanded order row. Columns, headers, cell order and every other cell are unchanged. From OV-04 (completed). | — | OV-04 spec §6.2 |
| `apps/web/src/pages/AtRiskOrdersPage.tsx`, `RiskFilters.tsx`, `App.tsx`, `AppLayout.tsx` | none | — | — |
| `apps/web/src/styles/app.css` | modified (addition): styles for the main reason, the toggle and the expanded row, using `theme.css` variables | Existing stylesheet | — |
| Dependencies | none added | constitution.md §3.1.2 | — |

## 5. Data model changes

| Entity | Change | Migration/backfill | Reversible? |
|---|---|---|---|
| None | No stored data changes. Reasons live in the API process's memory, inside OV-04's cached scoring. | None | Yes: nothing is stored |

| Aspect | Strategy |
|---|---|
| Seed/fixture data | None in the repository. Backend tests build `OrderFacts` and `History` directly for each sentence and edge (1 day, 0 days left, rounding), and temporary SQLite files (as OV-04's tests do) for the endpoint. Frontend tests stub `fetch` with orders that carry `reasons`. |
| Reset | As OV-04: tests point `DATABASE_PATH` at a new temporary file and clear the cache. The case-4 check (§13 of the intent) uses the clean copy built by `python -m app.db.importer --db <path>`. |

## 6. Interface contracts

### 6.1 API

| Method | Path | Request | Success | Errors |
|---|---|---|---|---|
| GET | `/api/risks/orders` | Unchanged (OV-04 spec §6.1, v0.5) | 200 `AtRiskOrders`, unchanged except that each order gains `reasons` (below) | Unchanged: 422 FastAPI validation; 503 `RISK_DATA_UNAVAILABLE` |

Each entry of `orders` gains:

```json
"reasons": [
  {
    "rule": "RK2",
    "severity": "High",
    "text": "Seller is 4 days past the handover deadline.",
    "facts": { "days_past_deadline": 4 }
  },
  {
    "rule": "RK7",
    "severity": "Medium",
    "text": "Orders from SP to BA are often late.",
    "facts": { "seller_state": "SP", "customer_state": "BA" }
  }
]
```

- `Reason`: `rule` (`RK1` … `RK9`), `severity` (`High` | `Medium` | `Low`, OV-04 BR27), `text` (the sentence, §7.1), `facts` (an object of the figures used in `text`, keys per rule below; values are strings, integers, numbers or booleans).
- One entry per `matched` rule in `rules`, and none for any other (BR38); sorted by BR40; never empty for an at-risk order.
- `facts` holds the values exactly as they appear in `text`, after rounding (§13 OQ-06):

| Rule | `facts` keys |
|---|---|
| RK1 | `days_needed` (int), `days_left` (int) |
| RK2 | `days_past_deadline` (int) |
| RK3 | `days_in_transit` (int), `usual_transit_days` (int) |
| RK4 | `days_left` (int) |
| RK5 | `approval_days` (int), `waiting` (bool: true while not approved by `D`) |
| RK6 | `late_handover_percent` (int) (§13 OQ-01) |
| RK7 | `seller_state` (str), `customer_state` (str) |
| RK8 | `slow_category` (bool), `heaviest_item_kg` (number, one decimal; present only when an item weighs over 10 kg) |
| RK9 | `volume_increase_percent` (int) |

- Every other field of `AtRiskOrders`, including `rules` with its `missing` text, is unchanged. Existing clients that ignore unknown fields keep working (§10).

### 6.2 UI

| Component | Change | Loading / Empty / Error / Success states | Visibility conditions |
|---|---|---|---|
| `RiskTable` | modified (addition): the Risks cell keeps its list of rule names and adds `RiskReasons` below it. When a row is expanded, a row follows it with one cell spanning all 8 columns, holding `RiskReasonList`. Several rows may be open at once; all collapse when a new page of results arrives (new page, filters or reload) (§13 OQ-04). | Loading, Empty and Error: as OV-04 (no table, so no reasons). Success: see below. | With the list |
| `RiskReasons` | new: the main reason (`reasons[0].text`) as text, then a `<button type="button">` reading "Show all reasons" when collapsed and "Hide reasons" when expanded (intent §11), with `aria-expanded` and `aria-controls` naming the expanded row's cell. With no `reasons` (§13 OQ-07) it renders nothing. | Success only | Each at-risk order row |
| `RiskReasonList` | new: an ordered list labelled "All reasons" with every `reasons[].text` in the order received, then a list of "Not available: <missing>" for each `not_available` rule, each prefixed with the rule name for screen readers only, as OV-04's Not available column does (§13 OQ-08) | Success only | When its row is expanded |

- **Wording.** Only `reasons[].text`, `rules[].missing` and the two button labels in intent §11 are shown. The web never writes or changes reason text (BR45).
- **Unchanged.** The 8 columns and their headers, the content of every other cell, the order of rows, filters, paging, URL state and every message (BR46; OV-04 spec §6.2, v0.5).

### 6.3 Other interfaces

| Type | Name | Change | Contract |
|---|---|---|---|
| CLI | `python -m app.modules.risks.evaluate` | none | Unchanged; it does not print reasons |
| Config | `DATABASE_PATH`, `OPENAI_API_KEY` | none | Reasons do not read `OPENAI_API_KEY` (BR43) |

## 7. Business logic and validation

`service.score()` runs these steps for each at-risk order, inside OV-04's cached steps 4–6 (OV-04 spec §7):

1. **Rule results (BR38).** Use the nine `RuleResult`s already computed by `evaluate_rules` for this order; reasons never evaluate a rule again on their own.
2. **One reason per matched rule (BR38, BR42).** For each result with status `matched`, call that rule's sentence function (§7.1) with the order's `OrderFacts` and the `History`. Results `not_matched` and `not_available` give no reason; a `not_available` result keeps its `missing` text in `rules`, as today.
3. **Order (BR40).** Sort by severity descending (High, Medium, Low, OV-04 BR27), then by rule number ascending.
4. **Attach.** Set `AtRiskOrder.reasons`. The result is cached with the rest of the scoring.

A sentence function computes its figures from the same inputs, helpers and thresholds as its rule in `service.py` (`days_left`, `_route`, the RK8 weight and category tests, the RK9 day sums), so a reason cannot disagree with the rule that matched (§12). A matched rule whose figures cannot be computed is a programming error: it raises, `compute_scoring` turns it into `RISK_DATA_UNAVAILABLE`, and nothing is cached (OV-04 spec §8).

### 7.1 Sentences (intent BR39)

`D` = `history.as_of`. "Route" is the main seller's state to the customer state (OV-04 BR37). Rounding and plurals per §7.2.

| Rule | Figures | Sentence |
|---|---|---|
| RK1 | `days_needed` = ⌈route average transit − days in transit (0 if not handed over)⌉; `days_left` = promised day − `D` | `days_left` ≥ 2: "Needs about {days_needed} more days, but only {days_left} are left." · 1: "Needs about {days_needed} more days, but only 1 is left." · 0: "Needs about {days_needed} more days, but it is due today." ("more day" when `days_needed` is 1) |
| RK2 | `days_past_deadline` = `D` − earliest item handover deadline day | "Seller is {days_past_deadline} days past the handover deadline." |
| RK3 | `days_in_transit` = `D` − carrier day; `usual_transit_days` = route average transit, nearest whole | "In transit for {days_in_transit} days. This route usually takes {usual_transit_days}." |
| RK4 | `days_left` | ≥ 1: "Promised in {days_left} days." · 0: "Promised today." |
| RK5 | not approved by `D`: `waiting` true, `approval_days` = `D` − purchase day; approved: `waiting` false, `approval_days` = approval day − purchase day | Waiting: "Payment has been waiting for approval for {approval_days} days." · Approved: "Payment took {approval_days} days to be approved." |
| RK6 | `late_handover_percent` = 100 × handed over late ÷ handed over, for the main seller in the 180 days to `D`, nearest whole (§13 OQ-01) | "This seller handed over {late_handover_percent}% of recent orders late." |
| RK7 | `seller_state`, `customer_state` | "Orders from {seller_state} to {customer_state} are often late." |
| RK8 | `heavy` = any item over 10,000 g; `slow_category` = any item's category with 50+ delivered orders and a late share ≥ 1.5 × the overall (OV-04 spec §7.1); `heaviest_item_kg` = the heaviest item's weight ÷ 1,000, one decimal | Slow only: "This product category is often delivered late." · Heavy only: "An item in this order weighs {heaviest_item_kg} kg." · Both: "This product category is often delivered late, and an item in this order weighs {heaviest_item_kg} kg." |
| RK9 | `volume_increase_percent` = 100 × (average orders per day over the 7 days up to the purchase day ÷ average over the 28 days before them − 1), nearest whole | "Order volume was {volume_increase_percent}% higher than usual when this order was placed." |

RK8 computes `heavy` and `slow_category` separately, because the rule stops at the first item that matches.

### 7.2 Numbers and plurals (intent BR41)

- Whole numbers everywhere except `heaviest_item_kg` (one decimal, always shown, e.g. "12.0").
- RK1 `days_needed` is rounded up, so it is always more than `days_left` (it is > `days_left` by the rule).
- "Nearest" means half up (2.5 → 3), not Python's `round` (half to even). The weight is rounded from whole grams, so it is exact: 10,050 g → "10.1 kg", 12,340 g → "12.3 kg" (§13 OQ-05).
- A day count of 1 reads "1 day" ("Seller is 1 day past …", "Promised in 1 day.", "In transit for 1 day.", "… for 1 day.", "… took 1 day …"). RK1 with 1 day left reads "only 1 is left". Thousands use no separator (no figure reaches 1,000 on the data).

| Intent rule | Enforced in | Order of checks | Failure → error code |
|---|---|---|---|
| BR38, BR42 | `risks/reasons.py` `build_reasons` | 1–2 | — |
| BR39, BR41 | `risks/reasons.py` sentence functions | 2 | `RISK_DATA_UNAVAILABLE` only on a programming error (§7) |
| BR40 | `risks/reasons.py` | 3 | — |
| BR43 | `risks/` (no `llm` import) | — | — |
| BR44, BR45 | `features/risks/RiskReasons.tsx`, `RiskTable.tsx` | display | — |
| BR46 | every changed file (additions only) | — | — |

## 8. Error handling

| Code | HTTP/type | Message (from intent §11) | Raised where | Side effects on failure |
|---|---|---|---|---|
| `RISK_DATA_UNAVAILABLE` | 503 `{"detail": {"code", "message"}}`, unchanged | "At-risk orders are not available right now." | As OV-04 spec §8, and `compute_scoring` when a sentence function raises | None (read-only; nothing is cached on failure) |
| FastAPI validation | 422, unchanged | Not shown | FastAPI | None |

No new error code. The web module maps errors exactly as OV-04 (`unavailable`); the page shows OV-04's message and no reasons (intent §9).

## 9. Security, privacy and permissions

| Concern | Design |
|---|---|
| Authorization | None, as OV-04: no sign-in; the list and its reasons are visible to anyone who can reach the app (OV-04 intent OQ-04, answered). |
| Input sanitisation | No new input. Sentences are filled from values the server read; the web renders them as text (React escaping, no `dangerouslySetInnerHTML`). |
| Data exposure | **New, approved (constitution.md §2.4; §13 OQ-01, answered by Devika, 2026-12-29):** each RK6 reason shows its main seller's share of late handovers in the 180 days to `D`, a figure about an individual seller (132 orders on `D`). Other figures are either the order's own dates, already shown or derivable from the list (days left, days past the handover deadline, days in transit, approval days), or aggregates over many orders (a route's usual transit time, the order-volume increase), or already shown (states). Item weight is a product attribute. Withheld, as OV-04: customer IDs, city, postcode, prices, payments, reviews. Nothing is logged. |
| Secrets | None. No OpenAI call; `OPENAI_API_KEY` is not read (BR43). |
| Server-side enforcement vs UI hints | Which reasons an order has, their order and their text are decided on the server. The page only displays them. |

## 10. Non-functional considerations

| Area | Requirement or approach |
|---|---|
| Performance | Reasons are built once inside the cached scoring, for at most 672 orders on `D`, from facts already in memory: no new query. Targets stay OV-04's: first request within 15 s, later within 200 ms (OV-04 spec §10). The response grows by about 150 bytes per order (50 per page). |
| Accessibility | The toggle is a native `<button>` (Enter and Space), with `aria-expanded` and `aria-controls`, visible focus as the existing buttons; the expanded list is an ordered list with an accessible name; "Not available" items carry the rule name for screen readers, as OV-04 does. |
| Compatibility / backward compatibility | Additions only. `reasons` is a new field with a default; no field is removed or renamed; the request is unchanged. The table keeps its 8 columns, headers and cell order, so OV-04's tests (`apps/api/tests/test_risk_*.py`, `apps/web/tests/risk-orders.test.tsx`) and OV-01 to OV-03's tests pass unchanged (AC-56; constitution.md §4.8.2). The web type makes `reasons` optional so that OV-04's test fixtures still type-check (§13 OQ-07). |
| Observability | N/A: the project has no logging or metrics. |

## 11. Alternatives considered

| Option | Pros | Cons | Decision |
|---|---|---|---|
| Build the text on the server, in the cached scoring | One wording for every screen (BR45); computed once; testable in Python with the rules | Larger response | Chosen (issue Technical notes) |
| Build the text in the browser from `facts` | Smaller response | A second screen (#30, DR-07) would need the same code; wording could drift | Rejected (BR45) |
| Return the figures from each rule function and build reasons from them | Figures computed once | Changes OV-04's rule functions and their tests, a completed story (constitution.md §4.8) | Rejected |
| A new "Main reason" column | A clearer table | Changes OV-04's column list and its AC-31 test, a completed story's contract; needs a change approved in OV-04 first | Rejected for now (§13 OQ-03) |
| Expanded reasons inside the Risks cell | No extra row | A long cell in a narrow column; harder to read | Rejected |
| Expanded reasons in a full-width row below | Readable; common pattern | One more row while expanded | Chosen |

## 12. Design risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| A sentence's figures disagree with its rule (e.g. computed differently) | Low | High | Sentence functions reuse the rule's helpers and thresholds (§7); a test over every at-risk order on the clean data checks one reason per matched rule (intent §13 case 4) |
| Halfway values round differently than expected: 34 of the 83 heavy-item RK8 matches on `D` are at a multiple of 50 g (e.g. 10,050 g) | High | Low | Half up from whole grams (§7.2, §13 OQ-05); a test covers 10,050 g |
| RK1 rounding up overstates the days needed: on `D`, 5.03 days needed reads "about 6" | Medium | Low | Accepted in intent OQ-04 (Gate 1), so a reason never says the days needed equal the days left |
| The RK6 figure is not approved (§13 OQ-01) | Low | Medium | Answered "yes" by Devika (2026-12-29); no change needed |
| The Risks cell becomes long on narrow screens | Medium | Low | The table already scrolls horizontally (`.risk-table__wrap`); the main reason is one sentence |
| OV-04's code on `feature/OV-04-55-at-risk-orders` is not merged into `develop` yet | High until merged | Medium | The plan's branch must start from a `develop` that contains OV-04 (plan pre-flight) |

---

## GATE 2 — Spec approval

<!-- Completed by a HUMAN approver only. The agent never ticks boxes, fills in this table, or sets status spec-approved. -->

**Approver checklist**

- [x] Every intent item is mapped in §2, and nothing out of scope is designed.
- [x] The design follows the project architecture and conventions (§4).
- [x] Contracts §§4–8 are complete and backward compatible, or the breakage is accepted.
- [x] Security and non-functional requirements are addressed (§§9–10).
- [x] Risks are acceptable (§12).
- [x] No `open` blocking question in §13 (constitution.md §5.3); every `assumed` question in §13 is reviewed. Approving accepts each assumption unless it is overridden in Notes, and the agent then records it as `answered` ("Assumption accepted at Gate 2").

| Decision | Approver | Date | Notes |
|---|---|---|---|
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-29 | v0.2 |

On approval the human sets status: `spec-approved`.

---

# Part C — Tracking

## 13. Open questions and decisions

Columns follow constitution.md §5. "Blocking" means it blocks Gate 2. The owner is the technical lead unless stated.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | (Intent OQ-09.) May each RK6 reason show its main seller's share of late handovers in the 180 days to `D` (e.g. "24%"), on the list, to anyone who can reach the app? It is new record-level data about an individual seller (§9). If not, the RK6 sentence must change (for example "This seller often hands over orders late."), which changes intent BR39 and goes back to Gate 1. | Data exposure (constitution.md §2.4); RK6 sentence and `facts` (§6.1, §7.1); 132 orders on `D`. | blocking: data exposure (constitution.md §5.3) | Agent / 2026-12-29 | Product owner (intent OQ-09) | answered | Devika, 2026-12-29: "yes". Each RK6 reason may show its main seller's share of late handovers in the 180 days to `D`, as designed in §6.1, §7.1 and §9. |
| OQ-02 | (Intent OQ-12.) This story shares the ID DR-04 with issue #30. The branch will be `feature/DR-04-56-<title>` (constitution.md §4.7.2). Should one of them get a new ID? | Traceability only. | non-blocking: the issue number identifies the story | Agent / 2026-12-29 | Product owner (intent OQ-12) | open | (Story identity: no assumption is made, constitution.md §5.3.) |
| OQ-03 | Where does the main reason go? OV-04's list has 8 fixed columns (OV-04 spec §6.2, its AC-31 test), so a new "Main reason" column would change a completed story. | Whether this story only adds to OV-04 (intent BR46, OQ-08). | non-blocking: placement only | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: in the existing Risks cell, below the rule names, with the toggle; no new column (2026-12-29). A column can be added later through a change to OV-04. Relied on by: §3, §4, §6.2, §11. |
| OQ-04 | How do expanded rows behave? | Interaction detail (BR44). | non-blocking: display only | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: a full-width row directly below the order; several can be open at once; all collapse when a new page of results arrives (2026-12-29). Relied on by: §6.2, §11. |
| OQ-05 | How are halfway values rounded? Python's `round` rounds half to even, and 34 of the 83 heavy-item RK8 matches on `D` are at a multiple of 50 g (e.g. 10,050 g). | The figures in the sentences (BR41, AC-53). | non-blocking: changes only how figures read | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: half up; the weight rounded from whole grams (10,050 g → "10.1 kg"); RK1 always up (intent OQ-04) (2026-12-29). Relied on by: §7.2, §12. |
| OQ-06 | What does `facts` hold (issue Technical notes name it but do not define it)? | The contract DR-07 (#59) will build on. | non-blocking: an addition to the response | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: the figures as shown in the sentence, after rounding, with the fixed keys in §6.1, so the text and the figures always agree (2026-12-29). Relied on by: §6.1, §7.1. |
| OQ-07 | OV-04's web test fixtures build orders without `reasons`, and the tests are type-checked (`tsconfig.json` includes `tests`). Make `reasons` optional in the web type? | AC-56: OV-04's tests must pass unchanged. | non-blocking: a type detail | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: `reasons?: Reason[]` in `api.ts`; a missing field shows no main reason and no toggle; the server always sends it (2026-12-29). Relied on by: §4, §6.2, §10. |
| OQ-08 | Accessible names not in intent §11: the expanded list is labelled "All reasons"; "Not available" items carry the rule name for screen readers only, as OV-04 does. | Screen-reader text. | non-blocking: wording for assistive technology | Agent / 2026-12-29 | Product owner | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: as written (2026-12-29). Relied on by: §6.2, §10. |
| OQ-09 | Who approves this spec at Gate 2? `spec_approver` is blank because no one was named in this run (OV-01 to OV-04: Devika). | Gate 2 needs an approver. | non-blocking: the approver is recorded at Gate 2, by the approver or the skill's gate command | Agent / 2026-12-29 | Technical lead | answered | Devika, recorded at Gate 2 (2026-12-29): `spec_approver: Devika`. |
| OQ-10 | (Code review T10, plan §18.1 R1.) If an RK7 order's main seller has no state (seller missing from `olist_sellers`, or a NULL state), RK7 can still match on the route (None, customer state), but the RK7 sentence and `facts` (§6.1, §7.1) have no wording or value for an unknown state, so the whole list answers 503. Should RK7 read differently, or should OV-04 treat that route as not assessable? | Robustness of the list for data the importer could load in future. Neither copy of the data has such a seller or customer (checked 2026-12-29). | non-blocking: cannot happen on the current data; a fix changes BR39 or the §6.1 contract (or OV-04's RK7, a completed story) | Agent (code review) / 2026-12-29 | Technical lead | assumed | Assumed by agent: keep the approved design: build_reasons raises RISK_DATA_UNAVAILABLE (503, nothing cached), as for any reason that cannot be computed (§7, §8) (2026-12-29). Relied on by: `reasons.py` rk7, plan §18.1 R1, R2. |

## 14. References

| Reference | Used for |
|---|---|
| constitution.md (v0.5) | Stack (§3), record-level data (§2.4), completed stories (§4.8), questions (§5) |
| CLAUDE.md | Feature slices; the `/api` router; commands |
| docs/architecture.md | A2–A3 slices and boundaries |
| docs/domain.md | Entities and statuses |
| tasks/work/OV-04/DR-04/intent.md v0.2 | Source of every requirement |
| tasks/work/OV-04/OV-04/intent.md v0.6; spec.md v0.5 | Rules RK1–RK9, `D`, "Not available", the endpoint and the list this story adds to |
| `apps/api/app/modules/risks/{service,schemas}.py` | Rule functions, facts, history, scoring and cache |
| `apps/web/src/features/risks/{api.ts,RiskTable.tsx}`, `apps/web/tests/risk-orders.test.tsx` | The list, the types and the OV-04 tests that must pass unchanged |
| Clean copy of the Olist data (`python -m app.db.importer --db <path>`), queried 2026-12-29 | Figures in §9 and §12 (RK6 132 orders; RK8 heavy weights 10,050–30,000 g, 34 at a multiple of 50 g; RK1 needs 4.69–17.10 days; RK2 1–10 days, 12 orders at 1 day; RK3 route averages 3.87–18.18 days; RK5 3–4 days) |

## 15. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-29 | 0.1 | → draft | Agent | Created from intent DR-04 (#56) v0.2, approved at Gate 1 by Devika (2026-12-29). Code and OV-04 tests read; figures measured on a clean copy of the data. |
| 2026-12-29 | 0.1 | draft → spec-review | Agent | Parts A–B filled in; every S, BR and AC of the intent mapped in §2. 9 questions: 6 `assumed` (OQ-03 to OQ-08), 3 `open` under constitution.md §5.3 (OQ-01 data exposure, blocking; OQ-02 identity; OQ-09 approver). Ready for Gate 2 review; Gate 2 cannot be approved until OQ-01 is answered. |
| 2026-12-29 | 0.2 | — (spec-review) | Agent | Recorded the owner's answer to OQ-01 (intent OQ-09), "yes", from the user's feedback (constitution.md §5.7). It matches the design: §1, §9 and §12 updated to say so; contracts §§4–8 unchanged. No `open` blocking question remains; OQ-02 and OQ-09 stay open, non-blocking. |
| 2026-12-29 | 0.3 | spec-review → spec-approved | Agent | Approval recorded from the user's instruction (`approve spec`, confirmed "yes"; skill §2.1): Gate 2 "Approved", Devika, 2026-12-29, v0.2; checklist ticked; `spec_approver` Devika. Assumptions OQ-03 to OQ-08 accepted at Gate 2; OQ-09 answered. OQ-02 (shared ID) stays open, non-blocking. |
| 2026-12-29 | 0.4 | spec-approved → in-delivery | Agent | Created and linked `tasks/work/OV-04/DR-04/plan.md` v0.1 (`plan-review`). Parts A–B unchanged. |
| 2026-12-29 | 0.5 | — (in-delivery) | Agent | Delivery status (plan T9): built as designed; one minor deviation recorded in plan §18 #1 (the 503 for a failing sentence is raised in `build_reasons`, same contract). Parts A–B and contracts §§4–8 unchanged. |
| 2026-12-29 | 0.6 | — (in-delivery) | Agent | Added OQ-10 (`assumed`) from the T10 code review (plan §18.1 R1): RK7 with an unknown seller state. Parts A–B and contracts §§4–8 unchanged. |
