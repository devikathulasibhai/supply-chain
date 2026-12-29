# Architecture (proposed revision, for review)

**Status:** proposed replacement for [architecture.md](architecture.md), for review. Part A describes the code as it is on 28 December 2026. Part B holds recommendations, which are not implemented. The current document stays as it is until this one is accepted or amended.

**Labels**, as in the domain guide ([domain.proposed.md](domain.proposed.md)):

- **Confirmed**: verified against the code, or by running it.
- **Inference**: a reasonable reading of structure or names that the code does not itself establish.
- **Open question**: needs a decision; the code gives no answer.

Evidence is cited as `path: symbol` or `path:line`. Paths are relative to the repository root.

## Why this revision

The current document describes the empty scaffold. Much of what it says is no longer true:

- **Database.** It says there is no database and no database code. The API now reads a SQLite file that an import command builds.
- **Tests.** It says there are no tests or test runners. There are now 105 API tests (pytest) and 58 web tests (Vitest).
- **Frontend.** It says the frontend is plain JSX that makes no API calls. It is now TypeScript and calls `GET /api/orders/volume`.
- **Routes.** It says only `GET /api/health` exists. Three more routes exist, and an OpenAI connection module has been added.

**Where this code lives.** All of these changes are on the branch `feature/OV-01-order-volumes`, 15 commits ahead of `main`. `main` still holds only the scaffold commit (`38c7e4a create monorepo`), so for `main` the old document is still accurate. This revision describes the feature branch, including the uncommitted layout change noted in A2.

> **Correction to the brief.** The brief asked for a request flow "from React through Express to SQLite" and a trace of a request-list or request-detail call.
>
> - **Confirmed:** There is no Express. The backend is Python FastAPI (`apps/api/pyproject.toml:5`). No JavaScript dependency or source file mentions `express`.
> - **Confirmed:** There is no "request" resource and no list or detail endpoint. The API registers exactly four paths: `/api/health`, `/api/dataset`, `/api/orders/volume` and `/api/orders/stages` (added by OV-02). The first three were checked against its live OpenAPI schema. `GET /api/requests` returns 404 "Not Found".
> - **Confirmed:** The SQLite part of the brief is correct.
>
> §A4 therefore traces `GET /api/orders/volume` from the browser to SQLite and back; `GET /api/orders/stages` follows the same path (end of §A4).

---

## Part A: Current architecture

### A1. Stack

| Layer | Technology | Evidence | Label |
|---|---|---|---|
| Frontend | React 19 with TypeScript (`strict`) | `apps/web/package.json` (`react`, `react-dom` ^19.3.1; `typescript` ^7.1.2); `apps/web/tsconfig.json` (`strict: true`); `apps/web/src/main.tsx` | Confirmed |
| Frontend build/dev server | Vite 8 with `@vitejs/plugin-react` | `apps/web/package.json`; `apps/web/vite.config.js` | Confirmed |
| Frontend tests | Vitest 5 in jsdom, with Testing Library | `apps/web/package.json` (`vitest`, `jsdom`, `@testing-library/react`); `apps/web/vite.config.js` (`test.environment: "jsdom"`) | Confirmed |
| Charting | None: the chart is hand-written SVG | `apps/web/package.json` has no chart library; `apps/web/src/features/orders/DailyOrdersChart.tsx` | Confirmed |
| Backend | FastAPI on Python ≥ 3.12 | `apps/api/pyproject.toml:4-5` | Confirmed |
| Backend server | Uvicorn (ASGI) | `apps/api/pyproject.toml:5`; root `package.json:9` (`dev:api`) | Confirmed |
| Backend tests | pytest, with `httpx` for FastAPI's `TestClient` | `apps/api/pyproject.toml:7-8` (dev group), `:13-15` (pytest config); `apps/api/tests/conftest.py: client` | Confirmed |
| Database | SQLite through Python's standard `sqlite3` module; no ORM, no driver dependency | `apps/api/app/db/session.py:1, :20`; `apps/api/app/db/importer.py`; `apps/api/pyproject.toml:5` (no ORM listed) | Confirmed |
| AI service client | OpenAI Python SDK | `apps/api/pyproject.toml:5` (`openai`); `apps/api/app/core/llm.py` | Confirmed |
| Settings | Environment variables, plus a repository-root `.env` read by `python-dotenv` | `apps/api/app/core/config.py:11` (`load_dotenv(..., override=False)`) | Confirmed |
| Python dependency tool | uv, with `package = false` (the API is not installed as a package) | `apps/api/pyproject.toml:10-11`; root `package.json:9, :11, :12` use `uv run` | Confirmed |
| JS dependency tool | npm workspaces; only `apps/web` is a workspace | root `package.json:4-6`; `package-lock.json` | Confirmed |

