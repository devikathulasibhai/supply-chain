# Constitution

**Version:** 0.2 · **Last updated:** 2026-12-28

**Status:** draft for team review. Not yet adopted. These rules bind every `intent.md`, `spec.md`, `plan.md` and every change to code in this repository once the team accepts them.

**Precedence:** this constitution, then the feature's approved `intent.md`, `spec.md` and `plan.md`, in that order. If an artifact conflicts with a rule here, the rule wins, and the conflict is raised with the artifact's approver. Nobody changes the rule quietly to fit. To change a rule, edit this file through a reviewed change.

**Wording:** "must" and "never" are non-negotiable. An exception needs a written record (§4.6).

---

## 1. Facts this constitution rests on

These describe the repository on 28 December 2026 (see [docs/architecture.md](docs/architecture.md) and [docs/domain.md](docs/domain.md)). They are facts, not rules. Update them when they change.

- The repository is a monorepo with two apps:
  - `apps/api`: Python ≥ 3.12, FastAPI, managed by uv.
  - `apps/web`: React 19, TypeScript (`strict`), Vite.
- Data is the anonymised Olist Brazilian e-commerce dataset, plus a separate store-inventory dataset. Both are imported into SQLite (`data/olist.db`) by `app/db/importer.py`, using stdlib `sqlite3` with no ORM.
- The API reads the database only through a read-only connection (`get_db`). The import command is the only thing that writes.
- Every route is mounted under `/api`. The web app calls relative `/api/...` URLs, which the Vite dev server proxies to the API.
- An OpenAI client exists in `apps/api/app/core/llm.py`. No feature uses it yet.
- There is no sign-in, no role and no simulated identity.
- Tests: pytest for the API and Vitest for the web app. There is no linter and no CI.
- Feature work lives in `tasks/work/<ID>/`. One feature has been built there so far: OV-01, order volumes.

## 2. Product principles

1. **Read-only over historical data.** The application analyses the imported dataset and never changes it. A feature that needs to write data needs its own approved spec, which must cover storage, migrations and access control. It never writes into the imported snapshot.
2. **Truthful figures.** When data is missing or cannot be read, the user sees a clear "not available" message. A misleading zero or an empty chart is never shown instead.
3. **No invented business meaning.** Where the data or `docs/domain.md` marks something as an *Inference* or an *Open question*, an artifact either cites the product owner's decision or raises the question. It never assumes an answer.
4. **Aggregates by default.** Endpoints return the least data the feature needs. Returning record-level data (individual orders, customers or sellers) needs explicit approval in the spec, and an access decision once identity exists.

## 3. Engineering rules

### 3.1 Stack

1. Keep the existing stack: FastAPI with stdlib `sqlite3` on the backend; React with TypeScript and Vite on the frontend; pytest and Vitest for tests.
2. A new runtime dependency, framework, ORM, datastore or external service needs approval in the feature's spec. It is never added only in a plan or a diff.

### 3.2 Backend

1. **Feature slices.** Each business area lives in `app/modules/<area>/`:
   - `router.py`: HTTP only. It parses input, calls the service and maps errors to status codes.
   - `service.py`: business rules and SQL. It takes a `sqlite3.Connection` and knows nothing about HTTP.
   - `schemas.py`: Pydantic response models.
2. **Routers** are included under the `/api` router in `app/main.py`, never directly on `app`.
3. **Thin handlers.** A router function holds no business rules and no SQL.
4. **Parameterised SQL only.** Values are always bound with `?`. They are never formatted into SQL text. Table and column names come from the catalogue in `app/db/olist.py`, never from user input.
5. **Database access** goes only through the `get_db` dependency. No module opens its own connection while serving a request.
6. **Rules are enforced on the server.** Validation, limits and (once identity exists) access and visibility rules live in the API. The frontend may repeat a check to help the user, but it is never the only check.
7. **Error shape.** An error the project raises itself returns `{"detail": {"code": "<CODE>", "message": "<text>"}}`, with:
   - 422 for invalid input
   - 503 for unavailable data or services

   The existing shape and status codes are preserved. Changing one is a contract change and needs spec approval.
8. **Configuration and secrets** come from the environment, read in `app/core/config.py`. Secrets are never committed. `.env` stays gitignored.

### 3.3 Frontend

1. Each feature lives in `src/features/<area>/`. Code shared between features lives in `src/components`, `src/hooks`, `src/api` and `src/styles`.
2. **One API module per feature** (for example `features/orders/api.ts`) is the only code that calls `fetch`. It uses relative `/api/...` URLs and never hard-codes a host.
3. Components act on typed error kinds, never on HTTP status codes or server `message` text.
4. Every view that loads data handles its loading, empty, error and stale-response states.

### 3.4 LLM (OpenAI)

1. **Backend only.** OpenAI is called only from the API, through `app/core/llm.py` (`get_llm`, `chat_completion`, `get_llm_client`). The web app never calls OpenAI, and the API key never reaches the browser.
2. **Configured by environment.** The key comes from `OPENAI_API_KEY` and the model from `OPENAI_MODEL`. Neither is hard-coded in a feature. When the key is missing, the feature answers 503 and the rest of the application keeps working.
3. **Minimum data out.** A prompt carries only what the feature needs, preferably aggregates. Sending record-level data, or any new kind of data, to OpenAI must be stated in the spec and approved.
4. **Untrusted output.** LLM output is treated as untrusted input:
   - It is validated against a schema before use.
   - It is never executed as code or used as SQL.
   - It is never shown as fact without saying that it is AI-generated.
   - Any figure shown to the user comes from the database, not from the model.
