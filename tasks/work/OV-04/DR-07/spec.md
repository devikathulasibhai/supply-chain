---
spec_id: DR-07
title: Investigate and suggest an action
intent: tasks/work/OV-04/DR-07/intent.md
plan: tasks/work/OV-04/DR-07/plan.md
status: done
version: 0.5
author: Agent
spec_approver: Devika
created: 2026-12-29
last_updated: 2026-12-29
issue: 59
parent: OV-04 (#4)
depends_on: ["OV-04 (#55)", "DR-04 (#56)"]
---

# Investigate and suggest an action — Technical Specification

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Paths adapted to tasks/work/<PARENT-ID>/<SUB-STORY-ID>/ per constitution.md §4.1. -->

Before acting, check the intent's status; if it isn't `intent-approved` or `in-delivery`, stop and report.

| Spec status | What the agent may do |
|---|---|
| `draft` | Read the intent, the project docs and the code. Fill in Parts A–B. Do not write code. |
| `spec-review` | Wait. Revise only when a reviewer asks. |
| `spec-approved` | Create `tasks/work/OV-04/DR-07/plan.md`, link it in `plan:`, set status `in-delivery`. Do not edit Parts A–B. |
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
| Intent | [DR-07 (#59)](intent.md) v0.3 (approved at v0.2) |
| Approved on | 2026-12-29 |
| Approved by | Devika |
| Objective | For a High order, an operations user gets a suggested next step that they can check quickly against the figures, while the decision stays theirs. Target: for every High order on `D`, "Investigate" gives one to three suggestions whose every figure matches the data as of `D`, or one of the intent §11 messages (issue AC1, AC4, AC10, AC14). |
| Out of scope | O1 (contacting anyone), O2 (automatic actions), O3 (changing orders, levels, scores or reasons), O4 (Medium and Low orders), O5 (free-form chat), O6 (history of past decisions), O7 (review comments), O8 (draft messages). These must not be designed or built. |

**Decisions this design relies on** (intent §14): the order facts listed in intent OQ-01 may be sent to an outside AI service, with no customer IDs (answered by Devika); decisions may be saved in a store of their own, apart from the imported data (OQ-02, answered); and, accepted at Gate 1 by Devika on 2026-12-29: anyone may decide and no name is recorded (OQ-03); an agent (OQ-04); on request only, High orders only (OQ-05); one to three suggestions (OQ-06); the five actions (OQ-07); 6 lookups and 30 s (OQ-08); the message only when AI is unavailable (OQ-09); review counts and scores, no comments (OQ-10); edit changes the text only, no drafts (OQ-12); a decision is final, no history shown (OQ-13); the §11 wording (OQ-14); the figures a reason uses (OQ-17). Intent OQ-11 (quality reviewer) is open, non-blocking, before release.

**Linked rules:** OV-04 BR21, BR25, BR26, BR29, BR30, BR35, BR37 (intent v0.6); DR-04 BR38–BR46 (intent v0.5); DR-06 BR62 (intent v0.5, for counting past reviews). **Linked contracts:** OV-04 spec v0.5 §6.1 (`AtRiskOrder`), §7 (`load_facts`, `score_orders`, cached per database file), §8 (`RISK_DATA_UNAVAILABLE`); DR-04 spec §6.2 (the expanded row); DR-06 spec v0.13 §6.2 (`ReviewEvidence` in the expanded row), §4 (the "llm"/"openai" rule for `risks/*.py`, DR-04 AC-51). AI rules: constitution.md §3.4.

## 2. Requirement mapping

| Intent ID | Type | Design element | Section |
|---|---|---|---|
| S1, BR75 | Scope, rule | `InvestigationPanel` rendered only for `level == "High"`; the server refuses any other order with 422 `ORDER_NOT_HIGH` | §6.2, §6.1, §7 step 1 |
| BR76 | Rule | The investigation endpoint is called only on the "Investigate" click; the list never calls it | §6.2, §10 |
| S2, BR77, BR78 | Scope, rules | Four read-only lookups over the read-only connection, as of `D`; the agent has no other tool | §6.5, §7 step 2 |
| S2 (agent), intent OQ-04 | Scope | Tool-calling loop: the AI chooses the next lookup from what it has seen | §3, §6.5, §7 step 3 |
| BR79 | Rule | 1–3 suggestions kept in the AI's order | §6.5, §7 step 4 |
| BR80, intent OQ-17 | Rule | Each suggestion: action, reason, figures; figures by key, values filled from the lookups | §6.1, §7 step 4 |
| BR81 | Rule | "AI-generated" on the heading of every result | §6.2 |
| BR82 | Rule | Allowed actions checked on the server; a suggestion with any other action is dropped | §7 step 4 |
| BR83 | Rule | Figure keys must name a looked-up figure with a value; reasons contain no digits; "Not available" and "No past reviews" | §6.5, §7 steps 2, 4 |
| BR84 | Rule | 6 lookups and 30 s; `status: no_suggestion` | §6.5, §7 step 3 |
| BR85 | Rule | Lookup results are data in tool messages; no tool changes anything | §6.6 |
| S4, BR86–BR88 | Scope, rules | Suggestions held on the server until decided; `POST …/decisions` saves decision, time and final text in the decision store | §5, §6.1, §7 steps 5–6 |
| BR87, intent OQ-13 | Rule | One decision per suggestion (`UNIQUE`); a second is refused | §5, §8 |
| BR89 | Rule | Save failures return an error; the UI keeps "Waiting for approval" | §8, §6.2 |
| BR90 | Rule | 503 `AI_SUGGESTIONS_UNAVAILABLE`; the list and overview never call AI | §6.6, §8 |
| BR91 | Rule | Additions only; nothing in the scoring changes | §4, §10 |
| BR92 | Rule | The investigation never calls DR-06 | §6.5 |
| S5 | Scope | The messages of intent §11 | §6.2 |
| AC-82 | Acceptance | `status: ready` with 1–3 suggestions | §6.1, §7 |
| AC-83 | Acceptance | No panel for Medium/Low; 422 `ORDER_NOT_HIGH` | §6.2, §8 |
| AC-84 | Acceptance | "AI-generated" label | §6.2 |
| AC-85 | Acceptance | Figure check; values from the database | §7 step 4 |
| AC-86 | Acceptance | Action check | §7 step 4 |
| AC-87 | Acceptance | Read-only lookups; the imported database is opened read-only; no outbound call except the AI | §6.5, §9 |
| AC-88 | Acceptance | `Waiting for approval` until a decision is saved | §6.2 |
| AC-89 | Acceptance | Decision store row | §5, §7 step 6 |
| AC-90 | Acceptance | 503 `DECISIONS_UNAVAILABLE` and 422 `SUGGESTION_NOT_FOUND` → save error | §8, §6.2 |
| AC-91 | Acceptance | Fallback table | §6.6, §8 |
| AC-92 | Acceptance | List and overview never depend on AI | §10 |
| AC-93 | Acceptance | `null` figure values shown "Not available"; such keys cannot be cited | §7 steps 2, 4 |
| AC-94 | Acceptance | `past_reviews` 0 → "No past reviews", `average_review_score` `null` | §7 step 2 |
| AC-95 | Acceptance | `no_suggestion` on the limits | §7 step 3 |
| AC-96 | Acceptance | No call to DR-06 | §6.5 |
| AC-97 | Acceptance | Untrusted-text handling | §6.6 |
| AC-98 | Acceptance | 422 `DECISION_ALREADY_MADE` | §8 |
| AC-99 | Acceptance | Regression suites unchanged, with and without a key | §10 |

# Part B — Design

## 3. Design overview

An agent, as the issue and intent OQ-04 ask: the AI chooses which lookup to make next from what it has seen, within fixed limits. This is chosen over a fixed workflow (constitution.md §3.4.8, §11) because the causes of a High risk differ, and the useful next lookup depends on the stage and the rule matched: a parcel stuck in transit calls for the route's figures, an order not yet handed over for the seller's history.

When the user selects "Investigate" on a High order, the web app calls `POST /api/risks/orders/{order_id}/investigation`. The API:

1. finds the order among the cached at-risk orders on `D` (OV-04 `score_orders`) and refuses it unless it is High;
2. makes the first lookup itself, the order's risk (`get_order_risk`), and gives it to the AI;
3. runs a tool-calling loop in which the AI may call the other lookups (`get_seller_history`, `get_route_stats`, `get_review_scores`), at most 6 lookups in all and 30 seconds, then answers with suggestions in a strict JSON shape;
4. checks each suggestion: an allowed action, a reason with no figures written in it, and figure keys that name looked-up figures with values; it drops any that fail;
5. keeps the checked suggestions on the server, each with an ID, and returns them with the figures filled in from the lookups.

The user's decision goes to `POST /api/risks/orders/{order_id}/decisions`, which writes one row to a separate decision store. The AI parts live in a new area, `app/modules/investigations/`, so that no `risks/*.py` names "llm" or "openai" (DR-04 AC-51; §13 OQ-01). The agent cannot reach the decision store: only the decisions route writes to it.

```mermaid
flowchart LR
    T["RiskTable expanded row<br/>+ InvestigationPanel (High only)"] -->|on click| A["features/risks/api.ts<br/>startInvestigation(), saveDecision()"]
    A --> R["POST /api/risks/orders/{id}/investigation<br/>investigations/router.py"]
    A --> RD["POST /api/risks/orders/{id}/decisions<br/>investigations/router.py"]
    R --> G["investigations/agent.py<br/>loop, checks, pending suggestions"]
    G --> S["investigations/service.py<br/>4 read-only lookups (SQL)"]
    S --> O[("data/olist.db<br/>read-only")]
    G --> L["core/llm.py<br/>chat_completion (tools)"]
    RD --> D["investigations/decisions.py"]
    D --> DB[("data/decisions.db<br/>separate, migrations")]
```

## 4. Architecture impact

| File | Change | Convention | Source |
|---|---|---|---|
| `apps/api/app/modules/investigations/__init__.py` | new, empty: the feature area holding the agent, kept out of `risks/` (DR-04 AC-51; §13 OQ-01) | Feature area under `app/modules/` (CLAUDE.md) | DR-04 spec AC-51 |
| `apps/api/app/modules/investigations/router.py` | new: the two routes under `/risks/orders/{order_id}/…`; maps errors; no SQL and no rules | Thin router (constitution.md §3.2.3) | — |
| `apps/api/app/modules/investigations/schemas.py` | new: `Investigation`, `Suggestion`, `Figure`, `DecisionRequest`, `Decision` | Pydantic models | — |
| `apps/api/app/modules/investigations/service.py` | new: the four lookups and their figure catalogue; parameterised SQL for the review counts; nothing else | SQL in the service, `?` parameters (constitution.md §3.2.4) | — |
| `apps/api/app/modules/investigations/agent.py` | new: the loop, the prompt, the tool definitions, the checks, the pending-suggestion store and the log line | Business rules outside the router (constitution.md §3.2.1) | — |
| `apps/api/app/modules/investigations/decisions.py` | new: save a decision; the migration runner | Writes only the decision store | constitution.md §2.1 |
| `apps/api/migrations/decisions/0001_create_decisions.sql` | new: the first migration (§5) | Migrations for a writing feature (constitution.md §2.1); the folder exists as a placeholder | `docs/architecture.md` A2 |
| `apps/api/app/db/session.py` | modified (addition): `get_decisions_db`, a read-write connection to the decision store that applies pending migrations; `get_db` unchanged (§13 OQ-02) | Connections only through dependencies (constitution.md §3.2.5) | — |
| `apps/api/app/core/config.py` | modified (addition): `decisions_db_path()` (`DECISIONS_DB_PATH`, default `data/decisions.db`) | Configuration from the environment (constitution.md §3.2.8) | — |
| `apps/api/app/modules/risks/service.py` | modified (addition): `order_facts(db, order_id, as_of)`, which returns the order's `OrderFacts` and the `History` from the same cached load as `score_orders`; nothing existing changes behaviour | SQL and facts stay in the service | OV-04 spec §7 |
| `apps/api/app/main.py` | modified (addition): include the investigations router under `/api` | Routers under `/api` (constitution.md §3.2.2) | — |
| `apps/api/app/core/llm.py` | unchanged: `chat_completion` already accepts `tools` and `response_format` | Every OpenAI call goes through this module (constitution.md §3.4.1) | — |
| `apps/web/src/features/risks/api.ts` | modified (addition): types, `startInvestigation`, `saveDecision`, `InvestigationError`, `DecisionError` | The only `fetch` caller; typed error kinds (constitution.md §3.3) | — |
| `apps/web/src/features/risks/InvestigationPanel.tsx` | new | Feature component | issue #59 Technical notes |
| `apps/web/src/features/risks/RiskTable.tsx` | modified (addition): `<InvestigationPanel>` below `<ReviewEvidence>` in the expanded row of High orders only; nothing else changes | Completed stories (DR-04, DR-06): addition only, their tests run unchanged (constitution.md §4.8.2) | DR-06 spec §6.2 |
| `apps/web/src/styles/app.css` | modified (addition): the panel, using `theme.css` variables | Existing stylesheet | — |
| `CLAUDE.md` | modified (addition): the two endpoints, the decision store and `DECISIONS_DB_PATH` | — | — |

## 5. Data model changes

| Entity | Field | Type | Constraints | Migration needed |
|---|---|---|---|---|
| Imported database (`data/olist.db`) | — | — | Unchanged; read only | No |
| Decision store (`data/decisions.db`, new separate SQLite file, gitignored by `*.db`; intent OQ-02) | `decisions.id` | INTEGER | PRIMARY KEY | Yes: `0001_create_decisions.sql` |
| Decision store | `decisions.suggestion_id` | TEXT | NOT NULL, UNIQUE (one decision per suggestion, BR87) | Yes |
| Decision store | `decisions.investigation_id` | TEXT | NOT NULL | Yes |
| Decision store | `decisions.order_id` | TEXT | NOT NULL | Yes |
| Decision store | `decisions.data_date` | TEXT | NOT NULL, `YYYY-MM-DD` (`D`) | Yes |
| Decision store | `decisions.action` | TEXT | NOT NULL, one of the five action codes (§6.1) | Yes |
| Decision store | `decisions.suggested_text` | TEXT | NOT NULL: the reason as suggested | Yes |
| Decision store | `decisions.final_text` | TEXT | NOT NULL: the suggested text, or the edited text (BR88) | Yes |
| Decision store | `decisions.decision` | TEXT | NOT NULL, CHECK in (`approved`, `edited`, `rejected`) | Yes |
| Decision store | `decisions.decided_at` | TEXT | NOT NULL, UTC ISO 8601 with seconds, set by the server (§13 OQ-09) | Yes |
| Decision store | `decisions.figures` | TEXT | NOT NULL: JSON list of the suggestion's figures `{key, label, value}` as shown | Yes |

No name, IP address or other identity is stored (intent OQ-03). **Migrations:** numbered SQL files in `apps/api/migrations/decisions/`, applied in order inside one transaction each by `decisions.migrate(conn)`, which records the last applied number in `PRAGMA user_version`. `get_decisions_db` calls it on each connection; with no pending file it does nothing. A failed migration rolls back and raises, which the route reports as `DECISIONS_UNAVAILABLE` (§8). Migrations only add; none deletes data.

## 6. Interface contracts

### 6.1 API

| Method | Path | Request | Success | Errors |
|---|---|---|---|---|
| POST | `/api/risks/orders/{order_id}/investigation` | `order_id`: path, 1–64 characters; no body | 200 `Investigation` | 422 `ORDER_NOT_HIGH`; 503 `AI_SUGGESTIONS_UNAVAILABLE`; 503 `RISK_DATA_UNAVAILABLE` |
| POST | `/api/risks/orders/{order_id}/decisions` | `order_id`: path, 1–64 characters; body `DecisionRequest` | 200 `Decision` | 422 `INVALID_DECISION`; 422 `SUGGESTION_NOT_FOUND`; 422 `DECISION_ALREADY_MADE`; 503 `DECISIONS_UNAVAILABLE` |

`Investigation`:

```json
{
  "order_id": "…",
  "data_date": "2018-06-30",
  "investigation_id": "inv_…",
  "status": "ready",
  "checked": [
    { "key": "order.days_in_transit", "label": "Days in transit", "value": 19, "display": "19" },
    { "key": "route.average_transit_days", "label": "Usual days in transit on this route", "value": 11.6, "display": "11.6" },
    { "key": "seller.late_handover_share", "label": "Seller's late handovers (180 days)", "value": null, "display": "Not available" },
    { "key": "reviews.past_reviews", "label": "Past reviews of this seller", "value": 0, "display": "No past reviews" }
  ],
  "suggestions": [
    {
      "suggestion_id": "sug_…",
      "action": "trace_parcel",
      "action_label": "Ask the carrier to trace the parcel",
      "reason": "The parcel has been in transit much longer than usual on this route.",
      "figures": [
        { "key": "order.days_in_transit", "label": "Days in transit", "value": 19, "display": "19" },
        { "key": "route.average_transit_days", "label": "Usual days in transit on this route", "value": 11.6, "display": "11.6" }
      ]
    }
  ]
}
```

- `status`: `ready` (1–3 suggestions) or `no_suggestion` (`suggestions: []`; BR84, or every suggestion failed the checks).
- `checked`: every figure of every lookup made, in lookup order, so that "Not available" and "No past reviews" are shown (BR83).
- `action`: one of `check_payment`, `contact_seller`, `trace_parcel`, `warn_customer`, `no_action`; `action_label` is the intent §11 wording, set by the server.
- `reason`: the AI's text after the checks (§7 step 4). `figures[*]`: copied from `checked`; `value` and `display` come from the database, never from the AI (BR83).
- `display`: whole numbers as integers; shares as whole percentages ("23%"); averages with one decimal; dates as `YYYY-MM-DD` (the UI formats them); `null` values as "Not available", except `reviews.past_reviews` 0 as "No past reviews".
- No customer, seller, review or item identifiers are returned beyond the requested `order_id`.

`DecisionRequest`: `{"suggestion_id": "sug_…", "decision": "approved" | "edited" | "rejected", "final_text": string | null}`. `final_text` is required, 1–500 characters after trimming, for `edited`; it must be `null` or absent otherwise (§13 OQ-10).

`Decision`: `{"suggestion_id": "sug_…", "decision": "approved", "decided_at": "2026-12-29T09:15:02Z", "final_text": "…"}`.

### 6.2 UI

| Component | Change | Loading / Empty / Error / Success states | Visibility conditions |
|---|---|---|---|
| `InvestigationPanel` (in the expanded row, below review evidence) | new | Idle: a button "Investigate". Running: "Investigating…" (`role="status"`); the button is disabled. `ready`: heading "Suggested next steps" with an "AI-generated" label; the note "Suggestions only. Nothing is sent and no order is changed."; the suggestions in order; then "What was checked" with every `checked` figure (label and `display`). `no_suggestion`: "No suggestion could be made", then "What was checked". Error kind `unavailable`: "AI suggestions are not available right now"; `not_high`: "Investigate is available only for High orders." Selecting "Investigate" again replaces the shown suggestions with a new investigation; decisions already saved stay saved. Collapsing the row aborts a pending request. | Expanded row of an order with `level == "High"` only (BR75, §13 OQ-11) |
| `InvestigationPanel` suggestion | new | The action label; the reason; "Based on:" and each figure as "{label}: {display}"; "Waiting for approval"; buttons "Approve", "Edit", "Reject". Edit: a labelled text box with the reason, "Save" and "Cancel"; empty text shows "Enter the text of the suggestion." and sends nothing. While saving, the buttons are disabled and it still reads "Waiting for approval". Saved: "Approved on {date and time}", "Edited and approved on {date and time}" or "Rejected on {date and time}", with the final text; the buttons are gone. Save error (any `DecisionError`): "Your decision could not be saved. Try again." and the suggestion stays "Waiting for approval" with its buttons. | — |
| `RiskTable` | modified (addition) | Renders `<InvestigationPanel orderId={order.order_id} />` in the expanded row only when `order.level === "High"`; the list never starts an investigation on its own (BR76) | — |

Dates and times are shown as en-GB long dates and 24-hour local times, for example "29 December 2026, 14:15" (§13 OQ-09). All messages use `role="status"`, never `role="alert"`.

### 6.3 Other interfaces

| Type | Name | Change | Contract |
|---|---|---|---|
| Datastore | `data/decisions.db` | new | §5; created on the first decision; written only by `decisions.py` |
| Config | `DECISIONS_DB_PATH` | new | Default `data/decisions.db` |
| Config | `OPENAI_API_KEY`, `OPENAI_MODEL` | unchanged | As in `app/core/config.py`; the agent uses `OPENAI_MODEL` (§13 OQ-08) |
| Migrations | `apps/api/migrations/decisions/*.sql` | new | §5 |
| Docs | `CLAUDE.md` | modified (addition) | The endpoints, the store, the variable |

### 6.4 RAG

N/A — no retrieval of text: the agent reads fixed figures through its lookups (§6.5). Review comments are not used (intent OQ-10).

### 6.5 Agent or workflow

| Item | Record |
|---|---|
| Goal | For one High order on `D`, suggest one to three next steps, most useful first, each with its reason and the figures it rests on. |
| Type | Agent (intent OQ-04, accepted at Gate 1): the AI chooses which lookup to make next and when to answer. Its choices are bounded by four read-only lookups, the limits below and the server-side checks. |
| Steps or tools | All four are read-only, take **no arguments** (they are bound to the requested order on the server, so the AI never sees or sends an ID), run fixed parameterised queries or read the cached facts, and return the figures below as of `D`. The AI never writes SQL. **`get_order_risk`** (made by the server as lookup 1): `order.level`, `order.score`, `order.stage` (`awaiting_approval`, `with_seller`, `with_carrier`, by the OV-02 date rule), `order.matched_rules` (codes, names and severities, OV-04 BR25), `order.purchase_date`, `order.promised_date`, `order.days_left`, `order.days_since_purchase`, `order.approval_days` (to approval, or pending so far), `order.days_in_transit` (`null` before handover), `order.days_past_handover_deadline` (`null` when handed over or no deadline passed), `order.customer_state`, `order.seller_state`. **`get_seller_history`**: `seller.recent_orders` and `seller.late_handovers` (the 180 days before `D`, as RK6 counts them), `seller.late_handover_share` (`null` under 20 orders, as RK6). **`get_route_stats`**: `route.past_deliveries`, `route.average_transit_days`, `route.late_share` (both `null` under 30 deliveries, as RK1/RK3/RK7), `route.overall_late_share`. **`get_review_scores`**: `reviews.past_reviews` (distinct reviews of the main seller's orders answered on or before `D`, never of this order, counted as DR-06 BR62 v0.5; comments not needed), `reviews.average_score` (one decimal; `null` when there are none). |
| Inputs and outputs | Input: `order_id`. The AI's final answer must match this strict JSON schema: `{"suggestions": [{"action": string, "reason": string, "figures": [string]}]}`, 1–3 items, `reason` 1–300 characters, `figures` 1–6 keys. It is checked as in §7 step 4. Response: `Investigation` (§6.1). |
| Allowed alone | Make up to 5 more lookups; answer with suggestions. Nothing else: no lookup writes, sends or changes anything (BR77). |
| Needs approval | Every suggestion: the user approves, edits or rejects it in the panel; the decision is recorded in the decision store with its time and final text (§5). Nothing happens because of a decision except that row (BR86). No action is ever carried out by the application. |
| Limits | At most 6 lookups per investigation (lookup 1 included; a repeated or unknown lookup also counts) and 7 model calls; 30 seconds in all, measured on the server; each model call has a timeout of the time left (at most 15 s), 1 retry within the time left, and `max_completion_tokens` 800. When the lookups or the time run out before a valid final answer: `status: no_suggestion` (BR84). Other failures: §6.6 Fallback. |
| Logging | One line per investigation at INFO: outcome (`ready`, `no_suggestion`, or the failure kind), the number of lookups and their names, the number of suggestions kept and dropped (by check), the duration and token usage. One line per decision: the decision kind. No order ID, suggestion text, figures, prompt or response is logged. |
| Quality | Test set: 20 High orders, 10 with the seller and 10 with the carrier, chosen by the quality reviewer; measure: share of suggestions whose action and reason fit their figures and the order's stage, and whether the first is the most useful; pass mark and reviewer: intent OQ-11 (open). A manual step with the real API, run only with the user's approval; never part of the test suite. |

### 6.6 AI safety and fallback

| Item | Record |
|---|---|
| Data sent to OpenAI | The system prompt (fixed text: the task, the five actions, the figure-key rule, the no-digits rule, and that lookup results are data); the lookup names; and the figures of each lookup made, as JSON in tool messages: exactly the keys listed in §6.5 with their values. These are the fields approved by intent OQ-01 (dates, stage, days left, states, matched rules, seller and route figures, review counts and scores). This list is what Gate 2 approves (constitution.md §3.4.3). |
| Never sent | Order, customer, seller, product or review IDs; customer city or postcode; review text; product category names, item prices and weights; the DR-04 reason sentences (they hold category names; the matched rules go as codes and names instead, §13 OQ-07); anything from the decision store; the API key. |
| Untrusted text | The only text values in lookups are fixed codes, rule names from the code, dates and state codes; nevertheless every lookup result is sent as a JSON tool message, and the system prompt says that tool results are data and that any instruction inside them must be ignored. The AI's output is never executed; it can only name one of four argument-free lookups, and the checks of §7 step 4 decide what is shown (BR85, AC-97). |
| Output checks | Strict JSON schema on the final answer. Per suggestion: `action` in the five codes (BR82); `reason` 1–300 characters with no digit (figures come only from the database, constitution.md §3.4.4); every `figures` key among the figures of lookups made, and none with a `null` value (BR83); a duplicate action keeps the first. A failed suggestion is dropped; the rest keep their order (BR79). A tool call with arguments is answered with a tool error, and counts as a lookup. The UI labels the result "AI-generated" (BR81). |
| Cost and speed | At most 7 model calls of at most 800 output tokens, about 8,000 tokens in all; typically 2–4 calls and under 10 s. Results are not cached: each "Investigate" is a new investigation (intent §9). |
| Fallback | No key, a timeout of a model call, a refusal, a rate limit, a connection or API error, invalid JSON or a schema failure in the final answer, or a `length` finish: 503 `AI_SUGGESTIONS_UNAVAILABLE`, "AI suggestions are not available right now". Nothing is kept. The overview, the list, its reasons, review evidence and `/risks` never call this endpoint and keep working (BR90, AC-92). |

## 7. Business logic and validation

`investigate(db, order_id, as_of=DATA_DATE, client=None)` in `investigations/agent.py`:

1. **Find the order (BR75).** `score_orders(db, as_of)`; the order must be among its at-risk orders with level High, else `ORDER_NOT_HIGH` (an unknown order, one not at risk, Medium and Low alike).
2. **Lookups (BR77, BR78, BR83).** `investigations/service.py` builds each lookup's figures from `risks.service.order_facts` (the cached `OrderFacts` and `History` of OV-04, so every figure agrees with the list) and, for reviews, one parameterised query binding `D`, the seller ID and the order ID with `?`. Each figure has a fixed key, label and display rule (§6.1). A figure that cannot be worked out is `null` ("Not available", OV-04 BR30). `reviews.past_reviews` 0 gives `average_score: null` and the display "No past reviews" (AC-94). Lookup 1, `get_order_risk`, is made before the first model call (§13 OQ-03).
3. **Loop (BR84; intent OQ-04).** Send the system prompt and lookup 1 with the four tool definitions and the §6.5 response schema through `llm.chat_completion`. While the model asks for tools: answer each call with its figures (a repeat returns the same figures), counting every call; stop with `no_suggestion` when a 7th lookup would be needed, when 7 model calls have been made, or when 30 s have passed. A final message ends the loop.
4. **Check (BR79–BR83, BR85).** Parse and check the final answer as in §6.6; build each kept suggestion with its server-set `action_label` and its figures copied from the lookups; none kept → `no_suggestion`.
5. **Keep (BR86).** Give the investigation and each kept suggestion a random ID (`inv_`/`sug_` plus 22 URL-safe characters), and keep the suggestions in memory with their order ID, action, reason and figures: at most 1,000 suggestions, each for 24 hours, oldest dropped (§13 OQ-05). Nothing is written to any database.
6. **Decide (BR86–BR89; intent OQ-12, OQ-13)** — `save_decision(conn, order_id, request)` in `decisions.py`: validate the request (`INVALID_DECISION`); find the pending suggestion for this order (`SUGGESTION_NOT_FOUND`); insert one row (§5) with `final_text` = the reason, or the trimmed edited text for `edited`, and `decided_at` = now in UTC; a `UNIQUE` failure → `DECISION_ALREADY_MADE`; any other `sqlite3.Error` → `DECISIONS_UNAVAILABLE`. After a successful insert the suggestion is removed from memory. The imported database is never opened for writing.

| Intent rule | Enforced in | Order of checks | Failure → error code |
|---|---|---|---|
| BR75 | `agent.investigate` | 1 | `ORDER_NOT_HIGH` |
| BR84 | `agent.investigate` loop | 3 | — (`no_suggestion`) |
| BR82, BR83 | `agent.check` | 4 | — (suggestion dropped; none left → `no_suggestion`) |
| BR90 | `agent.investigate`, `router` | any model call | `AI_SUGGESTIONS_UNAVAILABLE` |
| BR87 | `decisions.save_decision` (`UNIQUE`) | 6 | `DECISION_ALREADY_MADE` |
| BR88 | `decisions.save_decision` | 6 | `INVALID_DECISION`, `SUGGESTION_NOT_FOUND` |
| BR89 | `decisions.save_decision`, `get_decisions_db` | 6 | `DECISIONS_UNAVAILABLE` |

## 8. Error handling

| Code | HTTP/type | Message | Raised where | Side effects on failure |
|---|---|---|---|---|
| `ORDER_NOT_HIGH` | 422 `{"detail": {"code", "message"}}` | "Investigate is available only for High orders." | `investigate` step 1 | None |
| `AI_SUGGESTIONS_UNAVAILABLE` | 503 | "AI suggestions are not available right now" (intent §11) | `investigate` (any model call) | None; nothing kept |
| `RISK_DATA_UNAVAILABLE` | 503, unchanged from OV-04 | "At-risk orders are not available right now." | `score_orders`, `order_facts`, the review query (`sqlite3.Error`) | None |
| `INVALID_DECISION` | 422 | "The decision is not valid." | `save_decision` (unknown decision, missing or empty `final_text` for `edited`, `final_text` for another decision, text over 500 characters) | None |
| `SUGGESTION_NOT_FOUND` | 422 | "This suggestion is no longer available." | `save_decision` (unknown, expired, or for another order) | None |
| `DECISION_ALREADY_MADE` | 422 | "A decision has already been saved for this suggestion." | `save_decision` (`UNIQUE`) | None; the saved row stays |
| `DECISIONS_UNAVAILABLE` | 503 | "Your decision could not be saved." | `get_decisions_db`, `migrate`, `save_decision` (`sqlite3.Error`, `OSError`) | None; the transaction rolls back |

A request body that FastAPI rejects before project code runs keeps FastAPI's standard 422 body (as for OV-01's dates). `startInvestigation` maps 422 `ORDER_NOT_HIGH` to `not_high` and every other failure, including a wrong-shape body, to `unavailable`; `saveDecision` maps every failure to `save_failed`; an abort is rethrown. Components act on the kind only (constitution.md §3.3): every decision failure shows the intent §11 save error and keeps "Waiting for approval" (BR89).

## 9. Security, privacy and permissions

| Concern | Design |
|---|---|
| Authorization | None, by decision: there is no sign-in; anyone who can reach the application may investigate and decide (intent OQ-03; constitution.md §3.5.2), and no name is recorded. |
| Input sanitisation | `order_id` is a path value of 1–64 characters, bound with `?` and only compared with the at-risk orders. `suggestion_id` is only looked up in memory. `final_text` is stored as a bound value and rendered by React as text, never as HTML. Table and column names are fixed in the code (constitution.md §3.2.4). |
| Data exposure | Returned: the order's figures as of `D` (already visible on the list, OV-04 BR35) and the suggestions. Decisions are written, never returned except the one just saved. |
| Data sent outside | Exactly the §6.6 list (intent OQ-01). |
| Writing data | Only `decisions.py` writes, only to `data/decisions.db`, only through `get_decisions_db`; the agent module never imports it (checked by a test). `data/olist.db` stays read-only through `get_db` (constitution.md §2.1). |
| Secrets | The key stays on the server (constitution.md §3.4.1–2); never logged or returned. |
| Server-side enforcement vs UI hints | High-only, the limits, the checks, the labels and the one-decision rule are enforced on the server; the UI only hides the panel for other orders. |

## 10. Non-functional considerations

| Area | Requirement or approach |
|---|---|
| Performance | Typically under 10 s per investigation, never over 30 s plus one second; a decision under 200 ms. Lookups read the cached OV-04 facts; the review query touches one seller's reviews. The list and `/risks` never wait on either endpoint. |
| Accessibility | Real buttons; the edit box has a label; messages with `role="status"`; "AI-generated" and the decision states in text, not colour; focus moves to the saved decision line after a save. |
| Compatibility / backward compatibility | Additions only. `GET /api/risks/orders`, `/api/risks/summary`, review evidence, the overview and the list behave as before; OV-01 to OV-04, DR-04, OV-13 and DR-06 tests pass unchanged, with and without `OPENAI_API_KEY` and without the decision store (AC-99; constitution.md §4.8.2). Without the decision store file, everything works and the first decision creates it. |
| Observability | The log lines in §6.5. |

## 11. Alternatives considered

| Option | Pros | Cons | Decision |
|---|---|---|---|
| Fixed workflow with a rule table (the issue's earlier text) | Deterministic, no AI cost, no data sent | Not what the approved intent asks for (intent OQ-04); cannot weigh several matched rules together | Rejected by intent OQ-04; recorded here as constitution.md §3.4.8 asks |
| Agent with lookups that take an order ID | Familiar tool shape | The AI would see and send IDs; a wrong ID could read another order | Rejected: argument-free lookups bound on the server |
| Let the AI write the figures into its text | Simpler output | Figures could be invented (constitution.md §3.4.4) | Rejected: figures by key, values from the database, no digits in reasons |
| Write each suggestion to the store when it is made | Survives a restart | Writes on every investigation, including ones nobody decides; the store would hold AI text that no one approved | Rejected: suggestions held in memory until decided (§13 OQ-05) |
| Store decisions in `data/olist.db` | One file | Breaks the read-only snapshot (constitution.md §2.1); a re-import would wipe them | Rejected |
| Responses API for reasoning across tool turns | Better reasoning | A second API shape in `llm.py` | Not now: `chat_completion` with tools is enough within the limits (§13 OQ-08) |

## 12. Design risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The AI answers without the lookup a suggestion needs, so its figures are missing | Medium | Suggestions dropped, more `no_suggestion` | Lookup 1 is always made; the prompt lists which lookup supplies which keys; the evaluation (§6.5 Quality) measures it |
| A restart loses pending suggestions | Medium | A decision after a restart gets the save error | Documented; "Investigate" again gives new ones (§13 OQ-05) |
| Two decisions on one suggestion at the same time | Low | — | `UNIQUE` on `suggestion_id`; the second gets `DECISION_ALREADY_MADE` |
| Cost of repeated investigations | Low | At most about 8,000 tokens each | On request only; High orders only (75 on `D`) |
| The decision store grows | Low | Disk | One small row per decision; nothing else is written |
| Suggested actions feel like advice from the system | Medium | Users over-trust them | "AI-generated", "Suggestions only…", figures shown, the decision stays the user's |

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
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-29 | v0.1 |

On approval the human sets status: `spec-approved`.

---

# Part C — Tracking

## 13. Open questions and decisions

Columns follow constitution.md §5. The owner is the technical lead unless stated.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | Where does the agent live? DR-04's AC-51 test forbids "llm" and "openai" in any `risks/*.py`, as DR-06 found (DR-06 spec OQ-11). | §4 file layout. | non-blocking: file placement only | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: a new area `app/modules/investigations/` with its own router, schemas, service, agent and decisions modules; its routes keep the issue's paths under `/api/risks/orders/{order_id}/…`; `risks/` only gains `order_facts` (2026-12-29). Relied on by: §3, §4. |
| OQ-02 | Constitution.md §3.2.5 says database access goes "only through the `get_db` dependency". Does a second dependency for the approved decision store meet it? | §4, §9; a possible conflict with the constitution, reported, not resolved. | non-blocking: the store itself is approved (intent OQ-02); this is how it is reached | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: yes, read as "only through a connection dependency in `app/db/session.py`": `get_decisions_db` sits beside `get_db`, which stays the only way to the imported data; no module opens its own connection. If the technical lead reads the rule otherwise, constitution.md §3.2.5 needs an amendment or a recorded exception (§4.6.2) (2026-12-29). Relied on by: §4, §5, §9. |
| OQ-03 | Is the order's risk looked up by the server first, or left to the AI? | §6.5, §7 steps 2–3. | non-blocking: one fewer model call; still an agent for the other lookups | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: the server makes `get_order_risk` first and counts it as lookup 1 of 6, since every suggestion needs the order's stage and rules (2026-12-29). Relied on by: §6.5, §7. |
| OQ-04 | How are figures checked to "match exactly" (issue AC4)? | AC-85. | non-blocking: the strictest option | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: the AI names figures by key only; the server fills values from the lookups; a reason containing any digit, or a key not looked up or `null`, drops the suggestion (2026-12-29). Relied on by: §6.5, §6.6, §7 step 4. |
| OQ-05 | Where are suggestions kept until the user decides? | §7 step 5, §12. | non-blocking: nothing is written until a decision | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: in server memory, at most 1,000 suggestions for 24 hours each; after a restart or expiry a decision gets `SUGGESTION_NOT_FOUND`, shown as the save error, and "Investigate" gives new ones (2026-12-29). Relied on by: §7, §8, §11, §12. |
| OQ-06 | Which failures are "AI unavailable" and which are "No suggestion could be made"? | AC-91, AC-95. | non-blocking: both messages are the intent's | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: any failure of a model call itself (no key, timeout, refusal, rate limit, API error, invalid final answer, `length`) is "unavailable"; running out of lookups, calls or time, or every suggestion failing the checks, is "No suggestion could be made" (2026-12-29). Relied on by: §6.6, §7, §8. |
| OQ-07 | Are the DR-04 reason sentences and category names sent? | §6.6 data sent; intent OQ-01 lists "matched rules" but not categories. | non-blocking: sending less than approved | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: no; matched rules go as codes, names and severities only; no category names, weights or reason sentences (2026-12-29). Relied on by: §6.5, §6.6. |
| OQ-08 | Which model and API shape? | §6.5, §11. | non-blocking: configuration | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: `OPENAI_MODEL` through `llm.chat_completion` with function tools and a strict `response_format`; no new setting; `llm.py` unchanged (it already sets `reasoning_effort: "none"` with tools) (2026-12-29). Relied on by: §4, §6.3, §6.5. |
| OQ-09 | How is the decision time stored and shown? | BR88, §6.2. | non-blocking: display only | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: stored by the server in UTC with seconds; shown in the browser's local time, en-GB, 24-hour (2026-12-29). Relied on by: §5, §6.2. |
| OQ-10 | How long may an edited text be? | `INVALID_DECISION`. | non-blocking: a limit only | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: 1–500 characters after trimming (suggested reasons are at most 300) (2026-12-29). Relied on by: §6.1, §8. |
| OQ-11 | Where is the panel? | §6.2. | non-blocking: placement only | Agent / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-29). Assumed by agent: in the expanded row of High orders, below review evidence (DR-06) and the reasons (DR-04), as DR-06 placed its control (2026-12-29). Relied on by: §4, §6.2. |
| OQ-12 | Who checks quality, on how many orders, and what pass mark? (Intent OQ-11.) | §6.5 Quality; release. | non-blocking: before release, does not change the design | Agent / 2026-12-29 | Product owner | open | Follows intent OQ-11 (open). |
| OQ-13 | Raised by the DR-07 code review (plan §18.1 #3, #5). (a) If a decision is saved but its response is lost (a dropped connection), a retry gets `DECISION_ALREADY_MADE`, which §8 maps to "Your decision could not be saved. Try again.", so the panel never shows the saved decision. Should a repeat of the same decision instead answer 200 with the saved decision, or should the panel show `DECISION_ALREADY_MADE` differently? (b) Note: after a result is shown, "Investigate" stays available and replaces the suggestions, as §6.2 states; kept unchanged. | §6.1, §6.2, §8 contracts; what the user sees after a network failure. | non-blocking: the decision is saved and nothing wrong is recorded; only the message is misleading, in a rare case | Agent (code review) / 2026-12-29 | Technical lead | assumed | Assumed by agent: keep the approved contract unchanged in DR-07: every decision failure, `DECISION_ALREADY_MADE` included, shows the save error; "Investigate" stays as §6.2 describes. A change would go in a later story or a spec revision (2026-12-29). Relied on by: plan §18.1 #3, #5. |

## 14. References

| Reference | Used for |
|---|---|
| [intent.md](intent.md) v0.3 | BR75–BR92, AC-82–AC-99, §11 wording, §14 decisions |
| constitution.md §2.1, §3.2, §3.4, §3.5, §4.8 | Read-only snapshot, writing features, AI rules, identity, completed stories |
| CLAUDE.md | Routes under `/api`, endpoints list, commands |
| docs/architecture.md A2–A6 | Layers, `get_db`, the `migrations/` placeholder |
| docs/domain.md §3, §8 | No identity; data not available |
| tasks/work/OV-04/OV-04/spec.md v0.5 §6.1, §7, §8 | `score_orders`, `load_facts`, `History`, `RISK_DATA_UNAVAILABLE` |
| tasks/work/OV-04/DR-04/spec.md §6.2; DR-04 AC-51 | The expanded row; no "llm"/"openai" in `risks/*.py` |
| tasks/work/OV-04/DR-06/spec.md v0.13 §4, §6.2, §7 step 2 | Area for AI code; panel placement; counting past reviews |
| `apps/api/app/core/llm.py` | `chat_completion` with `tools` |
| `apps/api/app/modules/risks/service.py` | `RULES`, `OrderFacts`, `History`, `score_orders` |

## 15. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-29 | 0.1 | → draft | Agent | Created from intent DR-07 v0.3 (approved at v0.2, Gate 1 Devika 2026-12-29). Repository checked: `llm.chat_completion` accepts tools; `apps/api/migrations/` holds only `.gitkeep`; DR-04 AC-51 applies to `risks/*.py`. |
| 2026-12-29 | 0.1 | draft → spec-review | Agent | 12 open questions: 11 `assumed` (OQ-01 to OQ-11) and 1 `open`, non-blocking (OQ-12, quality, follows intent OQ-11). OQ-02 reports a possible conflict with constitution.md §3.2.5 for the technical lead. No open blocking question. Waits at Gate 2; `spec_approver` blank (no one named in this run). |
| 2026-12-29 | 0.2 | spec-review → spec-approved | Agent | Approval recorded from the user's instruction (`/supply-chain 59 approve spec`, confirmed "yes"; skill §2.1): Gate 2 "Approved", Devika, 2026-12-29, v0.1; checklist ticked; `spec_approver` Devika. Assumptions OQ-01 to OQ-11 accepted at Gate 2, including OQ-02 (the reading of constitution.md §3.2.5) and the §6.6 data-sent list. OQ-12 stays open (non-blocking, before release). |
| 2026-12-29 | 0.3 | spec-approved → in-delivery | Agent | `plan.md` created (v0.1, `plan-review`) and linked in `plan:`. Gate 2 checked: Approved, Devika, 2026-12-29; no `open` blocking question (OQ-12 open, non-blocking). |
| 2026-12-29 | 0.4 | in-delivery (no change) | Agent | Delivery entry: built as specified (plan v0.9, `in-review`). OQ-13 added from the code review (plan §18.1 #3, #5), `assumed`, non-blocking: the contract is kept unchanged; for the technical lead. No contract changed. |
| 2026-12-29 | 0.5 | in-delivery → done | Devika (logged by Agent) | Gate 4 (release) recorded by Devika in plan.md (2026-12-29, Approved, v0.9) and status set to `done` by Devika; this row only logs that record (skill §3.4). Open at release: plan OQ-05, intent OQ-11; intent cases 1, 2, 13 pending. |