### A2. Repository structure

- **Confirmed:** The repository is a monorepo with two apps.
  - `apps/web` is the only npm workspace (root `package.json:4-6`).
  - `apps/api` sits outside npm and is managed by uv (`apps/api/pyproject.toml`).
  - Python imports are rooted at `apps/api`, for example `app.main` (`apps/api/pyproject.toml:15`, `pythonpath = ["."]`).
- **Confirmed:** The backend is split by business area under `apps/api/app/modules/{products,suppliers,inventory,orders,shipments}/`. Each area has `models.py`, `schemas.py`, `service.py` and `router.py`.
  - Only `orders` has content: `router.py`, `schemas.py` and `service.py`. Its `models.py` is empty.
  - All four files in the other four areas are empty.
- **Confirmed:** Shared backend code lives in two places:
  - `apps/api/app/core/`: settings (`config.py`) and the OpenAI connection (`llm.py`).
  - `apps/api/app/db/`: the table catalogue (`olist.py`), the importer (`importer.py`), the read-only connection dependency (`session.py`) and the dataset status route (`router.py`).
- **Confirmed:** The frontend mirrors the business areas in `apps/web/src/features/`.
  - `orders/` holds `api.ts`, `OrderVolume.tsx`, `PeriodFields.tsx`, `DailyOrdersChart.tsx` and `FulfilmentStages.tsx` (OV-02).
  - `inventory/`, `products/`, `shipments/` and `suppliers/` hold only `.gitkeep`.
  - An extra `assistant/` folder is empty and untracked.
  - `src/pages/OverviewPage.tsx` holds the overview: the order-volume section, then the fulfilment-status section, which follows the period the first one shows.
- **Confirmed:** Several folders contain only placeholders: `infra/docker/`, `.github/workflows/`, `scripts/` and `apps/api/migrations/`.
- **Confirmed:** Data files are kept out of git (`.gitignore`): the raw CSVs in `data/raw/` and the built database (`*.db`, default `data/olist.db`).
- **Confirmed (uncommitted):** A styling change awaiting review adds three new files and wraps the page in a sidebar layout:
  - New: `apps/web/src/components/AppLayout.tsx`, `apps/web/src/styles/theme.css` and `apps/web/src/styles/app.css`.
  - `apps/web/src/App.tsx` wraps the page in `AppLayout`.
  - `apps/web/index.html` links the stylesheet.

  At the last commit, `App.tsx` renders the `<h1>` and `OverviewPage` directly, with no stylesheet.
- **Inference:** Each business area is meant to be built as a slice across both apps: `router.py` for HTTP, `service.py` for logic, `schemas.py` for response shapes, and `features/<area>/` for the UI. `orders` follows this pattern; the other areas have only file names.

### A3. Responsibility boundaries

- **Confirmed:** Every backend route sits under one `/api` router.
  - `apps/api/app/main.py:10` creates `api = APIRouter(prefix="/api")`.
  - `:18-19` include the dataset and orders routers.
  - `:20` includes `api` in the app.
- **Confirmed:** Responsibilities in the orders slice are split as follows:
  - **Router** (`apps/api/app/modules/orders/router.py: order_volume`): parses `start` and `end` as dates, gets a connection through `get_db`, calls the service, and turns service errors into HTTP 422 or 503 with `{"detail": {"code", "message"}}` (`:27-36`).
  - **Service** (`apps/api/app/modules/orders/service.py`): holds every business rule and all SQL:
    - period validation (`validate_period`, `:56`)
    - the default period (`resolve_periods`, `:75`)
    - counting (`count_by_day`, `:102`)
    - zero-filling (`daily_series`, `:122`)
    - the change percent (`change_percent`, `:131`)
    - assembling the result (`order_volume`, `:138`)

    It receives a `sqlite3.Connection` and knows nothing about HTTP.
  - **Schemas** (`apps/api/app/modules/orders/schemas.py`): Pydantic response models (`OrderVolume`, `Period`, `PreviousPeriod`, `DailyCount`).
