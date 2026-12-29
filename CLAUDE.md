# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project state

This is an early scaffold. Most files are empty placeholders (`.gitkeep`, or empty `.py` module files). There is no database, test, lint or CI setup yet (`.github/workflows`, `infra/docker`, `migrations`, `tests` are all empty). Don't assume a library or convention exists until it is added. Working endpoints: `GET /api/health`, `GET /api/dataset`, `GET /api/orders/volume`, `GET /api/orders/stages`, `GET /api/risks/orders` (at-risk orders, scored as of a fixed data date of 30 June 2018; page `/risks/orders`) and `GET /api/risks/summary` (their counts by level and by risk, plus the orders already overdue on that date; the overview's "Orders at risk" card links to the breakdown page `/risks`). Each at-risk order carries `reasons`: one plain-language sentence per matched rule, written on the server in `app/modules/risks/reasons.py` (no AI), so every screen shows the same wording.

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

## Architecture

npm-workspaces monorepo with two apps:

- `apps/api`: Python 3.12 FastAPI backend. Dependencies live in `apps/api/pyproject.toml` (uv, `package = false`, so it is not installed as a package; imports are rooted at `apps/api`, e.g. `app.main`).
- `apps/web`: React 19 + Vite frontend (TypeScript, `strict`). It is the only npm workspace; the API is not part of the npm workspace.

**How the two connect:** every backend route is mounted under an `/api` prefix via the `APIRouter` in `apps/api/app/main.py`. The Vite dev server proxies `/api` to `http://localhost:8000` (`apps/web/vite.config.js`), so frontend code should call relative `/api/...` URLs and never hard-code the backend host. New routers must be included under that `/api` router, not on `app` directly, or the proxy won't forward them.

**Feature-sliced by business area:** each domain (`products`, `suppliers`, `inventory`, `orders`, `shipments`) has a backend folder `apps/api/app/modules/<area>/` with `models.py`, `schemas.py`, `service.py`, `router.py`, and a matching frontend folder `apps/web/src/features/<area>/`. Add new areas the same way on both sides. Module routers are not yet included in `main.py`; wire each one into the `/api` router as it is built.

Shared backend code goes in `app/core` (`config.py`, settings) and `app/db` (`session.py`, DB session).

**Data:** the Kaggle Olist Brazilian E-Commerce dataset is loaded into SQLite (`data/olist.db`, stdlib `sqlite3`, no ORM) by `app/db/importer.py` from the CSVs in `data/raw/` (both gitignored). `app/db/olist.py` lists the tables: one `olist_*` table per CSV, with the source's column names kept unchanged. Routes get a read-only connection through the `get_db` dependency in `app/db/session.py`. `GET /api/dataset` reports which tables are loaded. Frontend shared code has placeholder folders `src/api`, `src/components`, `src/hooks`, `src/pages`, `src/styles`.

`.env` and `*.db` files are gitignored.
