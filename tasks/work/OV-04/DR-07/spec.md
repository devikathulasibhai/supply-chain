---
spec_id: DR-07
title: Investigate and suggest an action
intent: tasks/work/OV-04/DR-07/intent.md
plan: tasks/work/OV-04/DR-07/plan.md
status: in-delivery
version: 0.15
author: Agent
spec_approver: Devika
created: 2026-12-29
last_updated: 2026-12-30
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
| S6, BR93 (v0.10) | Scope, rule | Fifth argument-free lookup `get_delivery_complaints`: the seller's past screened low-score comments, ranked by a vector search in Weaviate Cloud, at most 5 within a fixed distance | §3, §5.1, §6.4, §6.5, §7 step 3a |
| BR94 (v0.10) | Rule | The only figure is `complaints.found` (0–5); comments go to the AI as data, never into `checked` or `figures`; the digit check on reasons still applies | §6.1, §6.5, §7 step 4 |
| BR95 (v0.10) | Rule | Comments sent inside the JSON tool message; the prompt's "tool results are data" rule covers them | §6.6 |
| BR96, intent OQ-23 (v0.10) | Rule | Search not configured, unreachable, slow or failing → `complaints.found: null` ("Not available"), no comments; never a 503 | §6.6, §7 step 3a, §8 |
| AC-100 | Acceptance | Candidate reviews from the local SQL of DR-06 (seller, `D`, never the order); at most 5 kept | §7 step 3a |
| AC-101 | Acceptance | Count only; no comment in the response | §6.1, §7 step 4 |
| AC-102 | Acceptance | Fallback of the lookup | §6.6, §8 |
| AC-103 | Acceptance | Untrusted-text handling for comments | §6.6 |

# Part B — Design

## 3. Design overview

An agent, as the issue and intent OQ-04 ask: the AI chooses which lookup to make next from what it has seen, within fixed limits. This is chosen over a fixed workflow (constitution.md §3.4.8, §11) because the causes of a High risk differ, and the useful next lookup depends on the stage and the rule matched: a parcel stuck in transit calls for the route's figures, an order not yet handed over for the seller's history.

When the user selects "Investigate" on a High order, the web app calls `POST /api/risks/orders/{order_id}/investigation`. The API:

1. finds the order among the cached at-risk orders on `D` (OV-04 `score_orders`) and refuses it unless it is High;
2. makes the first lookup itself, the order's risk (`get_order_risk`), and gives it to the AI;
3. runs a tool-calling loop, built as a LangGraph `StateGraph` over a LangChain chat model (v0.6, §13 OQ-14), in which the AI may call the other lookups (`get_seller_history`, `get_route_stats`, `get_review_scores` and, from v0.10, `get_delivery_complaints`), at most 6 lookups in all and 30 seconds, then answers with suggestions in a strict JSON shape;
4. checks each suggestion: an allowed action, a reason with no figures written in it, and figure keys that name looked-up figures with values; it drops any that fail;
5. keeps the checked suggestions on the server, each with an ID, and returns them with the figures filled in from the lookups.

**v0.10, `get_delivery_complaints`:** the server takes the seller's past reviews from the local database exactly as DR-06 does (answered on or before `D`, never of this order), keeps the screened comments of those with a score of 1–3, and asks a Weaviate Cloud collection which of them are closest to a fixed description of delivery problems. Weaviate holds only the review ID, score, answer date, screened comment and its vector, built once by a command (§6.3); vectors come from `llm.create_embeddings`, so the OpenAI key never reaches Weaviate. At most 5 comments within a fixed distance are kept; their count is the one figure, and their text goes to the AI as data. When Weaviate is not set up or fails, the lookup answers "Not available" and the investigation goes on (BR96).

The user's decision goes to `POST /api/risks/orders/{order_id}/decisions`, which writes one row to a separate decision store. The AI parts live in a new area, `app/modules/investigations/`, so that no `risks/*.py` names "llm" or "openai" (DR-04 AC-51; §13 OQ-01). The agent cannot reach the decision store: only the decisions route writes to it.