- **Confirmed:** Database access goes only through `apps/api/app/db/session.py: get_db`, a FastAPI dependency that opens one read-only connection per request (`:20`) and closes it afterwards (`:22-25`). No other code opens the database while serving requests.
- **Confirmed:** On the frontend:
  - `apps/web/src/features/orders/api.ts` is the only code that talks to the API. It builds the URL (`:37, :46`), calls `fetch` (`:50`), and maps responses to data or to one of two error kinds (`:64-69`).
  - Components never read HTTP status codes or server messages. They only see the error kinds `start-after-end` and `unavailable` (`api.ts: OrderVolumeError`).
- **Confirmed:** The frontend calls the relative URL `/api/orders/volume` (`api.ts:37`) and never hard-codes the backend host. In development, Vite forwards `/api` to `http://localhost:8000` (`apps/web/vite.config.js`, `server.proxy`).
- **Confirmed:** `GET /api/dataset` (`apps/api/app/db/router.py: dataset_status`) reports which tables are loaded and how many rows each has. It is a technical status route that no UI calls.
- **Confirmed:** The OpenAI connection exists but nothing calls it. `apps/api/app/core/llm.py` defines `get_llm_client`, `get_llm` (a dependency that answers 503 when the key is missing) and `chat_completion`. No route imports them.

### A4. Request flow: `GET /api/orders/volume`

This is the first of the two calls the React app makes (the second, `GET /api/orders/stages`, is summarised after the diagram). Every step below is **Confirmed** by the code and by running it:
- `curl http://localhost:5174/api/orders/volume` returned `period` 2018-09-20 to 2018-10-17, `total` 8, `previous_total` 527 and `change_percent` −98.48.
- The automated tests cover each step (§A8).

1. **The component asks for data.** On mount, and whenever the chosen period changes, `apps/web/src/features/orders/OrderVolume.tsx: OrderVolume` runs an effect (`:26`).
   - The effect creates an `AbortController`, marks the section as loading (`:29`) and calls `fetchOrderVolume(requested, controller.signal)` (`:31`).
   - With no period chosen yet, `requested` is `undefined`, which means "use the default period".
2. **The request is built.** `apps/web/src/features/orders/api.ts: fetchOrderVolume` (`:45`) builds `/api/orders/volume`, adding `?start=…&end=…` only when a period was chosen (`:46`), and calls `fetch(url, { signal })` (`:50`).
3. **The dev server forwards it.** The browser sends the request to the Vite dev server, whose `/api` proxy forwards it unchanged to `http://localhost:8000` (`apps/web/vite.config.js`).
4. **Uvicorn hands it to FastAPI.** Uvicorn passes it to the ASGI app `app.main:app` (root `package.json:9`; `apps/api/app/main.py:6`). FastAPI matches `/api` (`main.py:10`) plus the orders router's `/orders` prefix (`apps/api/app/modules/orders/router.py:11`) plus `/volume` (`:14`).
5. **FastAPI resolves the inputs.**
   - It parses `start` and `end` as dates. A badly formed date is rejected here with FastAPI's standard 422 validation body, before any project code runs.
   - It runs `get_db` (`apps/api/app/db/session.py:9`). This answers 503 if the database file is missing (`:15-19`); otherwise it opens `data/olist.db`, or `DATABASE_PATH`, read-only (`:20`; path from `apps/api/app/core/config.py: database_path`).
6. **The router calls the service.** `router.py: order_volume` calls `service.order_volume(db, start, end)` (`service.py:138`), which runs four steps:
   1. `validate_period` (`:56`): both dates or neither, and start on or before end.
   2. `latest_order_date` (`:64`): `SELECT MAX(order_purchase_timestamp) FROM olist_orders` (`:67`). A missing table or no rows raises `OrderDataUnavailable`.
   3. `resolve_periods` (`:75`): with no dates given, the 28 days ending on that date; then the previous period of equal length.
   4. `count_by_day` (`:102`), run twice, once per period: a parameterised `SELECT substr(order_purchase_timestamp, 1, 10) AS day, COUNT(*) … WHERE order_purchase_timestamp >= ? AND order_purchase_timestamp < ? GROUP BY day` (`:111-114`). The existing index on `order_purchase_timestamp` serves this query (`apps/api/app/db/olist.py`, table `olist_orders`, `indexes`).

   It then builds the zero-filled `daily_series` (`:122`), takes the total as its sum, and computes `change_percent` (`:131`).
