# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project state

This is an early scaffold. Most files are empty placeholders (`.gitkeep`, or empty `.py` module files). There is no database, test, lint or CI setup yet (`.github/workflows` and `infra/docker` are empty). Don't assume a library or convention exists until it is added. Working endpoints: `GET /api/health`, `GET /api/dataset`, `GET /api/orders/volume`, `GET /api/orders/stages`, `GET /api/risks/orders` (at-risk orders, scored as of a fixed data date of 30 June 2018; page `/risks/orders`) and `GET /api/risks/summary` (their counts by level and by risk, plus the orders already overdue on that date; the overview's "Orders at risk" card links to the breakdown page `/risks`). Each at-risk order carries `reasons`: one plain-language sentence per matched rule, written on the server in `app/modules/risks/reasons.py` (no AI), so every screen shows the same wording. `GET /api/risks/orders/{order_id}/review-evidence` gives one at-risk order's evidence from past reviews of its seller or region: up to 5 reviews with a translation and a 2–3 sentence summary, both AI-generated and checked on the server (`app/modules/reviews/`). It is asked for only when "Show review evidence" is selected in an order's expanded row, and answers 503 "Review evidence is not available right now" with no OpenAI key or no review index; the rest of the list never uses AI. For a High order only, `POST /api/risks/orders/{order_id}/investigation` (the "Investigate" button in the expanded row) runs an AI agent, built as a LangGraph graph over LangChain's `ChatOpenAI` (from `llm.chat_model`, Chat Completions only, LangSmith tracing always off), that may make up to 6 read-only, argument-free lookups (`app/modules/investigations/`; the fifth, `get_delivery_complaints`, counts how many of the seller's past low-score review comments a Weaviate Cloud search finds about delivery problems and gives those comments to the AI only, never to the screen, and reads "Not available" when Weaviate is not set up or fails, without failing the investigation) and suggests one to three next steps, each with a reason and figures taken from the data, labelled AI-generated and checked on the server; it answers 422 `ORDER_NOT_HIGH` for other orders and 503 "AI suggestions are not available right now" when the AI fails or there is no key. Suggestions are only held in memory; `POST /api/risks/orders/{order_id}/decisions` records a person's approve, edit or reject. Nothing is sent to anyone and no order is changed. `GET /api/demand/trend` (the overview's demand section, `app/modules/demand/`) gives units ordered per day up to the same 30 June 2018 data date, the last 28 days against the 28 before, and the clearest category increases and decreases (at least 20 units, at least 15% and an exact chance test under 1 in 20; at most five each way). Its optional `from` moves only the chart's start, and never before the first recorded order day (4 September 2016; `chart_start_limited` says when it was held there). `GET /api/demand/categories/{key}` (page `/demand/categories/<key>`; key = the stored category name, or `uncategorised`) gives one category's 56 days, and answers 422 `CATEGORY_NOT_FOUND` for an unknown key. Demand counts each order item as one unit on its purchase day, cancelled orders included.

## Commands