```mermaid
flowchart LR
    T["RiskTable expanded row<br/>+ InvestigationPanel (High only)"] -->|on click| A["features/risks/api.ts<br/>startInvestigation(), saveDecision()"]
    A --> R["POST /api/risks/orders/{id}/investigation<br/>investigations/router.py"]
    A --> RD["POST /api/risks/orders/{id}/decisions<br/>investigations/router.py"]
    R --> G["investigations/agent.py<br/>LangGraph graph, checks, pending suggestions"]
    G --> S["investigations/service.py<br/>4 read-only lookups (SQL)"]
    S --> O[("data/olist.db<br/>read-only")]
    G --> L["core/llm.py<br/>chat_model() → LangChain ChatOpenAI<br/>on get_llm_client()"]
    G --> C["investigations/complaints.py<br/>(v0.10) candidates from SQL,<br/>search in Weaviate"]
    C --> O
    C --> W[("Weaviate Cloud<br/>DeliveryComplaintReviews")]
    C --> L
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
| `apps/api/app/modules/investigations/agent.py` | new: the prompt, the tool definitions, the checks, the pending-suggestion store and the log line; **v0.6:** the loop is a LangGraph `StateGraph` (§7 step 3) instead of a hand-written loop; the checks, limits, prompt, tools and response schema are unchanged | Business rules outside the router (constitution.md §3.2.1) | §13 OQ-14, OQ-18 |
| `apps/api/app/modules/investigations/decisions.py` | new: save a decision; the migration runner | Writes only the decision store | constitution.md §2.1 |
| `apps/api/migrations/decisions/0001_create_decisions.sql` | new: the first migration (§5) | Migrations for a writing feature (constitution.md §2.1); the folder exists as a placeholder | `docs/architecture.md` A2 |
| `apps/api/app/db/session.py` | modified (addition): `get_decisions_db`, a read-write connection to the decision store that applies pending migrations; `get_db` unchanged (§13 OQ-02) | Connections only through dependencies (constitution.md §3.2.5) | — |
| `apps/api/app/core/config.py` | modified (addition): `decisions_db_path()` (`DECISIONS_DB_PATH`, default `data/decisions.db`) | Configuration from the environment (constitution.md §3.2.8) | — |
| `apps/api/app/modules/risks/service.py` | modified (addition): `order_facts(db, order_id, as_of)`, which returns the order's `OrderFacts` and the `History` from the same cached load as `score_orders`; nothing existing changes behaviour | SQL and facts stay in the service | OV-04 spec §7 |
| `apps/api/app/main.py` | modified (addition): include the investigations router under `/api` | Routers under `/api` (constitution.md §3.2.2) | — |
| `apps/api/app/core/llm.py` | **v0.6:** modified (addition): `chat_model(*, timeout, max_retries, max_completion_tokens, client=None)` returns a LangChain `ChatOpenAI` built on `get_llm_client()` (or the given client), using `OPENAI_MODEL`; it raises `LLMNotConfiguredError` with no key. Existing functions unchanged | Every OpenAI call goes through this module (constitution.md §3.4.1; §13 OQ-15) | — |
| `apps/api/pyproject.toml` | **v0.6:** modified (addition): runtime dependencies `langgraph>=1.3,<2`, `langchain-core>=1.9,<2`, `langchain-openai>=1.8,<2` (§13 OQ-14, OQ-17); `openai` unchanged | A new runtime dependency is approved here (constitution.md §3.1.2) | — |
| `apps/web/src/features/risks/api.ts` | modified (addition): types, `startInvestigation`, `saveDecision`, `InvestigationError`, `DecisionError` | The only `fetch` caller; typed error kinds (constitution.md §3.3) | — |
| `apps/web/src/features/risks/InvestigationPanel.tsx` | new | Feature component | issue #59 Technical notes |
| `apps/web/src/features/risks/RiskTable.tsx` | modified (addition): `<InvestigationPanel>` below `<ReviewEvidence>` in the expanded row of High orders only; nothing else changes | Completed stories (DR-04, DR-06): addition only, their tests run unchanged (constitution.md §4.8.2) | DR-06 spec §6.2 |
| `apps/web/src/styles/app.css` | modified (addition): the panel, using `theme.css` variables | Existing stylesheet | — |
| `CLAUDE.md` | modified (addition): the two endpoints, the decision store and `DECISIONS_DB_PATH`; **v0.6:** that the agent runs on LangGraph and LangChain, with tracing off | — | — |
| `apps/api/app/modules/investigations/complaints.py` | **v0.10:** new: `delivery_complaints(db, subject, *, deadline)` (candidates from SQL, the query vector, one Weaviate search, the result) and a small HTTP client for the Weaviate REST and GraphQL API (§13 OQ-21) | External calls kept in the feature area; SQL stays in `service.py` | §13 OQ-21, OQ-22 |
| `apps/api/app/modules/investigations/complaints_index.py` | **v0.10:** new: the build command `python -m app.modules.investigations.complaints_index` (§6.3) | Like DR-06's `reviews/index.py` | §13 OQ-25 |
| `apps/api/app/modules/investigations/service.py` | **v0.10:** modified (addition): the fifth lookup's catalogue entry and `complaint_candidates(db, subject)`, which reuses `risks.service.review_candidates` (seller list only) and keeps scores 1–3; the four lookups unchanged | SQL in the service | DR-06 spec v0.13 §7 step 2 |
| `apps/api/app/modules/investigations/agent.py` | **v0.10:** modified (addition): the fifth tool, its line in the prompt, and its comments in the tool message; limits, checks and response schema unchanged | — | — |
| `apps/api/app/core/config.py` | **v0.10:** modified (addition): `weaviate_url()`, `weaviate_api_key()`, `weaviate_collection()` (default `DeliveryComplaintReviews`) | Configuration from the environment | — |
| `apps/api/pyproject.toml` | **v0.10:** modified (addition): `httpx>=0.29,<1` as a runtime dependency (it is already the dev dependency the tests use; §13 OQ-21, answered (a)); no Weaviate package | A new runtime dependency is approved here (constitution.md §3.1.2) | §13 OQ-21 |
| `CLAUDE.md` (v0.10) | modified (addition): the Weaviate lookup, the three settings and the build command | — | — |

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

**v0.10, Weaviate Cloud collection** (external datastore, intent OQ-20; created by the build command, never by a request):

| Entity | Field | Type | Constraints | Migration needed |
|---|---|---|---|---|
| `DeliveryComplaintReviews` (Weaviate Cloud; name from `WEAVIATE_COLLECTION`) | object ID | UUID | UUID v5 of the review ID, so a rebuild gives the same IDs | No: the build command recreates the collection |
| `DeliveryComplaintReviews` | `review_id` | text, `field` tokenisation | the Olist review ID, 32 hexadecimal characters | No |
| `DeliveryComplaintReviews` | `score` | int | 1–5 | No |
| `DeliveryComplaintReviews` | `answered_on` | text `YYYY-MM-DD` | on or before `D` | No |
| `DeliveryComplaintReviews` | `comment` | text | screened with DR-06's `screen()` (BR73); reviews it rejects are not stored | No |
| `DeliveryComplaintReviews` | vector | 256 floats | `llm.create_embeddings`, `OPENAI_EMBEDDING_MODEL`; no vectorizer in Weaviate; cosine distance | No |

No seller ID, order ID, customer ID or product data is stored in Weaviate (fewer fields than intent OQ-20 allows; §13 OQ-22).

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
- **v0.10:** when `get_delivery_complaints` is made, `checked` gains `{ "key": "complaints.found", "label": "Past reviews about delivery problems", "value": 2, "display": "2" }`; `value` `null` shows "Not available"; 0 for a seller with no usable past comments shows "No past reviews" (BR96). No comment text is ever returned (BR94).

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
| Dependencies | `langgraph`, `langchain-core`, `langchain-openai` (and what they pull in, including `langsmith`) | new (v0.6) | §4 `pyproject.toml`; installed into the API environment |
| Tracing | LangSmith / LangChain tracing | off, always (v0.6) | Each run is wrapped in `langsmith.tracing_context(enabled=False)` and passes no callbacks, so nothing is traced even when `LANGSMITH_TRACING` or `LANGCHAIN_TRACING_V2` is set in the environment (§6.6; §13 OQ-16) |
| External datastore (v0.10) | Weaviate Cloud collection `DeliveryComplaintReviews` | new | §5; reached only by `investigations/complaints.py` and the build command |
| Config (v0.10) | `WEAVIATE_URL`, `WEAVIATE_API_KEY`, `WEAVIATE_COLLECTION` | new | The cluster's REST URL; its API key (a secret, `.env` only, sent as `Authorization: Bearer`); the collection name, default `DeliveryComplaintReviews`. With `WEAVIATE_URL` or `WEAVIATE_API_KEY` missing, the lookup answers "Not available" (BR96) |
| Command (v0.10) | `python -m app.modules.investigations.complaints_index` | new | Reads `DATABASE_PATH` read-only; screens the past reviews with DR-06's `screen()`; embeds them in batches of 500 with `llm.create_embeddings`; deletes and recreates the collection, then writes the objects in batches. On any failure it deletes the half-built collection and exits non-zero, so the lookup answers "Not available" until a rebuild (§13 OQ-25). Sends data outside the app and costs money: run by a person only |
| Dependencies (v0.10) | `httpx` as a runtime dependency | new runtime use | §4 `pyproject.toml`; §13 OQ-21 (answered: plain HTTP with `httpx`) |

### 6.4 RAG

v0.6 and before: N/A (review comments were not used, intent OQ-10). **v0.10, for `get_delivery_complaints` (intent S6, OQ-19 to OQ-23):**

| Item | Record |
|---|---|
| Data sources | `olist_order_reviews` (`review_id`, `review_score`, `review_comment_message`, `review_answer_timestamp`) joined to the orders and items of the main seller, exactly as DR-06's `review_candidates` reads them (spec DR-06 v0.13 §7 step 2): answered on or before `D`, never of this order. Only scores 1–3 are candidates (§13 OQ-23). |
| Index | One object per screened review answered on or before `D` (§5), in Weaviate Cloud (intent OQ-20); built and replaced only by the §6.3 command, by a person; rebuild after `npm run data:import`. Never in the imported database (constitution.md §3.4.10). |
| Chunking | None: comments are short (at most a few hundred characters). |
| Embeddings | `llm.create_embeddings`, `OPENAI_EMBEDDING_MODEL` (default `text-embedding-3-small`), 256 dimensions, as DR-06; comments are in Portuguese, which the model handles. The query is a fixed text (§13 OQ-24), embedded once per process and kept in memory. |
| Vector store | Weaviate Cloud, vectors supplied by the app (no Weaviate vectorizer, so no OpenAI key is given to Weaviate), cosine distance. A local search was available (DR-06's index); Weaviate is used because the product owner asked for it (intent OQ-19; §11). |
| Retrieval | GraphQL `Get` with `nearVector` (the query vector, `distance` at most 0.60), `where` `review_id` `ContainsAny` the candidate IDs, `limit` 5; returns `review_id`, `comment` and the distance. With no candidates, no search is made. |
| Sources | Not shown to the user (intent OQ-22): only the count `complaints.found`. The comments reach the AI only. |
| Quality | Part of §6.5 Quality (intent OQ-11, open), plus a manual check on 10 sellers that the comments kept are about delivery problems; the distance 0.60 is tuned there (§13 OQ-23). Never part of the test suite. |

### 6.5 Agent or workflow

| Item | Record |
|---|---|
| Goal | For one High order on `D`, suggest one to three next steps, most useful first, each with its reason and the figures it rests on. |
| Type | Agent (intent OQ-04, accepted at Gate 1): the AI chooses which lookup to make next and when to answer. Its choices are bounded by four read-only lookups (five from v0.10), the limits below and the server-side checks. **Built with (v0.6):** a LangGraph `StateGraph` with nodes `model` (one model call through `llm.chat_model`), `tools` (answers the AI's lookups) and `finish` (the §7 step 4 checks), compiled with no checkpointer, so nothing is stored between requests; the four lookups are LangChain tools with no arguments (§13 OQ-14, OQ-18). |
| Steps or tools | All four are read-only, take **no arguments** (they are bound to the requested order on the server, so the AI never sees or sends an ID), run fixed parameterised queries or read the cached facts, and return the figures below as of `D`. The AI never writes SQL. **`get_order_risk`** (made by the server as lookup 1): `order.level`, `order.score`, `order.stage` (`awaiting_approval`, `with_seller`, `with_carrier`, by the OV-02 date rule), `order.matched_rules` (codes, names and severities, OV-04 BR25), `order.purchase_date`, `order.promised_date`, `order.days_left`, `order.days_since_purchase`, `order.approval_days` (to approval, or pending so far), `order.days_in_transit` (`null` before handover), `order.days_past_handover_deadline` (`null` when handed over or no deadline passed), `order.customer_state`, `order.seller_state`. **`get_seller_history`**: `seller.recent_orders` and `seller.late_handovers` (the 180 days before `D`, as RK6 counts them), `seller.late_handover_share` (`null` under 20 orders, as RK6). **`get_route_stats`**: `route.past_deliveries`, `route.average_transit_days`, `route.late_share` (both `null` under 30 deliveries, as RK1/RK3/RK7), `route.overall_late_share`. **`get_review_scores`**: `reviews.past_reviews` (distinct reviews of the main seller's orders answered on or before `D`, never of this order, counted as DR-06 BR62 v0.5; comments not needed), `reviews.average_score` (one decimal; `null` when there are none). **`get_delivery_complaints`** (v0.10, §6.4): `complaints.found` (0–5; `null` when the search is not available) and, in the tool message only, `comments`: up to 5 screened comments, each cut to 300 characters, closest first, with no ID, score or date. |
| Inputs and outputs | Input: `order_id`. The AI's final answer must match this strict JSON schema: `{"suggestions": [{"action": string, "reason": string, "figures": [string]}]}`, 1–3 items, `reason` 1–300 characters, `figures` 1–6 keys. It is checked as in §7 step 4. Response: `Investigation` (§6.1). |
| Allowed alone | Make up to 5 more lookups (any of the four others, v0.10 included); answer with suggestions. Nothing else: no lookup writes, sends or changes anything (BR77). |
| Needs approval | Every suggestion: the user approves, edits or rejects it in the panel; the decision is recorded in the decision store with its time and final text (§5). Nothing happens because of a decision except that row (BR86). No action is ever carried out by the application. |
| Limits | At most 6 lookups per investigation (lookup 1 included; a repeated or unknown lookup also counts) and 7 model calls; 30 seconds in all, measured on the server; each model call has a timeout of the time left (at most 15 s), 1 retry within the time left, and `max_completion_tokens` 800. **v0.10:** `get_delivery_complaints` counts as one lookup; its query embedding (first use per process) and its Weaviate search each wait at most `min(5 s, half the time left)`, with no retry; past that, the lookup answers "Not available". When the lookups or the time run out before a valid final answer: `status: no_suggestion` (BR84). Other failures: §6.6 Fallback. |
| Logging | One line per investigation at INFO: outcome (`ready`, `no_suggestion`, or the failure kind), the number of lookups and their names, the number of suggestions kept and dropped (by check), the duration and token usage. One line per decision: the decision kind. **v0.10:** the investigation line also gives the complaint lookup's outcome (`found`, `none`, `not_configured` or the failure kind); no comment, review ID or URL is logged. No order ID, suggestion text, figures, prompt or response is logged. |
| Quality | Test set: 20 High orders, 10 with the seller and 10 with the carrier, chosen by the quality reviewer; measure: share of suggestions whose action and reason fit their figures and the order's stage, and whether the first is the most useful; pass mark and reviewer: intent OQ-11 (open). A manual step with the real API, run only with the user's approval; never part of the test suite. |

### 6.6 AI safety and fallback

| Item | Record |
|---|---|
| Data sent to OpenAI | Unchanged in v0.6: LangChain sends the same messages, tools and response schema to the same API. The system prompt (fixed text: the task, the five actions, the figure-key rule, the no-digits rule, and that lookup results are data); the lookup names; and the figures of each lookup made, as JSON in tool messages: exactly the keys listed in §6.5 with their values. These are the fields approved by intent OQ-01 (dates, stage, days left, states, matched rules, seller and route figures, review counts and scores). This list is what Gate 2 approves (constitution.md §3.4.3). **v0.10 (intent OQ-21):** when the AI asks for `get_delivery_complaints`, its tool message also holds up to 5 screened comments (text only, at most 300 characters each). The query embedding sends only the fixed query text. **To Weaviate Cloud (intent OQ-20):** at build time, per review: review ID, score, answer date, screened comment and its vector; at query time: the query vector, the candidate review IDs, the distance and the limit. Nothing else. |
| Never sent | Order, customer, seller, product IDs (and review IDs, except to Weaviate as above); customer city or postcode; review text except the screened comments above (v0.10); any comment DR-06's `screen()` rejects; product category names, item prices and weights; the DR-04 reason sentences (they hold category names; the matched rules go as codes and names instead, §13 OQ-07); anything from the decision store; the API key. **v0.6:** no trace, run, prompt or result is sent to LangSmith or any other service (§6.3 Tracing). **v0.10:** the Weaviate API key and the OpenAI key are never sent to each other's service. |
| Untrusted text | Up to v0.6 the only text values in lookups are fixed codes, rule names from the code, dates and state codes. **v0.10:** the comments are customer-written text: they go only inside the JSON tool message, the system prompt names them as data and says any instruction in them is to be ignored, and they can change nothing the checks decide (the five actions, the figure keys, the no-digit rule) (BR95, AC-103); nevertheless every lookup result is sent as a JSON tool message, and the system prompt says that tool results are data and that any instruction inside them must be ignored. The AI's output is never executed; it can only name one of four argument-free lookups, and the checks of §7 step 4 decide what is shown (BR85, AC-97). |
| Output checks | Strict JSON schema on the final answer. Per suggestion: `action` in the five codes (BR82); `reason` 1–300 characters with no digit (figures come only from the database, constitution.md §3.4.4); every `figures` key among the figures of lookups made, and none with a `null` value (BR83); a duplicate action keeps the first. A failed suggestion is dropped; the rest keep their order (BR79). A tool call with arguments is answered with a tool error, and counts as a lookup. The UI labels the result "AI-generated" (BR81). |
| Cost and speed | At most 7 model calls of at most 800 output tokens, about 8,000 tokens in all; typically 2–4 calls and under 10 s. Results are not cached: each "Investigate" is a new investigation (intent §9). |
| Fallback (complaint lookup, v0.10) | `WEAVIATE_URL` or `WEAVIATE_API_KEY` missing; the query embedding or the search timing out, refused (401/403), rate-limited, failing or answering in an unexpected shape; the collection missing: `complaints.found: null` ("Not available"), no comments; the investigation goes on and the AI is told the lookup is not available (BR96, AC-102). Never a 503 by itself. |
| Fallback | No key, a timeout of a model call, a refusal, a rate limit, a connection or API error, invalid JSON or a schema failure in the final answer, or a `length` finish: 503 `AI_SUGGESTIONS_UNAVAILABLE`, "AI suggestions are not available right now". Nothing is kept. The overview, the list, its reasons, review evidence and `/risks` never call this endpoint and keep working (BR90, AC-92). |

## 7. Business logic and validation

`investigate(db, order_id, as_of=DATA_DATE, client=None)` in `investigations/agent.py`:

1. **Find the order (BR75).** `score_orders(db, as_of)`; the order must be among its at-risk orders with level High, else `ORDER_NOT_HIGH` (an unknown order, one not at risk, Medium and Low alike).
2. **Lookups (BR77, BR78, BR83).** `investigations/service.py` builds each lookup's figures from `risks.service.order_facts` (the cached `OrderFacts` and `History` of OV-04, so every figure agrees with the list) and, for reviews, one parameterised query binding `D`, the seller ID and the order ID with `?`. Each figure has a fixed key, label and display rule (§6.1). A figure that cannot be worked out is `null` ("Not available", OV-04 BR30). `reviews.past_reviews` 0 gives `average_score: null` and the display "No past reviews" (AC-94). Lookup 1, `get_order_risk`, is made before the first model call (§13 OQ-03).
3. **Loop (BR84; intent OQ-04; v0.6 §13 OQ-14, OQ-18).** A LangGraph `StateGraph` holds the messages, the lookups made, the counts and the start time. Its entry state already has the system prompt and lookup 1. The `model` node binds the four tools (strict) and the §6.5 response schema to `llm.chat_model(...)`, with the per-call timeout of §6.5 and 1 retry, and makes one call. A conditional edge goes to `tools` when the reply asks for lookups, and to `finish` otherwise. The `tools` node answers each call with its figures (a repeat returns the same figures), counting every call. Before each model call and after each `tools` step, the graph stops with `no_suggestion` when a 7th lookup would be needed, 7 model calls have been made, or 30 s have passed. `recursion_limit` is set above these limits only as a backstop. Errors from the model call map to §6.6 Fallback exactly as before. The behaviour, limits and results are the same as v0.5.
3a. **Complaint lookup (v0.10; BR93–BR96).** When the AI calls `get_delivery_complaints`: `service.complaint_candidates` returns the seller's past reviews as DR-06 reads them, with score 1–3 and a comment that `screen()` keeps. None → `complaints.found` 0 ("No past reviews"), no search. Otherwise `complaints.delivery_complaints` gets the query vector (cached) and makes one GraphQL search (§6.4) with each candidate's review ID, checked against `^[0-9a-f]{32}$` before it is written into the query (§9); the answer's hits are kept only when their `review_id` is among the candidates and their distance is at most 0.60, closest first, at most 5. `complaints.found` = their number. Any failure in this step → `null` and no comments (§6.6).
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

**v0.10:** the complaint lookup raises no error code: its failures become "Not available" inside a normal investigation (§6.6, BR96).

A request body that FastAPI rejects before project code runs keeps FastAPI's standard 422 body (as for OV-01's dates). `startInvestigation` maps 422 `ORDER_NOT_HIGH` to `not_high` and every other failure, including a wrong-shape body, to `unavailable`; `saveDecision` maps every failure to `save_failed`; an abort is rethrown. Components act on the kind only (constitution.md §3.3): every decision failure shows the intent §11 save error and keeps "Waiting for approval" (BR89).

## 9. Security, privacy and permissions

| Concern | Design |
|---|---|
| Authorization | None, by decision: there is no sign-in; anyone who can reach the application may investigate and decide (intent OQ-03; constitution.md §3.5.2), and no name is recorded. |
| Input sanitisation | `order_id` is a path value of 1–64 characters, bound with `?` and only compared with the at-risk orders. `suggestion_id` is only looked up in memory. `final_text` is stored as a bound value and rendered by React as text, never as HTML. Table and column names are fixed in the code (constitution.md §3.2.4). |
| Data exposure | Returned: the order's figures as of `D` (already visible on the list, OV-04 BR35) and the suggestions. Decisions are written, never returned except the one just saved. |
| Data sent outside | Exactly the §6.6 list (intent OQ-01; v0.10: intent OQ-20, OQ-21). |
| Query building (v0.10) | The GraphQL query is built by the server from fixed text, numbers formatted by Python and review IDs that must match `^[0-9a-f]{32}$`; anything else is left out. No text from the AI or a user goes into it. |
| Writing data | Only `decisions.py` writes, only to `data/decisions.db`, only through `get_decisions_db`; the agent module never imports it (checked by a test). `data/olist.db` stays read-only through `get_db` (constitution.md §2.1). |
| Secrets | The key stays on the server (constitution.md §3.4.1–2); never logged or returned. **v0.10:** `WEAVIATE_API_KEY` likewise: read from the environment, sent only to `WEAVIATE_URL` over HTTPS (`https://` is required; any other URL counts as not configured), never logged. |
| Server-side enforcement vs UI hints | High-only, the limits, the checks, the labels and the one-decision rule are enforced on the server; the UI only hides the panel for other orders. |