7. **The response goes back.**
   - On success, FastAPI serialises the `OrderVolume` model (`router.py:14`, `response_model`) to JSON, and `get_db` closes the connection (`session.py:24-25`).
   - On a service error, the router returns 422 or 503 with a code (`router.py:27-36`).
   - The response travels back through the proxy.
8. **The frontend uses the result.** `fetchOrderVolume` returns the parsed body on 2xx (`api.ts:64`). It throws `OrderVolumeError("start-after-end")` for 422 `PERIOD_START_AFTER_END` (`:65-66`) and `OrderVolumeError("unavailable")` for anything else, including network failures (`:53, :69`). An abort is rethrown unchanged (`:52`).
9. **The component updates.** `OrderVolume` stores the result and renders the figures, `PeriodFields` and `DailyOrdersChart`. If a newer period was chosen meanwhile, the effect's cleanup has already aborted this request and set `current = false` (`OrderVolume.tsx:28, :33`), so a late answer is ignored.

```mermaid
flowchart LR
    C["OrderVolume.tsx<br/>useEffect → fetchOrderVolume"] -->|"GET /api/orders/volume<br/>?start&end (optional)"| A["api.ts<br/>fetch(url, {signal})"]
    A --> V["Vite dev server<br/>proxy /api → :8000"]
    V --> U["Uvicorn → app.main:app<br/>APIRouter /api"]
    U --> R["orders/router.py<br/>order_volume()"]
    R -->|"Depends(get_db)"| G["db/session.py<br/>get_db(): read-only<br/>503 if file missing"]
    R --> S["orders/service.py<br/>validate → latest date →<br/>periods → count_by_day ×2"]
    S -->|"parameterised SELECT"| D[("data/olist.db<br/>olist_orders")]
    S -->|"OrderVolume"| R
    R -->|"200 JSON, or 422/503<br/>{detail: {code, message}}"| A
    A -->|"data, or start-after-end /<br/>unavailable error"| C
```

`GET /api/orders/stages` (OV-02) follows the same path: `OverviewPage` passes the period the order-volume section shows to `apps/web/src/features/orders/FulfilmentStages.tsx`, which calls `fetchFulfilmentStages` (`api.ts`) → `router.py: fulfilment_stages` → `service.stage_counts`. It reuses `validate_period`, `latest_order_date`, `resolve_periods` and the same purchase-date bounds, so its five stage counts add up to the order-volume total, and assigns each order one stage with a single parameterised `CASE` (canceled or unavailable → Cancelled; otherwise the furthest recorded date). **Confirmed** by `apps/api/tests/test_fulfilment_stages.py` and `apps/web/tests/fulfilment-stages.test.tsx`.

- **Confirmed:** Any unregistered path under `/api`, such as `/api/requests`, gets FastAPI's default 404 `{"detail":"Not Found"}`.
- **Confirmed:** FastAPI's `/docs` and `/openapi.json` are served on port 8000, because `main.py` does not turn them off.
- **Confirmed:** `/docs` is not reachable through the Vite port, because the proxy forwards only `/api`. Requesting `/docs` on the Vite port returns the app's own `index.html`.

### A5. Identity and access enforcement

- **Confirmed:** None exists. Nothing in the code identifies a user or decides what they may do:
  - `apps/api/app/main.py` has no authentication, session, user or permission code and no middleware.
  - `apps/api/pyproject.toml` declares no auth dependency.
  - Neither route takes an identity parameter.
- **Confirmed:** There is no simulated identity: no test-user headers, fixtures or personas in the source or the tests.
- **Confirmed:** No CORS setup exists in `main.py`. Calls from the browser work in development only because the Vite proxy makes them same-origin.
- **Confirmed:** In place of access control, the API cannot change data at all:
  - `get_db` opens the database with `mode=ro` (`apps/api/app/db/session.py:20`).
  - No route accepts a write (only `GET` routes are registered).
  - The only write path is the import command (§A6), which runs outside the web server.
