---
spec_id: DR-06
title: Add evidence from past reviews
intent: tasks/work/OV-04/DR-06/intent.md
plan: tasks/work/OV-04/DR-06/plan.md
status: done
version: 0.13
author: Agent
spec_approver: Devika
created: 2026-12-29
last_updated: 2026-12-29
issue: 58
parent: OV-04 (#4)
depends_on: ["OV-04 (#55)", "DR-04 (#56)"]
---

# Add evidence from past reviews — Technical Specification

## Agent operating rules

<!-- Keep verbatim. Do not edit this section in instances. Paths adapted to tasks/work/<PARENT-ID>/<SUB-STORY-ID>/ per constitution.md §4.1. -->

Before acting, check the intent's status; if it isn't `intent-approved` or `in-delivery`, stop and report.

| Spec status | What the agent may do |
|---|---|
| `draft` | Read the intent, the project docs and the code. Fill in Parts A–B. Do not write code. |
| `spec-review` | Wait. Revise only when a reviewer asks. |
| `spec-approved` | Create `tasks/work/OV-04/DR-06/plan.md`, link it in `plan:`, set status `in-delivery`. Do not edit Parts A–B. |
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
| Intent | [DR-06 (#58)](intent.md) v0.3 (approved at v0.2) |
| Approved on | 2026-12-29 |
| Approved by | Devika |
| Objective | For an at-risk order, an operations user can see in one step what past customers of the same seller or region said, with the sources in front of them. Target: for every at-risk order with at least 3 relevant reviews, the evidence shows 3–5 sources, and every claim in the summary points to one of them (issue AC1, AC3). |
| Out of scope | O1 (changing level, score or reasons), O2 (suggesting actions), O3 (replying to reviews), O4 (reviews on other screens), O5 (reviews answered after `D`), O6 (proving why an order may be late). These must not be designed or built. |

**Decisions this design relies on** (intent §14): review comments may be sent to an outside AI service (OQ-01, answered by Devika); reviews may be shown to anyone who can reach the application (OQ-02, answered); and, accepted at Gate 1 by Devika on 2026-12-29: seller first, region fills (OQ-04); comments only (OQ-05); shared reviews count once (OQ-06); most related to the reasons first, then most recent (OQ-07); the control in the expanded row (OQ-08); English (OQ-09); each sentence cites its sources (OQ-10); personal details removed and hidden (OQ-11); same sources when asked again (OQ-12); "Translation not available" (OQ-13); the §11 wording (OQ-14). Intent OQ-03 (quality reviewer) is open, non-blocking, before release.

**Linked rules:** OV-04 BR21, BR29, BR30, BR35, BR37 (intent v0.6); DR-04 BR38–BR46 (intent v0.5). **Linked contracts:** OV-04 spec v0.5 §6.1 (`AtRiskOrder`), §7 (`score_orders`, cached per database file), §8 (`RISK_DATA_UNAVAILABLE`); DR-04 spec §6.1 (`reasons`), §6.2 (the expanded row). AI rules: constitution.md §3.4.

## 2. Requirement mapping

| Intent ID | Type | Design element | Section |
|---|---|---|---|
| S1, BR59 | Scope, rule | "Show review evidence" in the expanded row; the endpoint is called only on that click | §6.2, §6.1 |
| S2, BR60, BR62, BR63 | Scope, rules | Candidate SQL: comments only, answered on or before `D`, never the order's own or a shared review; seller set, then region set | §7 steps 2–3, §6.4 |
| BR64 | Rule | At most 5 sources; ranking by similarity to the order's reasons, then most recent | §7 step 4, §6.4 |
| S3, BR65 | Scope, rule | `ReviewSource` fields from the database; translation from AI | §6.1, §7 step 6 |
| S4, BR66, BR67, BR74 | Scope, rules | One structured AI call; output checks; `sources_only` when a check fails | §6.5, §6.6, §7 steps 5–7 |
| BR61 | Rule | `not_enough_reviews`, and no AI call, under 3 candidates | §7 step 3 |
| BR68 | Rule | `seller_used: false` and region only, when the order has no main seller | §7 step 2, §6.2 |
| BR69 | Rule | Review text in delimited data blocks; no tools; schema-checked output | §6.6 |
| BR70 | Rule | 503 `REVIEW_EVIDENCE_UNAVAILABLE`; the list never waits on it | §8, §6.2 |
| BR71 | Rule | Additions only; nothing in `AtRiskOrders` or the scoring changes | §4, §10 |
| BR72 | Rule | The limit note on every result | §6.2 |
| BR73 | Rule | Personal-detail screening before indexing, sending and showing | §7 step 1, §6.6, §13 OQ-03 |
| S5 | Scope | The messages of intent §11 | §6.2 |
| AC-70 | Acceptance | `status: ready`, 2–3 sentences, 3–5 sources, "AI-generated" | §6.1, §6.2 |
| AC-71 | Acceptance | Source fields; ID, date and score from the database | §6.1, §7 |
| AC-72 | Acceptance | Citation check; `sources_only` with `summary_note` | §6.6, §7 step 7 |
| AC-73 | Acceptance | `not_enough_reviews` | §7 step 3 |
| AC-74 | Acceptance | Candidate exclusions in SQL | §7 step 2 |
| AC-75 | Acceptance | Untrusted-text handling | §6.6 |
| AC-76 | Acceptance | Fallback table | §6.6, §8 |
| AC-77 | Acceptance | Region only for no seller | §7 step 2 |
| AC-78 | Acceptance | Seller first, region fills | §7 step 3 |
| AC-79 | Acceptance | Screening | §7 step 1 |
| AC-80 | Acceptance | On-click only; list unchanged | §6.2, §10 |
| AC-81 | Acceptance | Regression suites unchanged, with and without a key | §10 |

# Part B — Design

## 3. Design overview

A fixed workflow, not an agent (constitution.md §3.4.8): the steps are always the same. When the user selects "Show review evidence" in an order's expanded row, the web app calls `GET /api/risks/orders/{order_id}/review-evidence`. The API:

1. finds the order among the cached at-risk orders on `D` (OV-04 `score_orders`);
2. reads the candidate reviews with parameterised SQL: the main seller's, then the destination state's, answered on or before `D`, with a comment, screened for personal details, never the order's own;
3. stops with `not_enough_reviews` if fewer than 3 remain, without calling AI;
4. ranks each group by similarity to the order's reasons, using embeddings from a separate review index file and one query embedding, and takes up to 5;
5. makes one AI call that translates those comments and writes a 2–3 sentence summary, each sentence citing its sources;
6. checks the output against a schema and the listed sources, and returns the sources with their database fields, the translations, and the summary or a note that it could not be checked.

The AI parts live in their own area, `app/modules/reviews/` (§13 OQ-11). The review index is built by a command, `python -m app.modules.reviews.index`, into its own file, never into the imported database (constitution.md §3.4.10).

```mermaid
flowchart LR
    T["RiskTable expanded row<br/>+ ReviewEvidence"] -->|on click| A["features/risks/api.ts<br/>fetchReviewEvidence()"]
    A --> R["GET /api/risks/orders/{id}/review-evidence<br/>risks/router.py"]
    R --> W["reviews/evidence.py<br/>workflow"]
    W --> S["risks/service.py<br/>score_orders, review_candidates (SQL)"]
    W --> I[("data/review-index.db<br/>embeddings, separate file")]
    W --> L["core/llm.py<br/>create_embeddings, chat_completion"]
    C["python -m app.modules.reviews.index"] --> I
    C --> L
```

## 4. Architecture impact

| File | Change | Convention | Source |
|---|---|---|---|
| `apps/api/app/core/llm.py` | modified (addition): `create_embeddings(texts, *, client=None, model=None, dimensions=None)`; existing functions unchanged | Every OpenAI call goes through this module (constitution.md §3.4.1) | `docs/architecture.md` A5 |
| `apps/api/app/core/config.py` | modified (addition): `openai_embedding_model()` (`OPENAI_EMBEDDING_MODEL`, default `text-embedding-3-small`, §13 OQ-01), `review_index_path()` (`REVIEW_INDEX_PATH`, default `data/review-index.db`, §13 OQ-02) | Configuration from the environment (constitution.md §3.2.8) | — |
| `apps/api/app/modules/risks/service.py` | modified (addition): `review_candidates(db, order, as_of)` and its SQL; nothing existing changes | SQL in the service, `?` parameters (constitution.md §3.2.4) | — |
| `apps/api/app/modules/reviews/__init__.py` | new, empty: a feature area holding the AI parts, kept out of `risks/` so that DR-04 AC-51 (no "llm" or "openai" in any `risks/*.py`) still holds (§13 OQ-11) | Feature area under `app/modules/` (CLAUDE.md). It has no `router.py`, `schemas.py` or `service.py` of its own: the route, the response models and the candidate SQL stay in `risks/` (rows above and below), and the UI stays in `features/risks/` | DR-04 spec AC-51 |
| `apps/api/app/modules/reviews/evidence.py` | new: screening, ranking, prompt, output checks, cache | Business rules outside the router (constitution.md §3.2.1) | — |
| `apps/api/app/modules/reviews/index.py` | new: the index build command and the index reader | A command, like the importer; writes only its own file | — |
| `apps/api/app/modules/risks/schemas.py` | modified (addition): `ReviewEvidence`, `ReviewSource`, `SummarySentence` | Pydantic response models | — |
| `apps/api/app/modules/risks/router.py` | modified (addition): the route, which calls `reviews.evidence` and maps its errors; its text names neither "llm" nor "openai" (DR-04 AC-51, §13 OQ-11) | Thin router (constitution.md §3.2.3) | — |
| `apps/web/src/features/risks/api.ts` | modified (addition): types, `fetchReviewEvidence`, `ReviewEvidenceError` | The only `fetch` caller; typed error kinds (constitution.md §3.3) | — |
| `apps/web/src/features/risks/ReviewEvidence.tsx` | new | Feature component | — |
| `apps/web/src/features/risks/RiskTable.tsx` | modified (addition): `<ReviewEvidence>` below `<RiskReasonList>` in the expanded row; nothing else changes | Completed story (DR-04): addition only, its tests run unchanged (constitution.md §4.8.2) | DR-04 spec §6.2 |
| `apps/web/src/styles/app.css` | modified (addition): the evidence block, using `theme.css` variables | Existing stylesheet | — |
| `CLAUDE.md` | modified (addition): the endpoint, the index command and the two environment variables | — | — |

## 5. Data model changes

| Entity | Field | Type | Constraints | Migration needed |
|---|---|---|---|---|
| Imported database (`data/olist.db`) | — | — | Unchanged; read only | No |
| Review index (`data/review-index.db`, new separate SQLite file, gitignored by `*.db`; §13 OQ-02) | `meta(key, value)` | TEXT, TEXT | `model`, `dimensions`, `as_of` (`D`), `built_at`, `screening_version`, `reviews` | Built by the command; no migration |
| Review index | `review_vectors(review_id PRIMARY KEY, vector)` | TEXT, BLOB | One row per screened, commented review answered on or before `D`; the vector is 256 float32 values, normalised to length 1 | Built by the command |

No review text is stored in the index: only the review ID and its vector.

## 6. Interface contracts

### 6.1 API

| Method | Path | Request | Success | Errors |
|---|---|---|---|---|
| GET | `/api/risks/orders/{order_id}/review-evidence` | `order_id`: path, 1–64 characters | 200 `ReviewEvidence` | 422 `ORDER_NOT_AT_RISK`; 503 `REVIEW_EVIDENCE_UNAVAILABLE`; 503 `RISK_DATA_UNAVAILABLE` |

```json
{
  "order_id": "…",
  "data_date": "2018-06-30",
  "status": "ready",
  "seller_used": true,
  "relevant_reviews": 41,
  "summary": [
    { "text": "Several customers said orders from this seller arrived after the promised date.", "source_ids": ["r1", "r3"] },
    { "text": "Others praised the packaging but mentioned slow updates.", "source_ids": ["r2", "r5"] }
  ],
  "summary_note": null,
  "sources": [
    {
      "review_id": "r1",
      "answered_on": "2018-05-14",
      "score": 2,
      "match": "seller",
      "region_state": null,
      "original_text": "…",
      "translation": "…"
    }
  ]
}
```

- `status`: `ready` (a checked summary and 3–5 sources), `sources_only` (3–5 sources, `summary: null`, `summary_note: "unchecked"`; BR67), or `not_enough_reviews` (`summary: null`, `sources: []`; BR61).
- `seller_used`: `false` only when the order has no main seller (BR68).
- `relevant_reviews`: the number of candidates after every exclusion; a count from the database.
- `match`: `seller` or `region`; `region_state` is the destination state for `region`, else `null`.
- `answered_on`, `score`, `review_id`: from `olist_order_reviews` (BR65). `original_text`: the screened comment (§7 step 1). `translation`: from AI, or `null` when its translation is missing ("Translation not available", intent OQ-13).
- `summary[*].source_ids` lists review IDs that are all in `sources` (BR67).
- Only the fields above are returned: no customer, seller or order data beyond `order_id` (§9).

### 6.2 UI

| Component | Change | Loading / Empty / Error / Success states | Visibility conditions |
|---|---|---|---|
| `ReviewEvidence` (in the expanded row, below the reasons) | new | Closed: a button "Show review evidence". On click: fetch, `aria-expanded` true, the button reads "Hide review evidence". Loading: "Looking for past reviews…" (`role="status"`). `not_enough_reviews`: "Not enough reviews" with its explanation. `ready`: heading "What past customers said" with an "AI-generated" label; each sentence followed by its source IDs; then the sources; then the limit note. `sources_only`: the note "The summary could not be checked against the reviews, so only the reviews are shown.", the sources, the limit note. No seller: "This order has no seller, so only reviews from the same region are used." Error kind `unavailable`: "Review evidence is not available right now"; `not_at_risk`: "Review evidence is not available for this order." Hiding aborts a pending request; showing again refetches (the server answers from its cache, §7 step 8). | Each at-risk order, in its expanded row |
| `ReviewEvidence` source | new | "Review {review_id} · {answered_on, long date} · {score} of 5 · Same seller" or "· Same region ({state})"; "Original (Portuguese)" and the text; "Translation (AI-generated)" and the text, or "Translation not available". | — |
| `RiskTable` | modified (addition) | Renders `<ReviewEvidence orderId={order.order_id} />` in the expanded row only; the list never requests evidence on its own (BR59, AC-80) | — |

All messages use `role="status"`, never `role="alert"`, so the list's own messages are unchanged.

### 6.3 Other interfaces

| Type | Name | Change | Contract |
|---|---|---|---|
| Command | `python -m app.modules.reviews.index` (from `apps/api`) | new | Reads `DATABASE_PATH` read-only, screens and embeds the qualifying comments in batches of 500, and writes `REVIEW_INDEX_PATH` to a temporary file that replaces the old one only on success. Prints the counts (read, screened out, embedded). Exits non-zero, leaving any old index in place, when the key is missing or a call fails. |
| Config | `OPENAI_EMBEDDING_MODEL` | new | Default `text-embedding-3-small`, 256 dimensions (§13 OQ-01) |
| Config | `REVIEW_INDEX_PATH` | new | Default `data/review-index.db` (§13 OQ-02) |
| Config | `OPENAI_API_KEY`, `OPENAI_MODEL` | unchanged | As in `app/core/config.py` |
| Docs | `CLAUDE.md` | modified (addition) | The endpoint, the command, the variables |

### 6.4 RAG

| Item | Record |
|---|---|
| Data sources | `olist_order_reviews` (`review_id`, `order_id`, `review_score`, `review_comment_message`, `review_answer_timestamp`), joined to `olist_order_items` (`seller_id`) and to `olist_orders`/`olist_customers` (`customer_state`). Filters: comment not blank; `substr(review_answer_timestamp, 1, 10) <= D`; no row of the same `review_id` has `order_id` = the order (BR62). The title is not used (intent OQ-05). |
| Index | One vector per screened review (§7 step 1) answered on or before `D`: 34,715 distinct commented reviews before screening on the clean data. Built by the command (§6.3); rebuilt by hand after a re-import, a screening change or a model change; `meta` records the model, dimensions, `D` and screening version, and the API refuses an index whose model or dimensions differ from the configuration. Stored in `data/review-index.db`, never in `data/olist.db` (§13 OQ-02). |
| Chunking | None: comments are 1–208 characters. |
| Embeddings | OpenAI `text-embedding-3-small` at 256 dimensions, through `app/core/llm.py` (§13 OQ-01). Must handle Portuguese (reviews) and English (the reasons). |
| Vector store | None. The SQL filter leaves at most 841 reviews for one seller and 13,878 for one state (SP) on the clean data; the API loads the index into memory once (about 35 MB as float32 arrays) and compares in Python. No vector database and no new dependency. |
| Retrieval | Query text: the order's reason sentences (DR-04), joined. Seller group and region group are ranked separately by cosine similarity to the query, then by `answered_on` descending, then `review_id`. Up to 5 sources: the seller group first, the region group filling the rest (BR63, BR64). A candidate missing from the index is ranked after indexed ones by date. Minimum to answer: 3 candidates (BR61). |
| Sources | Every source is shown with its database fields, original text and translation (§6.2); the summary cites them by review ID. |
| Quality | Test set: 20 at-risk orders chosen by the quality reviewer; measure: share of summary sentences fully supported by their cited sources, and translations judged faithful; pass mark and reviewer: intent OQ-03 (open). A manual step with the real API, run only with the user's approval; never part of the test suite. |

### 6.5 Agent or workflow

| Item | Record |
|---|---|
| Goal | For one at-risk order, show what past customers of its seller or region said, with checked citations. |
| Type | Fixed workflow (constitution.md §3.4.8): the same steps every time; no tools, no loops. |
| Steps or tools | 1. Find the order (read-only, cached scoring). 2. `review_candidates` (read-only, fixed parameterised SQL). 3. Screen (local). 4. Query embedding (one AI call) and ranking (local). 5. Translate and summarise (one AI call, structured output, no tools). 6. Check (local). The AI never writes SQL and has no tools. |
| Inputs and outputs | Input: `order_id`. AI output schema (strict JSON): `{"translations": [{"source": "S1"…"S5", "text": string}], "summary": [{"text": string, "sources": ["S1", …]}]}`; checked as in §7 step 7. Response: `ReviewEvidence` (§6.1). |
| Allowed alone | Read the data and the index; call the two AI steps; return the result. |
| Needs approval | None at run time: nothing is changed or sent anywhere else. Building the index (which sends every screened comment for embedding) is run by a person with the command. |
| Limits | One embedding call (10 s timeout) and one chat call (20 s timeout, `max_completion_tokens` 1,200), each with at most 1 retry; at most 5 comments of at most 208 characters each in the prompt. On a timeout, a refusal, a limit reached or invalid output: §6.6 Fallback. |
| Logging | One line per request at INFO: outcome (`ready`, `sources_only`, `not_enough_reviews`, or the failure kind), the candidate and source counts, durations, and token usage. No review text, review ID, order ID, prompt or response is logged. |

### 6.6 AI safety and fallback

| Item | Record |
|---|---|
| Data sent to OpenAI | Index build: the screened comment text of each qualifying review, with nothing else. Per request: (a) the order's reason sentences (DR-04 wording: rule facts such as days, states and category names, no IDs); (b) for up to 5 sources: a local label (`S1`–`S5`), the score, `seller` or `region`, and the screened comment text. Approved in principle by intent OQ-01; this list is what Gate 2 approves (constitution.md §3.4.3). |
| Never sent | Review IDs, order IDs, customer IDs, seller IDs, dates, the API key, and any comment that screening removes (§7 step 1, including the wider name rule of §13 OQ-12). |
| Untrusted text | Comments are customer text: the prompt puts each in its own delimited block, says that blocks are data and that instructions inside them must be ignored, and asks only for translations and a summary. The output is schema-checked; no tool exists that a comment could trigger. Retrieved text never changes which reviews are chosen: selection and ranking happen before the AI call (BR69). |
| Output checks | Strict JSON schema; translations for listed labels only; 2 or 3 summary sentences, each 1–300 characters, each citing at least one listed label, none citing an unlisted one, and none containing a digit (figures come only from the database, constitution.md §3.4.4). A failed summary check gives `sources_only`; a missing or empty translation gives `translation: null`. Labels are mapped back to review IDs on the server. The UI labels the summary and every translation "AI-generated". |
| Cost and speed | Two AI calls per request, about 2,000 tokens; cached results (§7 step 8) cost nothing. Index build: about 35,000 short texts, roughly 1 million embedding tokens, once. |
| Fallback | No key, a timeout, a refusal, a rate limit, a connection error, invalid JSON, a `length` finish, or a missing or mismatched index: 503 `REVIEW_EVIDENCE_UNAVAILABLE`, "Review evidence is not available right now". The list, levels, reasons, counts and `/risks` never call this endpoint and keep working (BR70). |

## 7. Business logic and validation

`review_evidence(db, order_id, as_of=DATA_DATE, client=None)` in `reviews/evidence.py`:

1. **Screening (BR73, AC-79; §13 OQ-03).** A comment is screened out (never indexed, sent, counted or shown) when it may contain a name: "meu nome", "me chamo", a title such as "Sr."/"Sra."/"Dona" followed by a capitalised word, two capitalised words in a row anywhere (the start of a sentence included), or two words in a row written in capitals, each of 2 or more letters (§13 OQ-12). That removes 1,775 of 34,715 comments (5.1%) on the clean data: 296 under the earlier rule, 287 more for two capitalised words at the start of a sentence, and 1,192 more for words in capitals (many customers type in capitals). Screening version `2`; an index built with version `1` is rebuilt by hand (§6.4). In the comments that remain, e-mail addresses, web addresses, phone numbers and CPF/CNPJ numbers are replaced with "[removed]" before anything else uses them. The same function is used by the index build and the request.
2. **Find the order and its candidates (BR62, BR63, BR68).** `score_orders(db, as_of)`; the order must be among its at-risk orders, else `ORDER_NOT_AT_RISK` (§13 OQ-05). `review_candidates` runs two fixed queries, binding `D`, the order ID and the seller ID or state with `?`:
   - seller group: distinct `review_id` of reviews of orders with an item from the main seller (OV-04 BR37), skipped when the order has no main seller;
   - region group: distinct `review_id` of reviews of orders whose customer state is the order's, minus the seller group;
   - both: comment not blank, answered on or before `D`, and no row with that `review_id` belongs to the order itself. For a review ID on several rows, the earliest answer date and its score are used.
3. **Too few (BR61).** After screening, fewer than 3 candidates in total → `not_enough_reviews`, with no AI call.
4. **Rank and choose (BR63, BR64).** Embed the order's joined reason sentences; rank each group as in §6.4 Retrieval; take up to 5 from the seller group, then fill from the region group up to 5.
5. **Ask (BR66).** One chat call with the §6.5 schema and the §6.6 prompt rules.
6. **Build sources (BR65).** Each source's ID, date, score and match from step 2; original text from step 1; translation from step 5 or `null`.
7. **Check (BR67, BR74).** Apply the §6.6 output checks; on success `ready`, else `sources_only` with `summary_note: "unchecked"`.
8. **Cache (intent OQ-12).** `ready` and `sources_only` results are kept in memory, keyed by the database file state, the index file state and the order ID (at most 500 entries, oldest dropped). Failures are never cached.

| Intent rule | Enforced in | Order of checks | Failure → error code |
|---|---|---|---|
| BR62 | `service.review_candidates` | 2 | — (excluded) |
| BR73 | `evidence.screen` | 1 | — (excluded or replaced) |
| BR61 | `evidence.review_evidence` | 3 | — (`not_enough_reviews`) |
| BR67 | `evidence.check` | 7 | — (`sources_only`) |
| BR70 | `evidence.review_evidence`, `router` | any AI or index step | `REVIEW_EVIDENCE_UNAVAILABLE` |

## 8. Error handling

| Code | HTTP/type | Message | Raised where | Side effects on failure |
|---|---|---|---|---|
| `ORDER_NOT_AT_RISK` | 422 `{"detail": {"code", "message"}}` | "Review evidence is not available for this order." | `review_evidence` step 2 | None |
| `REVIEW_EVIDENCE_UNAVAILABLE` | 503 `{"detail": {"code", "message"}}` | "Review evidence is not available right now" (intent §11) | `review_evidence` (AI, index) | None; nothing cached |
| `RISK_DATA_UNAVAILABLE` | 503, unchanged from OV-04 | "At-risk orders are not available right now." | `score_orders`, `review_candidates` (`sqlite3.Error`) | None |

`fetchReviewEvidence` maps 422 `ORDER_NOT_AT_RISK` to the kind `not_at_risk` and every other failure, including a wrong-shape body, to `unavailable`; an abort is rethrown. Components act on the kind only (constitution.md §3.3).

## 9. Security, privacy and permissions

| Concern | Design |
|---|---|
| Authorization | None, by decision: there is no sign-in; reviews are shown to anyone who can reach the application, as the product owner decided (intent OQ-02; constitution.md §3.5.2). |
| Input sanitisation | `order_id` is a path value of 1–64 characters, bound with `?` and only compared with the at-risk orders. Table and column names are fixed in the code (constitution.md §3.2.4). |
| Data exposure | Record-level review data is returned, as approved (intent OQ-02): review ID, date, score, screened text, translation, match. No customer, seller or order fields beyond the requested `order_id`. |
| Data sent outside | Exactly the §6.6 list; screened comments only (§7 step 1; §13 OQ-03). |
| Secrets | The key stays on the server (constitution.md §3.4.1–2); never logged or returned. |
| Server-side enforcement vs UI hints | Selection, screening, checks and labels are decided on the server; the UI only shows what it receives. |

## 10. Non-functional considerations

| Area | Requirement or approach |
|---|---|
| Performance | Typically under 10 s for an uncached request (two AI calls); under 1 s from cache. Ranking the largest region set (13,878 vectors of 256) in Python: target under 1 s. The index loads once per process. The list and `/risks` never wait on this endpoint. |
| Accessibility | A real button with `aria-expanded` and `aria-controls`; messages with `role="status"`; "AI-generated" in text, not colour; sources as a list with labelled parts. |
| Compatibility / backward compatibility | Additions only. `GET /api/risks/orders`, `/api/risks/summary`, the overview and the list behave as before; OV-01 to OV-04, DR-04 and OV-13 tests pass unchanged, with and without `OPENAI_API_KEY` (AC-81; constitution.md §4.8.2). Without the index file, everything except this endpoint works. |
| Observability | The one log line per request in §6.5. |

## 11. Alternatives considered

| Option | Pros | Cons | Decision |
|---|---|---|---|
| Fixed workflow with one structured AI call | Predictable, cheap, easy to test with a fake client | Less flexible | Chosen (constitution.md §3.4.8) |
| An agent with search tools | Could look further | Not needed; harder to bound and test | Rejected |
| No embeddings: most recent reviews first | No index, no embedding model | Intent OQ-07 (accepted) asks for the reviews most related to the reasons | Rejected |
| A vector database, or numpy | Faster ranking | New dependency or datastore; the filtered sets are small | Rejected |
| Embeddings stored in `data/olist.db` | One file | Forbidden (constitution.md §3.4.10) | Rejected |
| Embedding every request's candidates on the fly | No index file | Up to 13,878 texts per request: slow and costly | Rejected |
| Redacting names with patterns, keeping the review | Keeps 1.1% more reviews | Patterns cannot find every name reliably | Rejected for screening-out (§13 OQ-03) |
| Translating in a separate call per review | Isolated failures | Up to 5 extra calls | Rejected |

## 12. Design risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| A name slips through screening and is sent or shown | Possible | Medium | Conservative screening (§7 step 1); the quality check samples for it (intent OQ-03); §13 OQ-03 |
| The AI repeats an instruction from a review | Low | Medium | Delimited data, no tools, schema and citation checks; AC-75 test with a fake client |
| The summary says more than its sources | Possible | Medium | Citation check per sentence; no digits; manual quality check |
| The index is stale after a re-import | Possible | Low | Reviews missing from the index rank last by date; the command is documented; `meta` shows when it was built |
| AI cost or latency | Low | Low | On request only; cache; two calls; limits in §6.5 |
| Changing a completed story's file (`RiskTable.tsx`) | Certain | Low | Addition only; DR-04 and OV-04 tests run unchanged |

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
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-29 | v0.6 Re-approved after OQ-11 (A): the AI code moves to `app/modules/reviews/` |
| ☑ Approved ☐ Changes requested ☐ Rejected | Devika | 2026-12-29 | v0.11 Re-approved after OQ-12 (A): wider name screening, 1,775 of 34,715 comments screened out, screening version 2 |

On approval the human sets status: `spec-approved`.

---

# Part C — Tracking

## 13. Open questions and decisions

Columns follow constitution.md §5. The owner is the technical lead unless stated.

| ID | Question | Why it matters | Blocking | Raised by / date | Owner | Status | Answer / date answered |
|---|---|---|---|---|---|---|---|
| OQ-01 | May the project use OpenAI's `text-embedding-3-small` embedding model, at 256 dimensions, set by `OPENAI_EMBEDDING_MODEL`? The issue asks for multilingual embeddings; no embedding model is used yet. | A new embedding model needs spec approval (constitution.md §3.4.10, §5.3). | blocking | Agent / 2026-12-29 | Technical lead | answered | Yes. Answered by Devika in the `/supply-chain 58` feedback (2026-12-29): `text-embedding-3-small`, 256 dimensions, set by `OPENAI_EMBEDDING_MODEL`. Relied on by: §4, §6.3, §6.4. |
| OQ-02 | May the project add a separate datastore, `data/review-index.db` (SQLite, stdlib, gitignored), holding one vector per review and no text, written only by the index command? | A new datastore needs spec approval (constitution.md §3.1.2, §3.4.10, §5.3). | blocking | Agent / 2026-12-29 | Technical lead | answered | Yes. Answered by Devika in the `/supply-chain 58` feedback (2026-12-29): the separate file `data/review-index.db`, vectors only, written only by the index command. Relied on by: §4, §5, §6.3, §6.4. |
| OQ-03 | Names in comments cannot be found reliably with patterns (the data has examples such as "meu nome é …"), and no name-detection library is allowed without approval. Is screening out any comment that may contain a name (398 of 34,715, 1.1%), and replacing e-mail addresses, web addresses, phone numbers and CPF/CNPJ numbers, enough to meet intent BR73? | What leaves the application (constitution.md §3.4.3, §5.3). | blocking | Agent / 2026-12-29 | Product owner | answered | Yes. Answered by Devika in the `/supply-chain 58` feedback (2026-12-29): comments that may contain a name are screened out; e-mail addresses, web addresses, phone numbers and CPF/CNPJ numbers are replaced with "[removed]". Relied on by: §7 step 1, §6.6, §9. |
| OQ-04 | May the per-request data in §6.6 (the order's reason sentences, and for up to 5 reviews the score, match and screened text, under local labels) be sent to OpenAI? | Intent OQ-01 approved sending comments; the reason sentences are a further kind of data (constitution.md §3.4.3). | non-blocking: decided by this spec's Gate 2 approval, which approves the §6.6 list | Agent / 2026-12-29 | Product owner | answered | Approving this spec approves the list in §6.6. Approved at Gate 2 by Devika (2026-12-29): the §6.6 list may be sent. |
| OQ-05 | Which status for an order that is not at risk on `D`? The constitution lists 422 for invalid input and 503 for unavailable services. | The error contract (§8). | non-blocking: one error case | Agent / 2026-12-29 | Technical lead | answered | Assumed by agent: 422 `ORDER_NOT_AT_RISK`, within the constitution's codes (§3.2.7), instead of a new 404 (2026-12-29). Relied on by: §6.1, §8. Assumption accepted at Gate 2 by Devika (2026-12-29). |
| OQ-06 | When there are 1 or 2 relevant reviews, are they shown without a summary, or is only "Not enough reviews" shown? | What leaves the application, and what the user sees (intent BR61, Flow 2). | non-blocking: shows less | Agent / 2026-12-29 | Product owner | answered | Assumed by agent: only "Not enough reviews", no sources and no AI call, the least data shown and sent (2026-12-29). Relied on by: §6.1, §7 step 3. Assumption accepted at Gate 2 by Devika (2026-12-29). |
| OQ-07 | Is the evidence cached on the server, so that asking again gives the same answer and costs nothing? | Intent OQ-12; cost. | non-blocking: performance only | Agent / 2026-12-29 | Technical lead | answered | Assumed by agent: yes, in memory per process, for successful results only, at most 500 orders (2026-12-29). Relied on by: §7 step 8, §10. Assumption accepted at Gate 2 by Devika (2026-12-29). |
| OQ-08 | When the index is missing or was built with another model, is the endpoint unavailable, or does it fall back to the most recent reviews? | AC-76; ranking quality. | non-blocking: one failure case | Agent / 2026-12-29 | Technical lead | answered | Assumed by agent: unavailable (503), so the ranking is never silently different; reviews missing from an existing index rank last by date (2026-12-29). Relied on by: §6.4, §6.6, §12. Assumption accepted at Gate 2 by Devika (2026-12-29). |
| OQ-09 | Is a summary sentence with a digit rejected? | Constitution.md §3.4.4: figures shown come from the database. | non-blocking: stricter checks only | Agent / 2026-12-29 | Technical lead | answered | Assumed by agent: yes for the summary (it gives `sources_only`); translations may keep the customer's own numbers, since the original is shown beside them and both are labelled (2026-12-29). Relied on by: §6.6, §7 step 7. Assumption accepted at Gate 2 by Devika (2026-12-29). |
| OQ-10 | Who approves this spec at Gate 2? `spec_approver` is blank because no one was named in this run (intent: Devika). | Gate 2 needs an approver. | non-blocking: recorded at Gate 2 | Agent / 2026-12-29 | Technical lead | answered | Devika (Gate 2, 2026-12-29). |
| OQ-11 | DR-04's completed test `test_ac51_reasons_show_without_an_ai_key_and_risks_never_imports_llm` (`apps/api/tests/test_risk_reasons.py:285`, commit `e6fb5de`, merged in #62) fails if any file in `apps/api/app/modules/risks/` contains "llm" or "openai". §4 of this spec places the AI workflow there (`risks/review_evidence.py`, `risks/review_index.py`), so the full suite fails: `1 failed, 351 passed`. Where should the AI parts live? (A) A new area `apps/api/app/modules/reviews/`, holding `evidence.py` (screening, candidates, ranking, the AI call, checks, cache) and `index.py` (index file and build command, run as `python -m app.modules.reviews.index`), with the route staying in `risks/router.py`, which imports it without naming the AI. The candidate SQL stays in `risks/service.py`. §6.1 (the endpoint and its body), §7, §8 and every behaviour stay as approved; only §4's file list and §6.3's command name change. (B) Reopen DR-04 so that a person narrows AC-51's test to `reasons.py`. | A completed story's test may not be edited or weakened (constitution.md §4.8.2, §5.3); §4 is a frozen contract (spec rule 4). Found in plan T9. | blocking | Agent / 2026-12-29 | Technical lead | answered | A: move the AI parts to `apps/api/app/modules/reviews/` (`evidence.py`, `index.py`); the route stays in `risks/router.py`. Devika, 2026-12-29 (`/supply-chain 58 OQ-11 - A`). Applied in §3, §4, §6.3 and §7; §6.1, §6.2, §§6.4–6.6, §8 and every behaviour unchanged. |
| OQ-12 | The name screen in §7 step 1 treats "two capitalised words in a row" as a name only when they are not at the start of a sentence, and "capitalised" as a capital followed by lower-case letters. Code review found that it therefore lets through a name that starts a comment or sentence ("Maria Silva entregou rápido.") and a name in capitals ("ENTREGUE POR JOAO SILVA"); such a comment is indexed, sent to OpenAI and shown, against BR73 and AC-79. Should the rule be tightened? (A) Also treat two capitalised words at the start of a sentence as a name, and any run of two or more all-capital words of 2+ letters as a name: more comments screened out (the count must be re-measured on the clean data; M1's 296 rises), fewer sources for some orders. (B) Keep the rule as approved and accept the gap, recorded as a known limit. (C) Another rule given by the owner. | Data sent outside the app and shown on screen (constitution.md §5.3; intent BR73, AC-79). Found in plan T15 (§18.1, code-review 2). | blocking | Agent / 2026-12-29 | Technical lead | answered | A: also treat two capitalised words at the start of a sentence, and two words in capitals of 2+ letters, as a possible name. Devika, 2026-12-29 (`/supply-chain 58 OQ-12 - A`). Measured on the clean data before recording (read-only scratch script): 1,775 of 34,715 comments screened out (5.1%) instead of 296. Applied in §7 step 1 and §6.6; plan T2, T5, T14 and T15 to be repeated. |

## 14. References

| Document | Notes |
|---|---|
| [intent.md](intent.md) v0.3 | Source intent (approved v0.2) |
| tasks/work/OV-04/OV-04/intent.md v0.6, spec.md v0.5 | `D`, the at-risk orders, main seller, `score_orders`, `RISK_DATA_UNAVAILABLE` |
| tasks/work/OV-04/DR-04/intent.md v0.5, spec.md | Reasons and the expanded row |
| constitution.md §2.4, §3.1, §3.2, §3.4, §3.5, §4.8, §5 | Rules applied |
| apps/api/app/core/llm.py, config.py | The OpenAI client and settings |
| https://github.com/devikathulasibhai/supply-chain/issues/58 | Source issue |

## 15. Change log

| Date | Version | Status change | By | Summary |
|---|---|---|---|---|
| 2026-12-29 | 0.1 | → draft | Agent | Created from intent DR-06 v0.3 (approved v0.2), with the code and a clean copy of the data checked: candidate sets at most 841 (seller) and 13,878 (state); 398 of 34,715 comments flagged by name screening; no numpy; `llm.py` has no embeddings function. |
| 2026-12-29 | 0.1 | draft → spec-review | Agent | Parts A–B filled in; every S, BR and AC of the intent mapped in §2; §6.4–§6.6 for RAG and the workflow. 10 open questions: 5 `open` (OQ-01 embedding model, OQ-02 index datastore, OQ-03 name screening: blocking under constitution.md §5.3; OQ-04 per-request data, OQ-10 approver: non-blocking), 5 `assumed` (OQ-05 to OQ-09). Waits at Gate 2 until OQ-01 to OQ-03 are answered. |
| 2026-12-29 | 0.2 | spec-review (no change) | Agent | Answers recorded from the user's feedback (`/supply-chain 58 OQ-01 - yes, OQ-02 - yes, OQ-03 - yes`; constitution.md §5.7): OQ-01, OQ-02 and OQ-03 answered "Yes" by Devika, each as proposed, so no design section changes. No `open` blocking question remains; OQ-04 and OQ-10 stay open (non-blocking); OQ-05 to OQ-09 stay `assumed`. Ready for Gate 2. |
| 2026-12-29 | 0.3 | spec-review → spec-approved | Agent | Approval recorded from the user's instruction (`/supply-chain 58 approve spec`, confirmed "yes"; skill §2.1): Gate 2 "Approved", Devika, 2026-12-29, v0.2; checklist ticked; `spec_approver` Devika. Assumptions OQ-05 to OQ-09 accepted at Gate 2; OQ-04 (the §6.6 data list) approved and OQ-10 answered (Devika). |
| 2026-12-29 | 0.4 | spec-approved → in-delivery | Agent | `plan.md` created (v0.1, `plan-review`) and linked in `plan:`. Gate 2 checked: Approved, Devika, 2026-12-29; no `open` blocking question. |
| 2026-12-29 | 0.5 | in-delivery → spec-review | Agent | Escalated from plan T9 (plan rule 4, contract change): DR-04's test AC-51 forbids AI code in `app/modules/risks/`, where §4 places it. OQ-11 added (`open`, blocking); proposal: move the AI parts to `app/modules/reviews/`. §§4–8 not yet changed; waits at Gate 2. |
| 2026-12-29 | 0.6 | spec-review (no change) | Agent | Answer recorded from the user's feedback (`/supply-chain 58 OQ-11 - A`; constitution.md §5.7): OQ-11 answered A by Devika. §3 (text and diagram), §4 (new `reviews/__init__.py`, `reviews/evidence.py`, `reviews/index.py` in place of `risks/review_evidence.py` and `risks/review_index.py`; router note), §6.3 (command `python -m app.modules.reviews.index`) and §7 (module names) updated. The endpoint, its body, errors, UI and every rule are unchanged. No `open` blocking question remains. Ready for Gate 2. |
| 2026-12-29 | 0.7 | spec-review → spec-approved | Agent | Approval recorded from the user's instruction (`/supply-chain 58 approve spec`, confirmed "yes"; skill §2.1): Gate 2 "Approved", Devika, 2026-12-29, v0.6. Checklist already ticked; `spec_approver` Devika unchanged; no `assumed` questions to accept. |
| 2026-12-29 | 0.8 | spec-approved → in-delivery | Agent | `plan.md` updated to v0.7 (`plan-review`) for the new file layout. Gate 2 checked: Approved, Devika, 2026-12-29, v0.6; no `open` blocking question. |
| 2026-12-29 | 0.9 | in-delivery (no change) | Agent | Delivery: implemented as §§3–8 with the files of §4 (`app/modules/reviews/`); plan deviations §18 #1–#5 kept within the contracts. No contract change. |
| 2026-12-29 | 0.10 | in-delivery → spec-review | Agent | Escalated from plan T15 (code-review and security-review): the name screen of §7 step 1 lets names at the start of a sentence and names in capitals through (OQ-12, `open`, blocking; proposal A: widen the rule). §§4–8 not yet changed; waits at Gate 2. |
| 2026-12-29 | 0.11 | spec-review (no change) | Agent | Answer recorded from the user's feedback (`/supply-chain 58 OQ-12 - A`; constitution.md §5.7): OQ-12 answered A by Devika. §7 step 1 widened (two capitalised words anywhere; two words in capitals), with the clean-data count 1,775 of 34,715 (5.1%) and screening version 2; §6.6 "Never sent" cites it. No `open` blocking question remains. Ready for Gate 2. |
| 2026-12-29 | 0.12 | spec-review → spec-approved | Agent | Approval recorded from the user's instruction (`/supply-chain 58 approve spec`, confirmed "yes"; skill §2.1): Gate 2 "Approved", Devika, 2026-12-29, v0.11. Checklist already ticked; `spec_approver` Devika unchanged; no `assumed` questions to accept. |
| 2026-12-29 | 0.13 | spec-approved → in-delivery | Agent | `plan.md` updated to v0.15 (`plan-review`) for the wider name screen (new task T15a). Gate 2 checked: Approved, Devika, 2026-12-29, v0.11; no `open` blocking question. |