Run from the repo root. Needs Node 22+ and [uv](https://docs.astral.sh/uv/).

```
npm install          # installs the web workspace
npm run dev:api      # FastAPI with reload, http://localhost:8000 (docs at /docs)
npm run dev:web      # Vite dev server, http://localhost:5173
npm run build:web    # production build to apps/web/dist
npm run data:import  # rebuild data/olist.db from the Olist CSVs in data/raw
```

`dev:api` runs `uv run uvicorn app.main:app --reload` inside `apps/api`. If uv is not available, use a venv in `apps/api/.venv` (already gitignored): `pip install fastapi "uvicorn[standard]"` and then `python -m uvicorn app.main:app --reload` from `apps/api`.

`python -m app.modules.risks.evaluate` (from `apps/api`) checks the at-risk rules against what happened later: it scores 11 past month-ends and prints the late rate for each risk level. It reads the database named by `DATABASE_PATH` (default `data/olist.db`) and takes about 40 s.

`python -m app.modules.reviews.index` (from `apps/api`) builds the review index used by review evidence: it reads `DATABASE_PATH` read-only, screens the review comments, embeds them with OpenAI and writes `REVIEW_INDEX_PATH` (default `data/review-index.db`, gitignored as `*.db`), replacing an older index only on success. It sends the screened comments to OpenAI, so it needs `OPENAI_API_KEY` and costs money; the embedding model is `OPENAI_EMBEDDING_MODEL` (default `text-embedding-3-small`). Rebuild it after `npm run data:import`.

`python -m app.modules.investigations.complaints_index` (from `apps/api`) builds the Weaviate Cloud collection used by `get_delivery_complaints`: it reads `DATABASE_PATH` read-only, screens the review comments the same way, embeds them with OpenAI, then deletes and recreates only the collection `WEAVIATE_COLLECTION` (default `DeliveryComplaintReviews`) and writes one object per review (review ID, score, answer date, screened comment, vector; no seller or order ID). It sends the screened comments to OpenAI and to Weaviate Cloud, so it needs `OPENAI_API_KEY`, `WEAVIATE_URL` (must be `https://`) and `WEAVIATE_API_KEY`, and costs money; if it fails after the delete, the half-built collection is deleted and the lookup reads "Not available" until a rebuild. Weaviate is reached only through `app/core/weaviate.py`. Rebuild it after `npm run data:import`.

## Architecture

npm-workspaces monorepo with two apps:

- `apps/api`: Python 3.12 FastAPI backend. Dependencies live in `apps/api/pyproject.toml` (uv, `package = false`, so it is not installed as a package; imports are rooted at `apps/api`, e.g. `app.main`).
- `apps/web`: React 19 + Vite frontend (TypeScript, `strict`). It is the only npm workspace; the API is not part of the npm workspace.

**How the two connect:** every backend route is mounted under an `/api` prefix via the `APIRouter` in `apps/api/app/main.py`. The Vite dev server proxies `/api` to `http://localhost:8000` (`apps/web/vite.config.js`), so frontend code should call relative `/api/...` URLs and never hard-code the backend host. New routers must be included under that `/api` router, not on `app` directly, or the proxy won't forward them.

**Feature-sliced by business area:** each domain (`products`, `suppliers`, `inventory`, `orders`, `shipments`, and `demand`, added by OV-07) has a backend folder `apps/api/app/modules/<area>/` with `models.py`, `schemas.py`, `service.py`, `router.py`, and a matching frontend folder `apps/web/src/features/<area>/`. Add new areas the same way on both sides. Module routers are not yet included in `main.py`; wire each one into the `/api` router as it is built.

Shared backend code goes in `app/core` (`config.py`, settings) and `app/db` (`session.py`, DB session).

**Data:** the Kaggle Olist Brazilian E-Commerce dataset is loaded into SQLite (`data/olist.db`, stdlib `sqlite3`, no ORM) by `app/db/importer.py` from the CSVs in `data/raw/` (both gitignored). `app/db/olist.py` lists the tables: one `olist_*` table per CSV, with the source's column names kept unchanged. Routes get a read-only connection through the `get_db` dependency in `app/db/session.py`. The only data the app writes is DR-07's decision store, a separate SQLite file at `DECISIONS_DB_PATH` (default `data/decisions.db`, gitignored as `*.db`), reached only through `get_decisions_db` and written only by `app/modules/investigations/decisions.py`; it is created on the first decision and migrated from the numbered SQL files in `apps/api/migrations/decisions/` (`PRAGMA user_version`). Deleting it loses saved decisions only; `npm run data:import` never touches it. `GET /api/dataset` reports which tables are loaded. Frontend shared code has placeholder folders `src/api`, `src/components`, `src/hooks`, `src/pages`, `src/styles`.

`.env` and `*.db` files are gitignored.