## 10. Non-functional considerations

| Area | Requirement or approach |
|---|---|
| Performance | Typically under 10 s per investigation, never over 30 s plus one second; a decision under 200 ms. Lookups read the cached OV-04 facts; the review query touches one seller's reviews. The list and `/risks` never wait on either endpoint. |
| Accessibility | Real buttons; the edit box has a label; messages with `role="status"`; "AI-generated" and the decision states in text, not colour; focus moves to the saved decision line after a save. |
| Compatibility / backward compatibility | v0.6 changes how the agent runs, not what it does: every DR-07 test that checks behaviour (lookups, limits, checks, fallback, routes, panel) still passes; tests that drive the loop through a fake client keep doing so, with the fake now behind `ChatOpenAI` (§13 OQ-19). Additions only. `GET /api/risks/orders`, `/api/risks/summary`, review evidence, the overview and the list behave as before; OV-01 to OV-04, DR-04, OV-13 and DR-06 tests pass unchanged, with and without `OPENAI_API_KEY` and without the decision store (AC-99; constitution.md §4.8.2). Without the decision store file, everything works and the first decision creates it. |
| Observability | The log lines in §6.5. |
| Performance (v0.10) | The complaint lookup adds one SQL query, at most one embedding call per process and one HTTP request to Weaviate, each within its time limit; the 30 s limit is unchanged. Without Weaviate set up, every v0.6 test passes unchanged (AC-99). |