5. **Tests never call the real API.** They use `app.dependency_overrides` or a fake client.
6. **Failure handling.** The spec defines what happens when OpenAI times out, refuses or is rate-limited, and what the user sees.

### 3.5 Identity

1. There is no authentication. A feature must not add real authentication, notifications or other external services unless an approved spec asks for them.
2. Until identity exists, a feature must say in its spec that it is visible to anyone who can reach the application, and the product owner must accept that.

## 4. Spec-driven workflow

### 4.1 Artifacts and owners

Each feature has one folder, `tasks/work/<ID>/`, holding three artifacts written in strict order:

| Artifact | Records | Drafted by | Approved by |
|---|---|---|---|
| `intent.md` | Problem, outcome, scope, acceptance examples, and its source (issue link) | Originator | Product owner |
| `spec.md` | Behaviour, contracts, design and constraints | Engineer | Technical lead |
| `plan.md` | Implementation steps, checks, and an Acceptance-to-evidence map | Engineer | Technical reviewer |

`tasks/work/` is the only home for feature artifacts. There is no separate `specs/` or `plans/` folder.

### 4.2 Gate rule

1. An artifact is drafted only after the previous one in the same folder has been explicitly approved by its named approver.
2. Code is written only after `plan.md` is approved.
3. Each approval is recorded in the artifact itself, with the decision, the approver's name and the date. An unticked box, a blank approver or a status change alone is not an approval.
4. **An agent never approves.** An agent never sets an approved status, never fills in an approver or a decision, and never assumes an approval that was not actually given.

### 4.3 Artifact content

1. **Intent** says *what* and *why* only. It contains no design, technology or code.
2. **Spec** traces every behaviour to the intent. It states its API contracts, error codes and authorization stance (including "none, by decision"). When it uses the LLM, it states which data goes to OpenAI.
3. **Plan** maps every acceptance example to evidence: a named test, a check or a manual step. Error cases and denied or invalid actions are included.
4. **Scope.** A change stays within its feature's approved scope. Work outside that scope goes in its own feature folder or as an open question. It is never slipped into the current diff.
5. **Changes go back upstream.** A change to scope, a rule or an acceptance example goes back to the artifact that owns it, and that artifact is re-approved.

### 4.4 Completion checks

Before a change is called done, the author:

1. Runs the API tests, the web tests, the typecheck and the web build, and reports the actual results, failures included.
2. Runs the linter too, once one exists. Until then the check is skipped and the report says so.
3. Confirms every row of the plan's Acceptance-to-evidence map has passing evidence.
4. Reads the full diff for unrelated changes, secrets, debug code and unparameterised SQL.

### 4.5 Review and feedback

1. Every diff is reviewed against its plan's Acceptance-to-evidence map, not by an ad hoc read-through. Invocation details for review tools belong in `CLAUDE.md`, not here.
2. A finding goes back to the earliest decision that is wrong:
   - a defect in the code goes back to the diff
   - an unsuitable approach goes back to `plan.md`
   - unclear or wrong behaviour goes back to `spec.md`
   - wrong scope goes back to `intent.md`

   The artifact records which stage each finding was sent back to.

### 4.6 Records

1. Decisions, approvals, exceptions and their reviewers are written into the artifacts (or a short note beside them). These records carry decisions between sessions. A decision is never rebuilt from chat history.
2. An exception to this constitution records:
   - the rule
   - the reason
   - who approved it
   - the date
   - when it ends

   An approval is never invented.

## 5. Open Questions

These rules apply at every stage: intent, spec, plan and implementation.

1. **Never guess.** If anything is unclear, missing or conflicting, the agent must not guess or make assumptions. It must stop and raise an open question.
2. **Every artifact has a section.** Every `intent.md`, `spec.md` and `plan.md` must have an "Open Questions" section. Each question must record:

   | Field | Content |
   |---|---|
   | ID | `OQ-01`, `OQ-02`, … numbered within the document |
   | Question | The question itself |
   | Why it matters | What it blocks |
   | Blocking | `blocking`, or `non-blocking` with a reason (rule 7) |
   | Raised by / date | Who raised it, and when |
   | Owner | Who must answer it |
   | Status | `open`, `answered` or `closed` |
   | Answer / date answered | The owner's answer, and when it was given |

3. **Gate.** A document with an open blocking question must not move to the next stage until every blocking question is answered:
   - `intent.md` cannot move to `spec.md`.
   - `spec.md` cannot be approved or move to `plan.md`.
   - `plan.md` cannot move to implementation.
4. **Status.** A document with an open blocking question must have its status set to `on-hold` (or `in-review`). Its status changes back only after the questions are answered.
5. **During implementation.** If a question comes up during implementation, the agent must:
   1. stop work on the affected task
   2. add the question to the related `spec.md` or `plan.md`
   3. wait for an answer

   Work on unaffected tasks may continue.
6. **Recording answers.** An answer comes from the question's owner. The agent never answers or closes a question on its own authority (§4.2). When a question is answered:
   - the answer must be recorded in the document
   - the related sections must be updated
   - the document's version number must be increased, and its `last_updated` date updated
7. **Non-blocking questions.** A question may be marked `non-blocking` with a reason, and the stage can then continue. It must still be resolved before the feature is marked done.
