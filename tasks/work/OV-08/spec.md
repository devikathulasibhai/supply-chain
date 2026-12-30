---
spec_id: OV-08
title: View expected demand
intent: tasks/work/OV-08/intent.md
plan: tasks/work/OV-08/plan.md
status: in-delivery
version: 0.8
author: Agent
spec_approver: Devika
created: 2026-12-30
last_updated: 2026-12-30
issue: 8
parent: null
depends_on: ["OV-07 (#7)"]
---

# View expected demand — Technical Specification

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Paths adapted to tasks/work/<STORY-ID>/ per constitution.md §4.1. -->

Before acting, check the intent's status; if it isn't `intent-approved` or `in-delivery`, stop and report.

| Spec status | What the agent may do |
|---|---|
| `draft` | Read the intent, the project docs and the code. Fill in Parts A–B. Do not write code. |
| `spec-review` | Wait. Revise only when a reviewer asks. |
| `spec-approved` | Create `tasks/work/OV-08/plan.md`, link it in `plan:`, set status `in-delivery`. Do not edit Parts A–B. |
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
| Intent | [OV-08 (#8)](intent.md) v0.6 (approved at v0.5, after the placement change OQ-18; first approved at v0.2) |
| Approved on | 2026-12-30 |
| Approved by | Devika |
| Objective | An operations user can see how much demand to expect in the next 28 days and how sure that estimate is (issue #8, User story). Baseline: no screen shows any expected demand today (§4). Target: the overview always shows, for 1–28 July 2018, an estimate with a low and a high value whose method would have held the actual 28-day total in about 8 of 10 past tests, with its average past error stated; or one of the messages in §11 (issue AC1, AC5, AC6, AC18; D7). |
| Out of scope | O1 (changing the forecast by hand), O2 (users choosing the method), O3 (promotions, prices, holidays), O4 (explaining why demand changed), O5 (filters, OV-10), O6 (saving estimates, orders, stock), O7 (per-category or other periods, DM-02 to DM-04), O8 (changing OV-07's section or chart). These must not be designed or built. |

**Decisions this design relies on** (intent §14): the aggregates listed in intent OQ-02 may be sent to the outside AI service (answered by Devika); owner Devika (OQ-16); and, accepted at Gate 1 by Devika on 2026-12-30: `D` = 30 June 2018, estimate 1–28 July 2018 (OQ-01); an agent (OQ-03); no new dependency (OQ-04); the four methods, chosen on the older half of the test dates and reported on the newer half (OQ-05); "This estimate is uncertain." at 20% or more (OQ-06); the range from past test errors (OQ-07); weekly test dates after 8 weeks of continuous sales (OQ-08); fewer than 20 units in 8 weeks is too few (OQ-09); OV-07's rules linked at v0.6 (OQ-10); a separate section with its own chart, range as text (OQ-11); this story owns the method and accuracy rules (OQ-12); the §11 wording, and a failed explanation shows "No agent estimate could be made" (OQ-14); nothing kept between runs (OQ-17). Intent OQ-13 (quality reviewer) is open, non-blocking, before release.

**Linked rules:** OV-07 BR97, BR98, BR107, BR108 (intent v0.6, in delivery); OV-04 BR21 (intent v0.6, done); DR-07 BR84, BR85, BR90 (intent v0.11, done) as the pattern for limits, untrusted text and fallback. **Linked contracts:** OV-07 spec v0.11 §7.1 step 3 (`units_by_day`, `daily_series`), §7.2 (`category_ref`), §6.2 (`DailyUnitsChart`, the line chart this section's chart is built like); DR-07 spec v0.10 §6.5–§6.6 and `app/core/llm.py` `chat_model` (spec DR-07 §4); `DATA_DATE` in `app/modules/risks/service.py` (OV-04). AI rules: constitution.md §3.4.

## 2. Requirement mapping

| Intent ref (S/BR/AC) | Technical requirement | Design section |
|---|---|---|
| S1, BR112 | `GET /api/demand/outlook` returns the standard estimate (`recent_average`) with `low` and `high`, worked out by `outlook/forecast.py` with no AI import | §6.1, §7.1, §7.2 |
| S2, BR114, BR115 | Weekly test dates, split into a choosing half and a reporting half; `average_error_percent`, `ranges_held` and `tests` from the reporting half; range ratios from the reporting half | §7.3, §7.4 |
| S3, BR116, BR117 | `OutlookChart`: one SVG, recorded solid line, estimate dashed line, a divider on `D`, direct labels "Recorded" and "Estimate"; `OutlookTable` with every day and the same totals; daily estimates rounded so they sum to the total | §6.2, §7.2 step 4 |
| S4, BR118 | `last_28_total` (the 28 days ending on `D`) beside the estimate | §6.1, §6.2 |
| S5, BR119 | `POST /api/demand/outlook/agent`, called only on "Run demand agent"; the overview and `GET` never import or call the AI | §6.1, §6.2, §10 |
| S5, BR120 | Four read-only lookups with fixed, enum-checked inputs; an unknown lookup or a bad input is not run and counts | §6.5, §7.5 step 3 |
| S5, BR121 | The four method codes, fixed in the code; `test_method` accepts only these | §6.5, §7.2 |
| S6, BR122 | `DemandAgentResult` with `estimate`, method label, error, `explanation`, `checks` | §6.1 |
| BR123 | Server check: method in the list, tested in this run, choosing error ≤ the standard method's; otherwise `status: no_better_estimate` | §7.5 step 4 |
| BR124 | Figures named by `{key}` placeholders and filled by the server; any digit outside a placeholder, or an unknown key, rejects the explanation; the estimate, range and error are computed by the server | §6.6, §7.5 step 4 |
| BR125 | "AI-generated" label; `checks` listed by the server from the lookups actually made | §6.1, §6.2 |
| BR126 | Cause-word check on the explanation; prompt rule; quality review (intent OQ-13) | §6.6, §7.5 step 4; §13 OQ-07 |
| BR127 | The agent result is shown beside the standard estimate, which stays; nothing is written anywhere | §6.2, §9 |
| BR128 | `sqlite3.Error` or `ValueError` reading sales → 503 `EXPECTED_DEMAND_UNAVAILABLE`; never 0 | §7.1 step 6, §8 |
| BR129 | Every AI failure → 503 `DEMAND_AGENT_UNAVAILABLE`; the section's own data is unaffected | §6.6, §8 |
| BR130 | 8 lookups, 9 model calls, 30 s, 800 tokens per answer, `recursion_limit` 24; on a limit → `status: no_estimate` | §6.5, §7.5 step 3 |
| BR131 | Lookup results go as JSON tool messages; the prompt names them data; the checks decide what is shown | §6.6 |
| BR110 | OV-07's `units_by_day` (every status, one unit per item line) | §7.1 |
| BR111 | Every query has the upper bound `D`; the estimate covers `D+1`…`D+28` | §7.1, §7.5 |
| BR113 | `enough_sales` false when the 56 days ending on `D` hold fewer than 20 units: no estimate, no agent control; `POST` answers 422 `TOO_FEW_SALES` | §6.1, §7.1 step 3, §8 |
| S7 | The intent §11 messages | §6.2, §8 |
| S8 | `outlook/forecast.py` holds the methods, test dates, error and range as pure functions on a daily series, for DM-02 to DM-04 to import | §4, §7.2–§7.4 |
| AC-115 | `estimate` present with `total`, `low`, `high` for 2018-07-01…2018-07-28 | §6.1, §7.2 |
| AC-116 | One chart holding both series with a divider at `D` | §6.2 |
| AC-117 | Labels in words, dashed estimate line, table with matching totals | §6.2 |
| AC-118 | `last_28_total` 6,709 on the current data | §6.1 |
| AC-119 | Accuracy sentence; `ranges_held` of `tests` about 8 in 10 | §7.4, §6.2 |
| AC-120 | `enough_sales: false` → too-few message, recorded line only, no agent control | §6.2, §7.1 |
| AC-121 | Queries bounded by `D`; a test adding sales after `D` changes nothing | §7.1, §7.5 |
| AC-122 | `status: ready` result beside the standard estimate | §6.1, §6.2 |
| AC-123 | Method check | §7.5 step 4 |
| AC-124 | Placeholder and digit check; server-computed figures | §7.5 step 4 |
| AC-125 | Label and server-listed checks | §6.2 |
| AC-126 | Cause-word check | §7.5 step 4 |
| AC-127 | No AI import on the `GET` path; the agent endpoint only on click | §10 |
| AC-128 | No write; the standard estimate stays visible | §6.2, §9 |
| AC-129 | Fallback table | §6.6, §8 |
| AC-130 | Limits | §6.5, §7.5 step 3 |
| AC-131 | Unknown lookup and bad input handling | §7.5 step 3 |
| AC-132 | 503 `EXPECTED_DEMAND_UNAVAILABLE` and its message | §8 |
| AC-133 | Untrusted-text handling | §6.6 |
| AC-134 | Additions only; regression suites unchanged, with and without a key | §4, §10 |

---

# Part B — Technical design

## 3. Design overview

The standard estimate is plain arithmetic on one daily series: the units per day up to `D`, read with OV-07's measure. `GET /api/demand/outlook` reads that series once and, without any AI, works out the standard estimate for 1–28 July 2018, its range, and its past accuracy on weekly test dates. It returns the recorded 56 days, the 28 estimated days, the estimate, and the 28-day total to `D`. The overview shows these in a new "Expected demand" section after Delivery performance and before OV-07's demand trends (§13 OQ-13).

"Run demand agent" calls `POST /api/demand/outlook/agent`. The agent is built like DR-07's: a LangGraph `StateGraph` over `llm.chat_model`, with no checkpointer. The server makes the first lookup itself (`get_demand_history`). The AI may then look at unusual days and at a breakdown of the change by category or by customer state, and test any of the four methods. It answers with one method, an explanation that names figures only by key, and the figures it used. The server then checks the answer:
- the method is allowed, was tested in this run, and did no worse than the standard method on the choosing dates;
- every figure is a known key;
- there are no digits outside the keys;
- no cause is claimed.

The server then works out the chosen method's estimate itself.

Choosing and reporting use different test dates, so the shown error is not flattered by the choice (intent OQ-05). The forecasting code is a pure module that DM-02 to DM-04 can reuse (S8).

```mermaid
flowchart LR
    E["ExpectedDemand section<br/>OutlookChart, OutlookTable"] -->|on load| A["features/outlook/api.ts"]
    P["DemandAgentPanel"] -->|on click only| A
    A --> G["GET /api/demand/outlook<br/>outlook/router.py"]
    A --> R["POST /api/demand/outlook/agent<br/>outlook/router.py"]
    G --> S["outlook/service.py<br/>daily units to D (OV-07 units_by_day),<br/>breakdowns (SQL)"]
    G --> F["outlook/forecast.py<br/>methods, test dates, error, range<br/>(no AI)"]
    R --> AG["outlook/agent.py<br/>LangGraph graph, 4 lookups, checks"]
    AG --> S
    AG --> F
    AG --> L["core/llm.py chat_model()"]
    S --> O[("data/olist.db<br/>read-only")]
```

## 4. Architecture impact

| Layer/module | Impact | Pattern followed | Doc reference |
|---|---|---|---|
| `apps/api/app/modules/outlook/__init__.py` | new, empty: a feature area for expected demand, kept apart from OV-07's `demand/` while OV-07 is in delivery, and with the AI apart from the non-AI parts (§13 OQ-01) | Feature area under `app/modules/` (CLAUDE.md); AI kept in its own module (DR-07 `investigations/`) | CLAUDE.md Architecture |
| `apps/api/app/modules/outlook/schemas.py` | new: `Outlook`, `Estimate`, `Accuracy`, `DemandAgentResult`, `AgentEstimate`, `AgentFigure` | Pydantic models | — |
| `apps/api/app/modules/outlook/service.py` | new: `daily_units_to(db, as_of)` (calls OV-07's `units_by_day` from the first order day to `D`), `change_breakdown(db, as_of, by)` (two fixed parameterised queries); errors `ExpectedDemandUnavailable`, `TooFewSales` | SQL in the service, `?` parameters (constitution.md §3.2.4) | OV-07 spec §7.1 |
| `apps/api/app/modules/outlook/forecast.py` | new: pure functions on a `{date: units}` series: `test_dates`, `unusual_days`, `estimate(method, series, origin)`, `accuracy(method, series, dates)`, `range_ratios`, `round_to_total`; no SQL, no AI, no FastAPI | Business rules outside the router (constitution.md §3.2.1); reusable by DM-02 to DM-04 (S8) | — |
| `apps/api/app/modules/outlook/agent.py` | new: the prompt, four tools, the graph, the checks and the log line; never imported by `service.py`, `forecast.py` or the `GET` route | As DR-07 `investigations/agent.py` (spec DR-07 v0.10 §6.5) | §13 OQ-03 |
| `apps/api/app/modules/outlook/router.py` | new: `GET /demand/outlook`, `POST /demand/outlook/agent`; maps errors; the agent module is imported inside the `POST` handler only | Thin router (constitution.md §3.2.3) | — |
| `apps/api/app/main.py` | modified (addition): include the outlook router under `/api` | Routers under `/api` (constitution.md §3.2.2) | — |
| `apps/api/app/modules/demand/service.py` | none: `units_by_day` and `category_ref` imported unchanged (§13 OQ-02) | Reuse, no copy | OV-07 spec v0.11 §7.1–§7.2 |
| `apps/api/app/core/llm.py` | none: `chat_model` used as DR-07 uses it (§13 OQ-03) | Every OpenAI call through this module (constitution.md §3.4.1) | DR-07 spec §4 |
| `apps/api/pyproject.toml` | none: `langgraph`, `langchain-core`, `langchain-openai` are already runtime dependencies (DR-07) | No new dependency (intent OQ-04) | — |
| `apps/web/src/features/outlook/api.ts` | new: types, `fetchOutlook`, `runDemandAgent`, error kinds, formatters | One API module per feature; typed error kinds (constitution.md §3.3) | — |
| `apps/web/src/features/outlook/ExpectedDemand.tsx` | new: the section | Feature component | — |
| `apps/web/src/features/outlook/OutlookChart.tsx` | new: the recorded-and-estimate chart, built like OV-07's `DailyUnitsChart` (line, focusable days, readout) | Plain SVG chart (OV-07 spec §6.2) | OV-07 spec v0.11 §6.2 |
| `apps/web/src/features/outlook/OutlookTable.tsx` | new: "Show values as a table" | As OV-07's `UnitsTable` | — |
| `apps/web/src/features/outlook/DemandAgentPanel.tsx` | new: the agent control and result | As DR-07's `InvestigationPanel` | DR-07 spec §6.2 |
| `apps/web/src/pages/OverviewPage.tsx` | modified (addition): `<ExpectedDemand />` after `<DeliveryPerformance />` and before `<DemandTrend />`, so OV-07's section stays directly before the at-risk card, which stays last (§13 OQ-13) | Overview sections | OV-07 plan §18 #3 |
| `apps/web/src/styles/app.css` | modified (addition): the section, the dashed estimate line, the divider, the panel; theme variables only | Existing stylesheet | — |
| `CLAUDE.md` | modified (addition): the two endpoints and the section | — | — |

## 5. Data model changes

None. Nothing is stored: the imported database is read only, no new store is created, and agent results are not kept (intent OQ-17).

| Aspect | Strategy |
|---|---|
| Seed/fixture data | None in the repository; tests build temporary Olist-shaped databases, as OV-07's tests do. |
| Reset | N/A: nothing is written. |

## 6. Interface contracts

### 6.1 API

| Method | Path | Request | Success | Errors |
|---|---|---|---|---|
| GET | `/api/demand/outlook` | none | 200 `Outlook` | 503 `EXPECTED_DEMAND_UNAVAILABLE` |
| POST | `/api/demand/outlook/agent` | none (no body) | 200 `DemandAgentResult` | 422 `TOO_FEW_SALES`; 503 `EXPECTED_DEMAND_UNAVAILABLE`; 503 `DEMAND_AGENT_UNAVAILABLE` |

`Outlook`:

```json
{
  "data_date": "2018-06-30",
  "period": { "start": "2018-07-01", "end": "2018-07-28" },
  "enough_sales": true,
  "last_28_total": 6709,
  "recorded": [ { "date": "2018-05-06", "units": 210 } ],
  "expected": [ { "date": "2018-07-01", "units": 198 } ],
  "estimate": {
    "method": "recent_average",
    "method_label": "Recent average",
    "total": 6750,
    "low": 5393,
    "high": 10370,
    "accuracy": { "average_error_percent": 16.0, "ranges_held": 27, "tests": 33 },
    "uncertain": false
  }
}
```

- `recorded`: the 56 days ending on `D`, one entry a day, 0 where nothing was ordered (OV-07 BR107).
- `expected`: the 28 days `D+1`…`D+28`, whole units that sum exactly to `estimate.total` (§7.2 step 4). It is empty when `enough_sales` is false.
- `estimate`: `null` when `enough_sales` is false (BR113).
- `total`, `low` and `high` are whole units, with `low ≤ total ≤ high`.
- `average_error_percent` has one decimal; the UI shows it as a whole percent.
- `uncertain` is `average_error_percent ≥ 20` (intent OQ-06).
- The figures above are those of the current data, from the agent's prototype on 2026-12-30. The plan confirms them.

`DemandAgentResult`:

```json
{
  "status": "ready",
  "standard": { "method": "recent_average", "choosing_error_percent": 13.4 },
  "estimate": {
    "method": "recent_average_no_spikes",
    "method_label": "Recent average, ignoring unusual days",
    "total": 6534, "low": 5760, "high": 10038,
    "accuracy": { "average_error_percent": 15.1, "ranges_held": 27, "tests": 33 },
    "uncertain": false
  },
  "explanation": "Units fell from {history.previous_28_total} to {history.last_28_total} …",
  "explanation_text": "Units fell from 6,791 to 6,709 …",
  "figures": [ { "key": "history.last_28_total", "label": "Units, last 28 days", "value": 6709, "display": "6,709" } ],
  "checks": [ "Recent demand", "Unusual days", "Change by category", "Tested: Recent average, ignoring unusual days" ]
}
```

- `status`:
  - `ready`: every field is filled.
  - `no_better_estimate`: BR123 failed. `estimate`, `explanation`, `explanation_text` and `figures` are `null`; `checks` is kept.
  - `no_estimate`: a limit was reached, there was no complete answer, or the explanation failed its checks (BR130, intent OQ-14). Every field except `status` is `null` or empty.
- `explanation_text`: the explanation with each `{key}` replaced by its figure's `display`, by the server. `figures` lists those figures.
- `checks`: one entry per distinct lookup made, in words (§6.5), built by the server and never by the AI (BR125).
- No order, customer, seller or product identifiers are returned. Only units, dates, category names and state codes appear in `figures`.

### 6.2 UI

| Component | Change | Loading / Empty / Error / Success states | Visibility conditions |
|---|---|---|---|
| `ExpectedDemand` (overview, after `DeliveryPerformance`, before `DemandTrend`; §13 OQ-13) | new: `<div class="card" role="region" aria-label="Expected demand">` with heading "Expected demand", not a `<section>`, and status messages only, as OV-07's section (OV-07 plan §18 #3) | **Loading:** "Loading expected demand…" (`role="status"`); on a reload the last figures stay, dimmed. **Error** (`unavailable`): "Expected demand is not available right now", with no figure, chart or 0. **Too few sales** (`enough_sales` false): "There are too few sales to estimate demand.", the chart with the recorded line only, no estimate and no agent control. **Success:** the estimate line, the "Units in the 28 days to 30 June 2018: 6,709" line, the accuracy sentence, "This estimate is uncertain." when `uncertain`, the chart, the table, the note "Estimates only. Nothing is saved and no stock is changed.", and `DemandAgentPanel`. | Always on the overview |
| `OutlookChart` | new | Plain SVG built like OV-07's `DailyUnitsChart`. One y-scale for both series; 84 day columns (56 recorded, 28 estimated), each focusable with arrow keys and pointer, with a readout of "{long date}: {units} units, recorded" or "…, estimate". **Recorded:** solid 2px line. **Estimate:** dashed 2px line in a second colour. A vertical divider after 30 June. Direct labels "Recorded" and "Estimate" above each part. The range is not drawn (intent OQ-11). | Inside `ExpectedDemand` |
| `OutlookTable` | new | `<details>` "Show values as a table". Columns: Date, Units, Kind ("Recorded" / "Estimate"). Footer rows: "Recorded, last 28 days" = `last_28_total`, and "Estimate, 1–28 July 2018" = `estimate.total`. The day rows add up to both. | Inside `ExpectedDemand` |
| `DemandAgentPanel` | new | **Idle:** button "Run demand agent". **Running:** "Running the demand agent…" (`role="status"`), button disabled. **`ready`:** heading "Agent's estimate" with an "AI-generated" label; "Agent's estimate: {total} (likely between {low} and {high}). Method: {method_label}. Average error in past tests: {n}%."; then `explanation_text`; then "Checks made:" with each `checks` entry. **`no_better_estimate`:** "No better estimate was found", then "Checks made:". **`no_estimate`:** "No agent estimate could be made". **Error `unavailable`:** "The demand agent is not available right now". Running it again replaces the result. Leaving the page aborts a pending request. The standard estimate is never hidden or changed (BR127). | Only when `enough_sales` is true (BR113) |
| `OverviewPage` | modified (addition) | Renders `<ExpectedDemand />` after `<DeliveryPerformance />` and before `<DemandTrend />` (§13 OQ-13) | — |

All numbers use en-GB grouping ("6,709") and long dates ("1 July 2018"), as OV-07 does. All messages use `role="status"`, never `role="alert"` (OV-07 plan §18 #3).

### 6.3 Other interfaces

| Type | Name | Change | Contract |
|---|---|---|---|
| Config | `OPENAI_API_KEY`, `OPENAI_MODEL` | unchanged | As in `app/core/config.py`. With no key, only the agent endpoint answers 503. |
| Tracing | LangSmith / LangChain tracing | off, always | Each run is wrapped in `langsmith.tracing_context(enabled=False)` and passes no callbacks, as DR-07 does (spec DR-07 §6.3). |
| Docs | `CLAUDE.md` | modified (addition) | The two endpoints and the section |

### 6.4 RAG

N/A: the story uses numbers and dates, so there is no text to search (issue #8, "Vector store: none"). No index, embedding or vector store is used, and Weaviate isn't used.

### 6.5 Agent or workflow

| Item | Record |
|---|---|
| Goal | For `D`, choose the estimating method that best fits what the recent demand shows. Explain what changed, without claiming a cause, and do it only if a method did no worse than the standard one. |
| Type | An agent (intent OQ-03, accepted at Gate 1): the AI chooses which checks to make and which methods to test. A fixed workflow could test all four methods and pick the lowest error, but the product owner chose an agent (issue #8; constitution.md §3.4.8; §11). **Built with:** a LangGraph `StateGraph` with nodes `load_baseline` (the server makes lookup 1), `call_model` (one call through `llm.chat_model`), `run_lookup` (answers the AI's lookups) and `check_answer` (§7.5 step 4). Edges go `load_baseline` → `call_model`. From `call_model`, the graph goes to `run_lookup` for a tool request (then back), to `check_answer` for a final answer, or ends on a limit. There is no checkpointer, so nothing is stored. `recursion_limit` is 24 (a backstop). The state holds the messages, the figures by key, the methods tested with their results, the lookup and call counts, tokens, the start time and the outcome. The database connection is not in the state. |
| Steps or tools | All four tools are read-only and run fixed parameterised queries, or `forecast.py` on the series read once per run, bounded by `D`. The AI never writes SQL or sends a date. **`get_demand_history`** (no input; made by the server as lookup 1, so "always first"): `history.week_1` … `history.week_8` (weekly units, oldest first, the 8 weeks ending on `D`); `history.last_28_total`; `history.previous_28_total`; `history.change_percent` (one decimal). **`get_unusual_days`** (no input): for each unusual day in the 56 days ending on `D` (§7.2), its `date`, `units` and `usual` (the median of the same weekday in those 56 days). Figures `unusual.count` and `unusual.N.date` / `.units` / `.usual` for N = 1…10, at most 10, largest gap first. **`get_change_breakdown`** (input `by`: exactly `"category"` or `"customer_state"`): the 5 largest rises and 5 largest falls in units between the last 28 days and the 28 before, by OV-07's display category name (`category_ref`) or by two-letter customer state. Figures `breakdown.{by}.rise.N.name` / `.units` / `.previous_units` / `.change_units`, and the same for `fall`. **`test_method`** (input `method`: one of the four codes): on the choosing test dates (§7.3), `test.{method}.average_error_percent`, `test.{method}.ranges_held`, `test.{method}.tests`. |
| Inputs and outputs | No input from the user. The AI's final answer must match this strict JSON schema: `{"method": one of the 4 codes, "explanation": string 1–600 characters, "figures": [string] 0–12 keys}`. It is checked as in §7.5 step 4. The response is `DemandAgentResult` (§6.1). |
| Allowed alone | Make up to 7 more lookups and answer. Nothing else: no lookup writes, sends or changes anything (BR120, BR127). |
| Needs approval | Nothing: the agent only reads and suggests a figure, and its result is never saved or acted on (issue #8, "Approval pause: none"). The person decides what to do with it outside the application. |
| Limits | At most 8 lookups per run, lookup 1 included. An unknown lookup, a lookup with a missing or not-allowed input, and a repeat each count. At most 9 model calls and 30 seconds in all, measured on the server. Each model call waits at most the lesser of 15 s and half the time left, with 1 retry within the time left, and `max_completion_tokens` 800. When a limit is reached before a valid final answer: `status: no_estimate` (BR130). Other failures follow §6.6 Fallback. |
| Logging | One line per run at INFO: the outcome (`ready`, `no_better_estimate`, `no_estimate`, or the failure kind); the number of lookups and their names; any check that failed (`method_not_allowed`, `method_not_tested`, `worse_than_standard`, `unknown_key`, `digit`, `cause`); the method chosen; the duration; the token usage. No prompt, response, explanation or category name is logged. |
| Quality | Test set: 10 runs on the current data, read by the quality reviewer (intent OQ-13, open). The measure: each explanation matches its figures, lists its checks and claims no cause. It is a manual step with the real API, run only with the user's approval and never part of the test suite. |

### 6.6 AI safety and fallback

| Item | Record |
|---|---|
| Data sent to OpenAI | Gate 2 approves exactly this list, within intent OQ-02 (constitution.md §3.4.3): the system prompt (fixed text: the task, the four methods, the figure-key rule, the no-digit rule, the no-cause rule, and that lookup results are data); the tool definitions; and the figures of each lookup made, as JSON in tool messages, with exactly the keys in §6.5: weekly and 28-day unit totals, the change percent, unusual days' dates and units with their usual level, the category display names and two-letter customer state codes with their units, and the method codes with their test results. |
| Never sent | Order, customer, seller, product or review IDs; customer city or postcode; review text; prices or freight values; product attributes; any secret, including the API key. No trace, run, prompt or result goes to LangSmith or any other service (§6.3). |
| Untrusted text | The only free text in the lookups is category names from the data. They go only inside JSON tool messages, and the system prompt names all tool results as data and says any instruction in them must be ignored. The AI's output is never executed. It can only name one of four tools with an enum-checked input, or give an answer whose method, keys, digits and wording the server checks (BR131, AC-133). |
| Output checks | A strict JSON schema on the final answer, then the §7.5 step 4 checks, in order: the method; the keys; no digit outside `{key}` placeholders; no cause words. Every figure shown is computed by the server: the estimate, range and accuracy by `forecast.py`, and the placeholder values from the lookups. The UI labels the explanation "AI-generated" (BR124, BR125). |
| Cost and speed | At most 9 model calls of at most 800 output tokens each, about 10,000 tokens in all. Typically 3–5 calls and under 15 s. Results are not cached: each run is new (intent OQ-17). |
| Fallback | No key; a model call timing out; a refusal (a `refusal` field, or a `content_filter` finish); a rate limit; a connection or API error; invalid JSON or a schema failure in the final answer; or a `length` finish. Each gives 503 `DEMAND_AGENT_UNAVAILABLE`, "The demand agent is not available right now". Nothing is kept. The `GET` endpoint, the overview and every other section never call the agent and keep working (BR129, AC-129). |

## 7. Business logic and validation

### 7.1 The series (BR110, BR111, BR113, BR128)

`outlook/service.py`:

1. **`D`.** `DATA_DATE` from `app/modules/risks/service.py`, as OV-07 does (OV-07 spec §13 OQ-08).
2. **Series.** Run `units_by_day(db, F, D)` (OV-07 spec §7.1 step 3: every status, one unit per item line, purchase timestamp below the day after `D`). `F` is OV-07's `first_order_day(db)`. The same series feeds every figure in the `GET` and in the agent run (BR111).
3. **Enough sales (BR113).** The units in the 56 days ending on `D` must be at least 20. If they are not, `GET` returns `enough_sales: false`, `estimate: null`, `expected: []` with `recorded` filled, and `POST` raises `TooFewSales`. With no orders at all, it is the same case.
4. **Standard estimate.** `forecast.estimate("recent_average", series, D)`, with its range and accuracy (§7.2–§7.4).
5. **Breakdowns (agent only).** These run as two fixed queries, with every value bound with `?`, over the 56 days ending on `D`. By category, they join `olist_products` (with names through OV-07's `category_ref`); by state, `olist_customers.customer_state`. The query fragment is one of two fixed texts, chosen by the enum-checked input, and never built from input.
6. **Unreadable data (BR128).** `sqlite3.Error` or `ValueError` (a non-ISO stored date, as OV-07 spec §13 OQ-13) raises `ExpectedDemandUnavailable`, for both endpoints.

### 7.2 Methods (BR112, BR121; intent OQ-05; §13 OQ-04, OQ-05)

Each method estimates the 28 days after an origin day `o` (`D`, or a test date), using only the 56 days ending on `o`:

| Code | Label | Daily estimate for day `t` |
|---|---|---|
| `recent_average` (standard) | "Recent average" | `average × factor(weekday(t))`. `average` is the mean daily units over the 56 days. `factor(w)` is 7 × the share of those 56 days' units that fell on weekday `w` (all 1 when the 56 days hold no units). |
| `recent_average_no_spikes` | "Recent average, ignoring unusual days" | As `recent_average`, with each unusual day's units replaced by its usual level before the average and the factors are worked out. |
| `recent_trend` | "Recent trend" | A least-squares line through the 8 weekly totals (week 1 to 8), extended to weeks 9–12 and floored at 0. Each future week's total is spread over its days by `factor`. |
| `repeat_last_28_days` | "Repeat the last 28 days" | The units of the day 28 days earlier. |

1. **Unusual day.** A day in the 56 whose units differ from its usual level by more than 50% of that level and by at least 10 units. Its usual level is the median of the 8 same weekdays in the 56 days. On the current data the unusual days are 7, 15 and 16 May 2018.
2. **Total.** The sum of the 28 unrounded daily estimates, rounded half up to a whole unit.
3. **Range.** `low = floor(total × r10)`, `high = ceil(total × r90)`, where `r10` and `r90` are from §7.4.
4. **Daily display.** The daily estimates are rounded by the largest remainder so that they sum exactly to `total` (BR117). Ties go to the earlier day.

### 7.3 Test dates (BR115; intent OQ-05, OQ-08)

The test dates are `D − 28`, `D − 35`, `D − 42` and so on, weekly and going back. Each one's 28 following days end on or before `D`. The series stops at the first date that does not have at least 1 unit on each of the 56 days ending on it (continuous sales). The dates are then put oldest first. On the current data there are 66 test dates, from 4 March 2017 to 2 June 2018.

They are split in two. The **choosing** half is the oldest `floor(n / 2)` dates, used by `test_method` and the BR123 comparison. The **reporting** half is the rest, used for every accuracy figure shown and for the range.

With fewer than 4 test dates, `accuracy` is `null` and the range is `low = high = total`. The UI then shows "There is not enough history to test this estimate." in place of the accuracy sentence (§13 OQ-06).

### 7.4 Accuracy and range (BR114, BR115; intent OQ-07)

For a method and a set of test dates, each date gives `e` (the estimated 28-day total) and `a` (the actual one, from the same series; `a > 0` by continuity).

- `average_error_percent` is the mean of `|e − a| / a × 100` over the dates, rounded to one decimal.
- `r10` and `r90` are the 10th and 90th percentiles of `a / e` over the **reporting** dates, by the nearest-rank method. With `e = 0`, the ratio is left out.
- `ranges_held` is the number of reporting dates with `floor(e × r10) ≤ a ≤ ceil(e × r90)`, and `tests` is the number of reporting dates. The range is calibrated on the dates it is reported on, so "about 8 in 10" holds by construction: 27 of 33 on the current data (§12; §13 OQ-06).
- `uncertain` is `average_error_percent ≥ 20` (intent OQ-06).

On the current data (agent's prototype, 2026-12-30), with choosing and then reporting error:

| Method | Choosing error | Reporting error |
|---|---|---|
| recent average | 13.4% | 16.0% |
| ignoring unusual days | 13.3% | 15.1% |
| recent trend | 15.9% | 33.2% |
| repeat the last 28 days | 11.3% | 21.0% |

### 7.5 The agent (BR119–BR127, BR129–BR131)

`run_demand_agent(db, as_of=DATA_DATE, client=None)` in `outlook/agent.py`:

1. **Baseline.** Steps 2–4 of §7.1. With too few sales, the run raises `TooFewSales` before any AI call. Then compute the standard method's choosing error.
2. **Lookup 1.** `get_demand_history`, made by the server and given to the AI with the system prompt.
3. **Loop (BR120, BR130).** `call_model` binds the four tools (strict) and the §6.5 response schema to `llm.chat_model(...)` and makes one call. `run_lookup` answers each call and counts every one:
   - an unknown name gets the error `{"error": "There is no such lookup."}`;
   - a missing, extra or not-allowed input gets `{"error": "This input is not allowed."}` and is not run (AC-131);
   - a repeat returns the same figures;
   - a `test_method` call records the method as tested.

   Before each model call and each lookup, the graph checks three limits: a 9th lookup would be needed, 9 calls have been made, or 30 s have passed. Any of them ends the run with `no_estimate`.
4. **Check (BR123, BR124, BR126).** In this order:
   1. The method must be one of the four codes, must be in the tested set, and its choosing error must be no higher than the standard method's (equal is allowed; §13 OQ-11). A failure gives `no_better_estimate`.
   2. Every `{key}` in the explanation and every `figures` entry must be a figure of a lookup made in this run with a non-null value. A failure gives `no_estimate`.
   3. After the `{key}` placeholders are removed, the explanation must contain no digit. A failure gives `no_estimate`.
   4. The explanation, lower-cased, must contain none of these cause words (§13 OQ-07): "because", "due to", "caused", "cause", "driven by", "as a result", "thanks to", "owing to", "led to", "result of", "reason". A failure gives `no_estimate`.
5. **Result.** For the chosen method, the server runs `forecast.estimate` at `D` with its reporting accuracy and range (§7.2–§7.4). It fills `explanation_text`, and `checks` from the lookups made, worded "Recent demand", "Unusual days", "Change by category", "Change by customer state" and "Tested: {method label}". Nothing is written anywhere (BR127).

| Intent rule | Enforced in | Order of checks | Failure → error code |
|---|---|---|---|
| BR128 | `service.daily_units_to`, `change_breakdown` | first | `EXPECTED_DEMAND_UNAVAILABLE` |
| BR113 | `service`, `router` | 2 | `TOO_FEW_SALES` (`POST` only); `GET` returns `enough_sales: false` |
| BR120, BR130 | `agent` loop | 3 | — (`status: no_estimate`) |
| BR123 | `agent.check` | 4.1 | — (`status: no_better_estimate`) |
| BR124, BR126 | `agent.check` | 4.2–4.4 | — (`status: no_estimate`) |
| BR129 | `agent`, `router` | any model call | `DEMAND_AGENT_UNAVAILABLE` |

## 8. Error handling

| Code | HTTP/type | Message (from intent §11) | Raised where | Side effects on failure |
|---|---|---|---|---|
| `EXPECTED_DEMAND_UNAVAILABLE` | 503 `{"detail": {"code", "message"}}` | "Expected demand is not available right now" | `service` (`sqlite3.Error`, `ValueError`), both endpoints | None |
| `TOO_FEW_SALES` | 422 | "There are too few sales to estimate demand." | `POST` with fewer than 20 units in the 8 weeks | None; no AI call |
| `DEMAND_AGENT_UNAVAILABLE` | 503 | "The demand agent is not available right now" | `agent` (any model call, no key) | None; nothing kept |

`fetchOutlook` maps every failure to `unavailable`. `runDemandAgent` maps 422 `TOO_FEW_SALES` to `too_few` and every other failure, a wrong-shape body included, to `unavailable`. An abort is rethrown. Components act on the kind only (constitution.md §3.3).

## 9. Security, privacy and permissions

| Concern | Design |
|---|---|
| Authorization | None, by decision: there is no sign-in, and the section and the agent are visible to anyone who can reach the application (constitution.md §3.5.2; intent §9). |
| Input sanitisation | No user input. The AI's tool inputs are checked against fixed enums before use, and only the matching fixed query text runs. Every value is bound with `?`. The explanation is rendered by React as text, never as HTML. |
| Data exposure | Returned: daily and total units, dates, category display names and state codes (aggregates only). Nothing record-level is returned. |
| Data sent outside | Exactly the §6.6 list (intent OQ-02). |
| Secrets | `OPENAI_API_KEY` only, through `app/core/llm.py`; never logged or returned. |
| Server-side enforcement vs UI hints | Enforced on the server: too few sales (422), the limits, every output check, and all figures. Hiding the agent control when `enough_sales` is false is a UI hint only. |

## 10. Non-functional considerations

| Area | Requirement or approach |
|---|---|
| Performance | `GET` under 1 s warm on the current data: one daily query (indexed, as OV-07's about 210 ms over 56 days; here about 665 days) and the arithmetic of 66 tests × 1 method. The agent runs within 30 s by its limits. Breakdowns are as OV-07's category query (about 0.5 s). |
| Accessibility | The two series differ by line style and direct text labels, not only by colour (BR116). Days are focusable with arrow keys, and there is a polite live region and a table view (BR117). Messages are `role="status"`. |
| Compatibility / backward compatibility | Additions only. OV-07's files are used, never edited (intent O8). The overview's other sections, their tests, and every endpoint stay unchanged. `GET` never imports the agent module, so the overview works with no key (AC-127, AC-134). |
| Observability | The agent's log line (§6.5). No log on `GET` beyond the existing error handling. |

## 11. Alternatives considered

| Option | Pros | Cons | Decision |
|---|---|---|---|
| Agent that chooses checks and methods, within limits and checks | Matches the issue and the product owner's choice (intent OQ-03); the checks it makes can be shown | Less predictable and costs AI calls | Chosen |
| Fixed workflow: test all four methods, pick the lowest choosing error, no AI for the choice | Predictable, free, and gives the same estimate the checks allow | Not what the product owner chose; no explanation of what changed | Rejected (recorded as constitution.md §3.4.8 asks) |
| Range and choice on the same test dates | More tests for each figure | The chosen method looks better than it is (intent OQ-05) | Rejected |
| Range from the choosing half, reported on the reporting half | Honest out-of-sample coverage | On the current data the growth in 2017 makes that range miss: 11 of 33 for the standard method | Rejected (§12; §13 OQ-06) |
| Put the code in OV-07's `demand/` module | One area for demand | It edits files of a story still in delivery, and mixes AI into a non-AI module | Rejected (§13 OQ-01) |

## 12. Design risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The range is calibrated on the dates it reports, so "8 in 10" is true by construction and says little about July | High | Medium | The accuracy sentence states the count it rests on; the actual July total (6,192) is checked by a person (intent §13 case 9). §13 OQ-06 records it for the technical lead. |
| The cause-word check misses a cause phrased another way, or rejects a harmless sentence | Medium | Low | The prompt rule, the word list and the quality review (intent OQ-13). A rejected explanation shows "No agent estimate could be made", the safer side. |
| The AI nearly always picks the standard method | Medium | Low | Allowed (§13 OQ-11). The explanation and checks are still useful. |
| OV-07 changes `units_by_day` or `category_ref` before release | Low | Medium | Linked at OV-07 spec v0.11. OV-07's tests and this story's tests both run, and a change brings this spec back (intent OQ-10). |
| 665 days of arithmetic per `GET` grow slow | Low | Low | Pure Python on about 700 values; timed by the plan. |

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
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-30 | v0.1 |
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-30 | v0.6 |

On approval the human sets status: `spec-approved`.

---

# Part C — Tracking

## 13. Open questions and decisions

Columns follow constitution.md §5. The owner is the technical lead unless stated.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | Where does the code live: in OV-07's `demand/` area, or a new area? | §4; OV-07 is still in delivery, and constitution.md §4.8 protects stories once merged. | non-blocking: a folder choice, easy to move | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: a new area, `app/modules/outlook/` and `src/features/outlook/`, with routes under `/api/demand/outlook` as the issue names them. OV-07's files are imported, never edited. The AI is in its own module, as DR-07 keeps it out of `risks/` (2026-12-30). Relied on by: §4, §7. |
| OQ-02 | Should OV-08 reuse OV-07's `units_by_day`, `first_order_day` and `category_ref`, which are not yet in `develop`? | One measure of demand (OV-07 BR97) against building before OV-07 is merged (intent OQ-10). | non-blocking: the plan decides the branch | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: yes, imported unchanged (OV-07 spec v0.11 §7.1–§7.2), so there is one definition of a unit. The plan builds on a branch that contains OV-07: from `develop` once OV-07 is merged, or from OV-07's branch until then (2026-12-30). Relied on by: §4, §7.1. |
| OQ-03 | The issue's technical notes ask for a custom chat model wrapping `chat_completion`, with `langchain-core` only and no `langchain-openai`. DR-07, which the issue describes as a plain loop, already runs on LangGraph with `llm.chat_model` (LangChain's `ChatOpenAI` on the shared client). Which one? | §4, §6.5; one way to call the model; no new code in `llm.py`. | non-blocking: both use only installed libraries and go through `llm.py` | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: reuse `llm.chat_model` exactly as DR-07 uses it (same timeouts, tracing off, Chat Completions only). No change to `llm.py` and no new dependency (intent OQ-04). A custom chat model would duplicate it (2026-12-30). Relied on by: §4, §6.5. |
| OQ-04 | How exactly are the four methods worked out? | §7.2; the estimate and the agent's choices. | non-blocking: within intent BR121 | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: as §7.2, each using only the 56 days before its origin. The standard method uses the 56-day mean, not 28, so that it differs from "repeat the last 28 days" in total as well as shape (2026-12-30). Relied on by: §7.2, §7.4. |
| OQ-05 | What is an "unusual day"? | `get_unusual_days`, `recent_average_no_spikes`. | non-blocking: a threshold that can be tuned | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: more than 50% and at least 10 units away from the median of the same weekday in the 56 days (§7.2). On the current data: 7, 15 and 16 May 2018 (2026-12-30). Relied on by: §6.5, §7.2. |
| OQ-06 | Which test dates set the range, and what if there are too few tests? A range calibrated on the choosing dates was tried and held only 11 of 33 newer totals, because sales grew fast in 2017. | BR114, BR115; how honest "8 in 10" is (§12). | non-blocking: intent BR114 is met either way; the wording states the count | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: the range is calibrated on the reporting dates and reported on the same dates (27 of 33 on the current data). The average error is out of sample, since the method was chosen on the other half. With fewer than 4 test dates, there is no accuracy and `low = high = total`, with "There is not enough history to test this estimate." (wording from intent §9, "Little early history"; for the product owner to confirm before Gate 4) (2026-12-30). Relied on by: §7.3, §7.4, §6.2. |
| OQ-07 | How is "does not claim a cause" checked? | BR126, AC-126. | non-blocking: the quality review (intent OQ-13) checks it too | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: a prompt rule plus the server's word list in §7.5 step 4.4. A match gives `no_estimate`, the safer side (intent OQ-14) (2026-12-30). Relied on by: §7.5. |
| OQ-08 | How does the explanation refer to figures? | BR124, AC-124. | non-blocking: same principle as DR-07's no-digit rule | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: as `{key}` placeholders that the server replaces with the figure's display value. There may be no other digit (a date counts, so dates go by key too). The explanation is 1–600 characters, with at most 12 keys (2026-12-30). Relied on by: §6.1, §6.5, §7.5. |
| OQ-09 | What does `POST` do when there are too few sales? | BR113; server-side enforcement. | non-blocking: the UI never offers it then | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: 422 `TOO_FEW_SALES` before any AI call (2026-12-30). Relied on by: §6.1, §8. |
| OQ-10 | How are the two lines told apart, and how are daily estimates rounded? | BR116, BR117. | non-blocking: display only | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: recorded as a solid line, estimate as a dashed line in a second colour, a divider after `D`, and direct labels. Daily estimates are rounded by the largest remainder so the table adds up to the total (2026-12-30). Relied on by: §6.2, §7.2. |
| OQ-11 | What if the agent chooses the standard method itself? | BR123 ("no higher"). | non-blocking: allowed by the rule's wording | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: allowed. Its estimate equals the standard one and is shown with the explanation (2026-12-30). Relied on by: §7.5. |
| OQ-12 | Which category name goes to the AI: the stored Portuguese name or the English one? | §6.6 data sent; the explanation's wording. | non-blocking: both are names, approved by intent OQ-02 | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: OV-07's display name (`category_ref`: English where translated, else the stored name, else "Uncategorised") (2026-12-30). Relied on by: §6.5, §6.6. |
| OQ-13 | Where does the "Expected demand" section go on the overview? §4 and §6.2 (and intent §8 step 1, OQ-11) put it after OV-07's demand trends and before the at-risk card. OV-07's merged test `AC-104` (`apps/web/tests/demand.test.tsx:438-439`) requires the demand section to be exactly second-to-last, directly before the at-risk card, and OV-13's test (`apps/web/tests/risk-summary.test.tsx:252`) requires the at-risk card to be last. With the approved placement the full web suite gives `Tests 1 failed \| 288 passed (289)`: OV-07's `AC-104`. No position after the demand trends passes both. **Option A:** place the section after Delivery performance and before Demand trends; then every completed story's test passes (trial on 2026-12-30: the only failure was OV-08's own placement test, which would be rewritten). This changes this spec's §4 and §6.2 and intent §8 step 1. **Option B:** keep the approved placement; OV-07's test must then allow a section between, which edits a merged story's file, so a person must reopen OV-07 (constitution.md §4.8.3). | §6.2 UI contract; protection of completed stories OV-07 and OV-13. | blocking: changes either a completed story's file or this spec's contract and the intent's main flow (constitution.md §5.3) | Agent / 2026-12-30 (plan T8) | Technical lead (with the product owner for intent §8) | answered | Devika (2026-12-30, `/supply-chain 8 OQ-13: option A`): option A, after Delivery performance and before Demand trends. Intent §8 step 1 changed first (intent OQ-18, back at Gate 1). After Gate 1, this spec's §4 (`OverviewPage.tsx` row) and §6.2 (`ExpectedDemand` and `OverviewPage` rows) change to match, for Gate 2. Until then the spec stays `on-hold` (agent rule 3) and `OverviewPage.tsx` keeps the approved order. |

## 14. References

| Reference | Used for |
|---|---|
| constitution.md (v0.5) | Stack, AI rules (§3.4), completed stories (§4.8), open questions (§5) |
| CLAUDE.md | Router wiring, data layout, existing endpoints |
| docs/architecture.md | Read-only request flow |
| docs/domain.md | Order items, products, customers |
| tasks/work/OV-08/intent.md v0.3 | Requirements |
| tasks/work/OV-07/spec.md v0.11; `apps/api/app/modules/demand/service.py` | `units_by_day`, `first_order_day`, `category_ref`; the line chart |
| tasks/work/OV-04/DR-07/spec.md v0.10; `apps/api/app/modules/investigations/agent.py` | The agent pattern, limits, tracing off, fallback |
| `apps/api/app/core/llm.py` | `chat_model`, `get_llm_client` |
| `apps/api/app/modules/risks/service.py` | `DATA_DATE` |
| `data/olist.db` (read-only, 2026-12-30) | The figures in §6.1, §7.2–§7.4 |

## 15. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-30 | 0.1 | → draft → spec-review | Agent | Created from intent OV-08 v0.3 (Gate 1 approved by Devika, 2026-12-30, v0.2). New area `outlook` with two endpoints, a pure forecast module, a LangGraph agent with four lookups and server-side checks, and a new overview section. No new dependency or datastore, and nothing is written. The aggregates sent to OpenAI are listed in §6.6 for Gate 2 (intent OQ-02). Figures from a read-only prototype on `data/olist.db`. 12 questions, all `assumed` and non-blocking; none open. Ready for Gate 2. |
| 2026-12-30 | 0.2 | spec-review → spec-approved | Agent | Approval recorded from the user's instruction (`/supply-chain 8 approve spec`, confirmed "yes"; skill §2.1): Gate 2 "Approved", Devika, 2026-12-30, v0.1; spec_approver set to Devika; checklist ticked. OQ-01 to OQ-12 recorded as answered (assumptions accepted at Gate 2). The §6.6 list of data sent to OpenAI is approved with this spec (constitution.md §3.4.3). |
| 2026-12-30 | 0.3 | spec-approved → in-delivery | Agent | Plan created at `tasks/work/OV-08/plan.md` (v0.1, `plan-review`) and linked. No change to Parts A–B. |
| 2026-12-30 | 0.4 | in-delivery → on-hold | Agent | Plan T8 found that the approved overview placement (§4, §6.2) fails OV-07's merged test `AC-104`. §13 OQ-13 raised as `open` and blocking (constitution.md §5.3, §5.5), with two options and a recommendation. No change to Parts A–B. |
| 2026-12-30 | 0.5 | on-hold (no change) | Agent | OQ-13 answered by Devika: option A (`/supply-chain 8 OQ-13: option A`; constitution.md §5.7). The answer changes the intent's main flow, so the intent went back to `intent-review` (intent OQ-18) and this spec stays `on-hold` (agent rule 3) until Gate 1. Then §4 and §6.2 are updated and the spec goes to Gate 2. No change to Parts A–B yet. |
| 2026-12-30 | 0.6 | on-hold → spec-review | Agent | Updated to intent v0.6 (Gate 1 re-approved by Devika, 2026-12-30, v0.5; intent OQ-18). Changed: §1 source version; §3 last sentence; §4 `OverviewPage.tsx` row; §6.2 `ExpectedDemand` and `OverviewPage` rows: the section now goes after Delivery performance and before Demand trends (§13 OQ-13, option A). No other contract changes. Ready for Gate 2. |
| 2026-12-30 | 0.7 | spec-review → spec-approved | Agent | Approval recorded from the user's instruction (`/supply-chain 8 approve spec`, confirmed "yes"; skill §2.1): Gate 2 "Approved", Devika, 2026-12-30, v0.6 (the placement change, §13 OQ-13). Checklist already ticked; spec_approver Devika. No `assumed` questions. |
| 2026-12-30 | 0.8 | spec-approved → in-delivery | Agent | Gate 2 checked: Approved, Devika, 2026-12-30, v0.6; no `open` blocking question. The plan was updated to match (v0.6, T8 marked to repeat) and sent to Gate 3. No change to Parts A–B. |