- **Confirmed:** The order-volume and fulfilment-stage responses contain only counts and dates, with no order, customer or seller identifiers (`apps/api/app/modules/orders/schemas.py: OrderVolume`).
- **Open question:** Where should identity be established once it is needed: a gateway, FastAPI dependencies, or middleware? Should early versions use a simulated identity? (Domain guide §3.)

### A6. Database lifecycle

- **Confirmed: build.** The database is built by a separate command, not by the web server: `npm run data:import`, which runs `uv run python -m app.db.importer` in `apps/api` (root `package.json:11`), or `python -m app.db.importer` directly.
  - `apps/api/app/db/importer.py: import_olist` (`:90`) loads every CSV listed in `apps/api/app/db/olist.py: TABLES` from `data/raw/` (or `OLIST_RAW_DIR`) into a temporary file `<db>.tmp` (`:99-102`).
  - It creates each table and its indexes from the catalogue (`_create_table`, `:42`; `_create_indexes`, `:49`).
  - Only when every table has loaded does it swap the temporary file into place with `os.replace` (`:115`).
- **Confirmed: failure handling.**
  - A CSV whose header does not match the catalogue stops the import, deletes the temporary file (`:111`) and leaves the previous database in place.
  - A missing CSV is skipped with a warning (`importer.py: main`, `:134`).
  - With no CSVs at all, the import is an error.

  `apps/api/tests/test_olist_import.py` covers each case.
- **Confirmed: schema.** The schema is defined in code, as the table catalogue in `apps/api/app/db/olist.py: TABLES`. It holds 10 tables: 9 `olist_*` tables with the source's column names unchanged, plus `retail_store_inventory`. Each table's primary key and indexes are listed there. There are no migrations (`apps/api/migrations/` holds only `.gitkeep`). Every import rebuilds the whole database from scratch, so the schema changes only when the catalogue changes and the import is re-run.
- **Confirmed: runtime.** The web server never creates, migrates or writes the database.
  - `main.py` has no startup or shutdown (lifespan) handlers.
  - Each request opens its own read-only connection through `get_db` and closes it when the request ends (`session.py:20-25`).
  - The file location comes from `DATABASE_PATH`, defaulting to `data/olist.db` (`apps/api/app/core/config.py: database_path`).
- **Confirmed: missing data.**
  - If the database file is missing, every route that needs it answers 503 with a message telling you to run the import (`session.py:15-19`).
  - If the file exists but `olist_orders` is missing or empty, the orders service raises `OrderDataUnavailable`, which also becomes a 503 (`service.py: latest_order_date`).
- **Confirmed: data.** The raw CSVs are downloaded from Kaggle by hand and kept out of git (`.gitignore`). On 28 December 2026 the built database held 99,441 orders, with purchase dates from 2016-09-04 to 2018-10-17.
- **Confirmed: tests.** Tests never touch `data/olist.db`. They build small temporary SQLite files and point `DATABASE_PATH` at them (`apps/api/tests/test_order_volume.py: make_db`; `apps/api/tests/test_smoke.py: test_ac8_dataset_route_unchanged`).
- **Open question:** Will the application ever need data it writes itself? If so, it will need migrations, a writable connection and a decision on whether these live in the same SQLite file as the imported data.

### A7. Development versus production serving

**Development (Confirmed, by running it):**

- **Backend.** `npm run dev:api` runs `cd apps/api && uv run uvicorn app.main:app --reload` (root `package.json:9`). It binds to `127.0.0.1:8000` by default and reloads when files change.
  - **Confirmed:** `uv` is not installed on this machine, so `npm run dev:api` fails ("'uv' is not recognized"). The working alternative is `.venv/Scripts/python.exe -m uvicorn app.main:app --reload`, run from `apps/api`.
- **Frontend.** `npm run dev:web` runs `vite` in `apps/web` on port 5173, or the next free port; it used 5174 here because 5173 was taken. It serves `apps/web/index.html`, which loads `/src/main.tsx`.
- **Running both.** The two run as separate processes (README "Run").
- **Data.** The database must be built first with the import (§A6). Otherwise the order-volume section shows "Order volumes are not available right now."

**Production:**