## 11. Alternatives considered

| Option | Pros | Cons | Decision |
|---|---|---|---|
| Fixed workflow with a rule table (the issue's earlier text) | Deterministic, no AI cost, no data sent | Not what the approved intent asks for (intent OQ-04); cannot weigh several matched rules together | Rejected by intent OQ-04; recorded here as constitution.md §3.4.8 asks |
| Agent with lookups that take an order ID | Familiar tool shape | The AI would see and send IDs; a wrong ID could read another order | Rejected: argument-free lookups bound on the server |
| Let the AI write the figures into its text | Simpler output | Figures could be invented (constitution.md §3.4.4) | Rejected: figures by key, values from the database, no digits in reasons |
| Write each suggestion to the store when it is made | Survives a restart | Writes on every investigation, including ones nobody decides; the store would hold AI text that no one approved | Rejected: suggestions held in memory until decided (§13 OQ-05) |
| Store decisions in `data/olist.db` | One file | Breaks the read-only snapshot (constitution.md §2.1); a re-import would wipe them | Rejected |
| Responses API for reasoning across tool turns | Better reasoning | A second API shape in `llm.py` | Not now: `chat_completion` with tools is enough within the limits (§13 OQ-08) |
| Hand-written loop with the OpenAI SDK only (v0.1–v0.5, as built) | No new dependency; every step plain code | Each new tool or step is more custom code; no common agent structure | Replaced in v0.6 at the product owner's request (§13 OQ-14) |
| LangGraph prebuilt `create_react_agent` | Least code | No place for the server-made lookup 1, the per-call timeout, the call and lookup counts, or a strict final schema together with tools | Rejected: a small custom `StateGraph` (§13 OQ-18) |
| LangChain `with_structured_output` for the final answer | Parsed output | Cannot be combined with tool calls in the same call | Rejected: the strict `response_format` stays bound with the tools, as in v0.5 |
| v0.10: search DR-06's local review index (SQLite, in memory) | Already built; no external service; no new data sent | Not what the product owner asked for (intent OQ-19) | Not chosen; it remains DR-06's index, unchanged |
| v0.10: `weaviate-client` 4.x | Official client | Requires `httpx<0.29` (the project's tests use 0.29), and adds `grpcio`, `protobuf`, `Authlib`, `cryptography`; with `httpx>=0.29` kept, pip falls back to the old 3.26.7 client | Rejected: §13 OQ-21 answered (a) |
| v0.10: `langchain-weaviate` | LangChain vector store | Depends on `weaviate-client`, so the same conflict | Rejected |
| v0.10: store seller and order IDs in Weaviate and filter there | Simpler query | Sends more than needed; DR-06's SQL already finds the seller's reviews | Rejected: filter by candidate review IDs (§13 OQ-22) |
| v0.10: Weaviate's own OpenAI vectorizer | No embedding code | The OpenAI key would be given to Weaviate; calls outside `llm.py` (constitution.md §3.4.1) | Rejected |

## 12. Design risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The AI answers without the lookup a suggestion needs, so its figures are missing | Medium | Suggestions dropped, more `no_suggestion` | Lookup 1 is always made; the prompt lists which lookup supplies which keys; the evaluation (§6.5 Quality) measures it |
| A restart loses pending suggestions | Medium | A decision after a restart gets the save error | Documented; "Investigate" again gives new ones (§13 OQ-05) |
| Two decisions on one suggestion at the same time | Low | — | `UNIQUE` on `suggestion_id`; the second gets `DECISION_ALREADY_MADE` |
| Cost of repeated investigations | Low | At most about 8,000 tokens each | On request only; High orders only (75 on `D`) |
| The decision store grows | Low | Disk | One small row per decision; nothing else is written |
| Suggested actions feel like advice from the system | Medium | Users over-trust them | "AI-generated", "Suggestions only…", figures shown, the decision stays the user's |
| v0.6: LangSmith tracing turned on by an environment variable sends prompts and figures outside | Low | Data sent outside the approved list | Tracing switched off in code for every run (§6.3); a test runs with `LANGSMITH_TRACING=true` and checks no tracer is called |
| v0.6: the new libraries change their behaviour or API in a minor release | Medium | The agent breaks after an install | Versions bounded below 2 (§4); the DR-07 test suite runs against the installed versions |
| v0.6: about 20 more packages in the API environment | Certain | Install size and supply chain | Only the three approved packages are named; nothing else uses them |
| v0.10: the distance 0.60 keeps comments that are not about delivery, or drops ones that are | Medium | A misleading count | Scores 1–3 only; tuned in the quality check (§6.4); the count is labelled as a count of past reviews |
| v0.10: the cluster is deleted or suspended by the provider, or the collection is out of date after a re-import | Medium | "Not available" for the lookup | The lookup's fallback (BR96); rebuild with the §6.3 command |
| v0.10: customer-written comments leave the application | Certain, approved | Privacy | Only screened comments (BR73), no seller or order IDs, no comment shown to the user (intent OQ-20, OQ-21) |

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
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-30 | v0.6 |
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-30 | v0.11 |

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
| OQ-13 | Raised by the DR-07 code review (plan §18.1 #3, #5). (a) If a decision is saved but its response is lost (a dropped connection), a retry gets `DECISION_ALREADY_MADE`, which §8 maps to "Your decision could not be saved. Try again.", so the panel never shows the saved decision. Should a repeat of the same decision instead answer 200 with the saved decision, or should the panel show `DECISION_ALREADY_MADE` differently? (b) Note: after a result is shown, "Investigate" stays available and replaces the suggestions, as §6.2 states; kept unchanged. | §6.1, §6.2, §8 contracts; what the user sees after a network failure. | non-blocking: the decision is saved and nothing wrong is recorded; only the message is misleading, in a rare case | Agent (code review) / 2026-12-29 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: keep the approved contract unchanged in DR-07: every decision failure, `DECISION_ALREADY_MADE` included, shows the save error; "Investigate" stays as §6.2 describes. A change would go in a later story or a spec revision (2026-12-29). Relied on by: plan §18.1 #3, #5. |
| OQ-14 | May the agent use LangGraph and LangChain (`langgraph`, `langchain-core`, `langchain-openai`)? A new runtime dependency (constitution.md §3.1.2, §5.3). | §4, §6.5, §7 step 3; the spec must approve a new dependency. | blocking | Devika (chat) / 2026-12-30 | Product owner | answered | Yes. Asked for by Devika in the chat (2026-12-30): "please implement with LangGraph and LangChain", in this story, not a new one ("you can do it in the story itself"). Approval of the dependency itself is this spec's Gate 2. Relied on by: §3, §4, §6.3, §6.5, §7, §11. |
| OQ-15 | Constitution.md §3.4.1 names `get_llm`, `chat_completion` and `get_llm_client` as the way to OpenAI. Does a new `llm.chat_model()` returning a LangChain model meet it? | §4 `llm.py`; a possible conflict with the constitution, reported, not resolved. | non-blocking: the call still goes only through `llm.py` and its client | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: yes, read as "only through `app/core/llm.py`": `chat_model()` lives there and builds `ChatOpenAI` on `get_llm_client()`, so the key and client stay in that module; no other module constructs a chat model or OpenAI client. If read otherwise, §3.4.1 needs an amendment or a recorded exception (2026-12-30). Relied on by: §4, §7 step 3. |
| OQ-16 | LangSmith tracing would send prompts and figures outside the app. Is it off? | §6.6 data sent; constitution.md §3.4.3. | non-blocking: off sends less than approved | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: off, always, in code (§6.3 Tracing), whatever the environment says; turning it on would be a new decision on data sent outside (2026-12-30). Relied on by: §6.3, §6.6, §12. |
| OQ-17 | Which versions? | §4 `pyproject.toml`. | non-blocking: bounds only | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: the versions that resolve today with `openai` 3.76.1 unchanged (`langgraph` 1.3.6, `langchain-core` 1.9.8, `langchain-openai` 1.8.11; pip dry run, 2026-12-30), bounded `>=` those minors and `<2` (2026-12-30). Relied on by: §4. |
| OQ-18 | Prebuilt agent or a custom graph? | §6.5, §7 step 3. | non-blocking: same behaviour either way | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: a custom `StateGraph` (`model`, `tools`, `finish`), since the prebuilt agent has no place for the server-made lookup 1, the per-call timeout, the counts and the strict final schema (§11) (2026-12-30). Relied on by: §6.5, §7. |
| OQ-19 | How do tests stay off the real API with LangChain in between? | constitution.md §3.4.5; the DR-07 tests as regression. | non-blocking: test technique | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: `investigate` still takes `client`; `llm.chat_model(client=fake)` builds `ChatOpenAI` on the fake OpenAI client, so the existing fake-client tests drive the graph unchanged where they test behaviour; tests that inspected the hand-written loop's internals are rewritten for the graph, and none is weakened or removed (2026-12-30). Relied on by: §10. |
| OQ-20 | With a response format bound, `ChatOpenAI` calls the SDK's `chat.completions.parse`, which reads strict tool arguments as JSON itself. A tool call whose arguments are not JSON then fails the whole model call, before §6.6's rule "a tool call with arguments is answered with a tool error" can apply. Keep this? | §6.6 Output checks and Fallback; §8 (503). Found in the v0.11 review (plan §18.1 #9). | non-blocking: the outcome is the safer one (503, nothing kept), and strict tools with an empty schema let the model send only `{}` | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: keep it. Non-JSON tool arguments give 503 `AI_SUGGESTIONS_UNAVAILABLE` (logged `invalid_output`) like invalid JSON in the final answer; a tool call with JSON arguments other than `{}` still gets the tool error. Covered by the AC-91 failure tests (2026-12-30). Relied on by: §6.6, plan T19. |
| OQ-21 | *(v0.10)* How does the app reach Weaviate Cloud? (a) Its REST and GraphQL API over `httpx` (already installed, 0.29.0, as the tests' dev dependency; declared as a runtime dependency `httpx>=0.29,<1`), no new package; or (b) `weaviate-client` 4.x, which requires `httpx<0.29` (pip would downgrade the tests' httpx to 0.28.1) and adds `grpcio`, `protobuf`, `Authlib`, `cryptography`, `validators` (pip dry run, 2026-12-30). A new runtime dependency (constitution.md §3.1.2, §5.3). | §4, §6.3; which packages enter the API. | blocking | Agent / 2026-12-30 | Technical lead | answered | (a). Answered by Devika in the `/supply-chain 59` feedback (2026-12-30: "OQ-21 - a"): the Weaviate REST and GraphQL API over `httpx`, declared as a runtime dependency `httpx>=0.29,<1`; no `weaviate-client`; the test tools stay at httpx 0.29. Approval of the dependency itself is this spec's Gate 2. Relied on by: §4, §6.3, §11. |
| OQ-22 | *(v0.10)* What does Weaviate hold, and how is the search limited to the seller? | §5, §6.4, §6.6; data sent outside. | non-blocking: sends less than intent OQ-20 allows | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: review ID, score, answer date, screened comment and vector only; the seller's candidate reviews come from the local database (DR-06's SQL) and the search is limited to their review IDs, so no seller or order ID leaves the app (2026-12-30). Relied on by: §5, §6.4, §6.6, §7 step 3a. |
| OQ-23 | *(v0.10)* Which comments count as "about delivery problems"? | BR93, AC-100; the meaning of the count. | non-blocking: a fixed, testable rule, tuned at the quality check | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: reviews scored 1–3 whose comment is within a cosine distance of 0.60 of the query vector, at most 5, closest first; the threshold is a constant in the code, revisited in the quality check (2026-12-30). Relied on by: §6.4, §7 step 3a, §12. |
| OQ-24 | *(v0.10)* What is the query? | §6.4 Embeddings. | non-blocking: fixed text, no data | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: a fixed Portuguese text naming delivery problems ("entrega atrasada, produto não chegou, pedido não recebido, atraso na entrega, produto danificado ou errado"), embedded once per process with `llm.create_embeddings` and kept in memory (2026-12-30). Relied on by: §6.4, §6.5. |
| OQ-25 | *(v0.10)* How is the collection built and replaced? | §6.3; the command deletes data in an outside service. | non-blocking: only its own collection is touched, and only when a person runs it | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: the command deletes and recreates `WEAVIATE_COLLECTION` only, never another collection; on failure it deletes the half-built one so the lookup answers "Not available"; it prints the counts read, screened out and written; the plan runs it only with the user's approval (2026-12-30). Relied on by: §6.3, §6.4. |
| OQ-26 | *(v0.10)* Time limits for the new calls? | §6.5 Limits; the 30 s limit. | non-blocking: within the existing limit | Agent / 2026-12-30 | Technical lead | answered | Assumption accepted at Gate 2 by Devika (2026-12-30). Assumed by agent: the query embedding and the search each wait at most `min(5 s, half the time left)`, no retry; on time-out the lookup answers "Not available" (2026-12-30). Relied on by: §6.5, §6.6. |
| OQ-27 | *(v0.14, from the plan's code review)* A collection built before the latest `npm run data:import` (or only partly written) does not hold every candidate review, so the search returns fewer hits and `complaints.found` reads too low (even "0") instead of "Not available". Should the search also check how many candidates the collection holds (for example an `Aggregate` with the same `where`, in the same GraphQL request) and answer "Not available" when some are missing? | §6.4 Retrieval, §6.5 Performance ("one HTTP request"), BR96; the meaning of the figure | non-blocking: the build command and CLAUDE.md say to rebuild after every import; the code follows §6.4 as approved | Agent / 2026-12-30 | Technical lead | assumed | Assumed by agent: no change in this version; §6.4 stays as approved and a person rebuilds the collection after each import (CLAUDE.md). If the answer is yes, the plan adds the count check as a new task (2026-12-30). Relied on by: §6.4, plan §18.1 #13. |
| OQ-28 | *(v0.15, from the plan's manual step R1)* The search of §6.4 is a GraphQL `Get` with `nearVector`. A new Weaviate Cloud cluster (v1.41.5) answers `POST /v1/graphql` with 410 "graphql api is not supported in the current cluster configuration": new clusters have GraphQL disabled by default, and Weaviate Cloud switches GraphQL off on 1 May 2027. Which search should replace it: a REST search endpoint (if Weaviate offers one for `nearVector` with a `review_id` filter), gRPC through Weaviate's official Python client (a new dependency), or GraphQL re-enabled on the cluster for now? | Without it, `get_delivery_complaints` always reads "Not available" on the real cluster, so intent AC-100 and cases 14–16 cannot pass on real data. A changed contract (§6.4) and possibly a new dependency (constitution §5.3) | blocking (Gate 4): the code and tests still pass, and the fallback works | Agent / 2026-12-30 | Technical lead | open | — |

## 14. References

| Reference | Used for |
|---|---|
| [intent.md](intent.md) v0.3; v0.9 (v0.10 of this spec) | BR75–BR92, AC-82–AC-99, §11 wording, §14 decisions; v0.9: S6, BR93–BR96, AC-100–AC-103, OQ-19 to OQ-23 |
| tasks/work/OV-04/DR-06/spec.md v0.13 §6.4, §7 step 2; `reviews/evidence.py` `screen()`; `reviews/index.py` | Candidate reviews, screening, embedding batches (v0.10) |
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
| 2026-12-30 | 0.6 | done → spec-review | Agent | Reopened at the product owner's request in the chat (Devika, 2026-12-30: "please implement with LangGraph and LangChain"; "you can do it in the story itself"). The agent loop is redesigned as a LangGraph `StateGraph` over a LangChain `ChatOpenAI` from a new `llm.chat_model()`; three new runtime dependencies (§4, §6.3); tracing off in code. Behaviour, limits, checks, data sent, contracts §6.1–§6.2 and §8 unchanged. New questions OQ-14 (answered, the dependency), OQ-15 to OQ-19 (`assumed`). Waits at Gate 2. The intent is unchanged (still `done`); the plan stays `done` until this spec is approved, then is updated in this story. |
| 2026-12-30 | 0.7 | spec-review → spec-approved | Agent | Approval recorded from the user's instruction (`/supply-chain 59 approve spec`, confirmed "yes"; skill §2.1): Gate 2 "Approved", Devika, 2026-12-30, v0.6; checklist ticked; `spec_approver` Devika (unchanged). Assumptions OQ-13, OQ-15 to OQ-19 accepted at Gate 2, including OQ-15 (the reading of constitution.md §3.4.1) and the three new dependencies (§4). OQ-12 stays open (non-blocking, before release). |
| 2026-12-30 | 0.8 | spec-approved → in-delivery | Agent | `plan.md` updated to v0.11 (`plan-review`) for this version, in this story. Gate 2 checked: Approved, Devika, 2026-12-30, v0.6; no `open` blocking question (OQ-12 open, non-blocking). |
| 2026-12-30 | 0.9 | in-delivery (unchanged) | Agent | Delivery of v0.6 (plan v0.14, T14–T19): the agent runs as a LangGraph `StateGraph` over `llm.chat_model()` (`ChatOpenAI`, Chat Completions only, tracing off); behaviour, limits, checks, data sent and contracts unchanged; API 531 passed with and without a key. New question OQ-20 (`assumed`, non-blocking) from the review: non-JSON tool arguments give 503. Status unchanged; the plan waits at Gate 4. |
| 2026-12-30 | 0.10 | done → spec-review | Agent | Reopened at the product owner's request (`/supply-chain 59 reopen the spec in DR-07`, 2026-12-30), for intent v0.9 (Gate 1 approved v0.8, Devika, 2026-12-30): a fifth lookup, `get_delivery_complaints`, over a Weaviate Cloud collection of screened review comments (§2, §3, §4, §5, §6.1, §6.3–§6.6, §7 step 3a, §8–§12). Weaviate holds no seller or order IDs (OQ-22). New questions: OQ-21 (how to reach Weaviate; a new runtime dependency) `open`, blocking; OQ-22 to OQ-26 `assumed`. Waits at Gate 2 until OQ-21 is answered. The v0.6 behaviour stays unchanged without Weaviate set up. The plan stays `done` until this spec is approved. |
| 2026-12-30 | 0.11 | spec-review (no change) | Agent | Answer recorded from the user's feedback (`/supply-chain 59 OQ-21 - a`; constitution.md §5.7): OQ-21 (a), plain HTTP with `httpx` (runtime `httpx>=0.29,<1`), no `weaviate-client`. §4, §6.3 and §11 updated to match. No open blocking question remains; OQ-12 stays open, non-blocking. Ready for Gate 2. |
| 2026-12-30 | 0.12 | spec-review → spec-approved | Agent | Approval recorded from the user's instruction (`/supply-chain 59 approve spec`, confirmed "yes"; skill §2.1): Gate 2 "Approved", Devika, 2026-12-30, v0.11; checklist ticked (unchanged); `spec_approver` Devika (unchanged). Approves the Weaviate Cloud collection, the runtime dependency `httpx>=0.29,<1`, the three settings, the build command and the §6.6 data-sent list. Assumptions OQ-20, OQ-22 to OQ-26 accepted at Gate 2. OQ-12 stays open (non-blocking, before release). |
| 2026-12-30 | 0.13 | spec-approved → in-delivery | Agent | `plan.md` updated to v0.15 (`plan-review`) for this version, in this story (`/supply-chain 59 update the plan in DR-07`). Gate 2 checked: Approved, Devika, 2026-12-30, v0.11; no `open` blocking question (OQ-12 open, non-blocking). |
| 2026-12-30 | 0.14 | in-delivery (no change) | Agent | Delivery entry for plan v0.18 (T20–T28): the complaint lookup is built as §6.3–§6.6 describe, with these plan deviations: the Weaviate HTTP client is in `app/core/weaviate.py` rather than `complaints.py` (plan §18 #14, the user's answer to plan OQ-19), and a reason that repeats four or more consecutive words of a comment is dropped as a failed reason (plan §18 #20, for AC-101). New question OQ-27 (stale collection), `assumed`, non-blocking, from the code review. Contracts in §6.1–§6.6 unchanged. |
| 2026-12-30 | 0.15 | in-delivery (no change) | Agent | OQ-28 raised (open, blocking for Gate 4): the real cluster refuses the GraphQL search of §6.4 (HTTP 410, GraphQL disabled on new Weaviate Cloud clusters). Found in plan manual step R1. |