- **Confirmed:** `npm run build:web` produces static files in `apps/web/dist/` (`index.html` plus hashed JS and CSS bundles). `dist/` is gitignored.
- **Confirmed:** Nothing serves `dist/` in production. `main.py` mounts no static files, and `infra/docker/` is empty.
- **Confirmed:** The Vite proxy exists only in the dev server (`server.proxy`). In a production build, the frontend's relative `/api/...` calls would have nothing to forward them unless something else is set up.
- **Confirmed:** There is no production start command for the API. The only script uses `--reload`, which is a development setting.
- **Confirmed:** There is no production location for the database. The import writes to the repository's `data/` folder by default, and `DATABASE_PATH` can point elsewhere.
- **Open question:** How will production serve the app: FastAPI serving `dist/` itself, a reverse proxy in front of both, or separate hosting with CORS? Where will the database file live, and who rebuilds it?

### A8. Verification commands

Results from running each command on 28 December 2026 on the feature branch, with the uncommitted layout change present.

| Command | Run from | What it verifies | Result |
|---|---|---|---|
| `.venv/Scripts/python.exe -m pytest -q` | `apps/api` | All API tests: the import, the dataset route, health, the order-volume service and endpoint, and the OpenAI connection (with a fake client) | **Confirmed:** 105 passed, 0 failed (including the OV-02 fulfilment-stage service and endpoint) |
| `npm run test:api` | repository root | The same tests, through uv | **Confirmed:** fails here: `uv` is not installed |
| `npm run test:web` | repository root | All web tests (`apps/web/tests/`) | **Confirmed:** 58 passed, 0 failed (3 files). `BR1` was scoped to the order-volume section (OV-01 plan §18 row 2). |
| `npm run typecheck` | repository root | TypeScript, including the tests (`tsc --noEmit`) | **Confirmed:** exit 0 |
| `npm run build:web` | repository root | The frontend compiles and bundles | **Confirmed:** succeeds |
| `npm run data:import` (or `.venv/Scripts/python.exe -m app.db.importer` from `apps/api`) | repository root | Rebuilds `data/olist.db` from `data/raw/` | **Confirmed** by the import tests. Not re-run for this document: it replaces the live database. |
| `curl http://localhost:8000/api/health` | anywhere, with the API running | The API starts and routes `/api` | **Confirmed:** `{"status":"ok"}` |
| `curl http://localhost:5174/api/orders/volume` | anywhere, with both servers running (use the port Vite prints) | The proxy, the API and the database end to end | **Confirmed:** 200 with the default period |

- **Confirmed:** There is no linter or formatter (no ESLint, Prettier, Ruff or similar config or dependency), and no `lint` script.
- **Confirmed:** There is no CI. `.github/workflows/` holds only `.gitkeep`, so none of these checks run automatically.
- **Confirmed:** The web tests stub `fetch`, and the API tests use temporary databases. Neither suite needs the servers or the real database. No test exercises the real Vite proxy.

---

## Part B: Recommendations (not implemented)

These are proposals for review. None of them exist in the code today.

1. **Make the documented commands work without uv, or install uv.** Today `npm run dev:api`, `npm run data:import` and `npm run test:api` all fail on a machine without uv, and the working alternative relies on a hand-made `.venv`. Either document uv as required (README already says so) and install it, or add `.venv`-based alternatives.
2. **Add a minimal CI workflow.** Install, then run the API tests, the web tests, the typecheck and the web build. All of them already run without servers or the real database (§A8), so CI needs no data. This would also meet the release check that currently cannot be met for lack of CI.
3. **Decide the production serving model** (Open question A7) before the first release. Add a non-reload start command, and either serve `dist/` from FastAPI under the same origin, which keeps relative `/api` URLs working, or document a reverse proxy in `infra/`. Decide where the database file lives and how it is rebuilt.
4. **Decide identity before any endpoint returns record-level data** (Open question A5), so visibility rules are enforced on the server from the start. Today's endpoints return only aggregate counts, which lowers the risk for now.
5. **Keep the import as the only writer.** If the app ever needs its own data (Open question A6), use a separate database or table set with migrations, rather than writing into the imported snapshot, which the import rebuilds from scratch.
6. **Add a linter and formatter** (for example Ruff for the API and ESLint for the web), so style is checked the same way in CI and locally.
7. **Merge or retire the old architecture document** once this revision is accepted, and note in it which branch it describes, until the feature branch reaches `main`.
