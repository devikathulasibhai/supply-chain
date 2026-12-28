# Architecture (draft for review)

**Status:** draft, for review. Part A describes the code as it is today. Part B holds recommendations, which are not implemented.

**Labels**, as in [domain.md](domain.md):

- **Confirmed**: verified against the code, or by running it.
- **Inference**: a reasonable reading of structure or names that the code doesn't actually do.
- **Open question**: needs a decision; the code gives no answer.

Evidence is cited as `path` or `path: symbol`. Paths are relative to the repo root.

> **Correction to the brief.** The brief asked for a request flow "from React through Express to SQLite" and a trace of a request-list or request-detail call. None of those exist:
>
> - **Confirmed:** There is no Express. The backend is Python FastAPI (`apps/api/pyproject.toml`), and no JavaScript file and no `package-lock.json` entry mentions `express`.
> - **Confirmed:** There is no SQLite and no other database code. `apps/api/app/db/session.py` and `apps/api/app/core/config.py` are empty, and nothing in the source mentions `sqlite`.
> - **Confirmed:** There is no "request" resource. The API publishes exactly one route, `GET /api/health`; its OpenAPI schema lists only that path, and `GET /api/requests` returns "not found".
>
> This document therefore describes the real stack and traces the only call that exists, the health check (§A4).

---

## Part A: Current architecture

### A1. Stack

| Layer | Technology | Evidence | Label |
|---|---|---|---|
| Frontend | React 19, plain JSX (no TypeScript) | `apps/web/package.json` (`react`, `react-dom` ^19.3.1); `apps/web/src/main.jsx` | Confirmed |
| Frontend build/dev server | Vite 8 with `@vitejs/plugin-react` | `apps/web/package.json`; `apps/web/vite.config.js` | Confirmed |
| Backend | FastAPI on Python ≥ 3.12 | `apps/api/pyproject.toml` (`requires-python`, `fastapi>=0.168`) | Confirmed |
| Backend server | Uvicorn (ASGI) | `apps/api/pyproject.toml` (`uvicorn[standard]`); root `package.json` script `dev:api` | Confirmed |
| Python dependency tool | uv, with `package = false` (the API is not installed as a package) | `apps/api/pyproject.toml` `[tool.uv]`; root `package.json` `dev:api` uses `uv run` | Confirmed |
| JS dependency tool | npm workspaces | root `package.json` `workspaces: ["apps/web"]`; `package-lock.json` | Confirmed |
| Database | None | `apps/api/app/db/session.py` (empty); `apps/api/migrations/` holds only `.gitkeep` | Confirmed |
| Database (intended) | Possibly a file-based database such as SQLite | `.gitignore` ignores `*.db`. That is the only hint. | Inference |

### A2. Repository structure

- **Confirmed:** This is a monorepo with two apps. `apps/web` is the only npm workspace. `apps/api` is outside npm and is managed by uv (root `package.json`).
- **Confirmed:** The backend is split by business area. `apps/api/app/modules/{products,suppliers,inventory,orders,shipments}/` each contain `models.py`, `schemas.py`, `service.py` and `router.py`. All of these files are empty (0 bytes).
- **Confirmed:** The frontend mirrors these areas in `apps/web/src/features/{same five}/`. Each folder holds only `.gitkeep`.
- **Confirmed:** Shared-code folders exist but are empty: `apps/api/app/core/` and `apps/api/app/db/` (empty `.py` files), and `apps/web/src/{api,components,hooks,pages,styles}/` (`.gitkeep` only).
- **Confirmed:** `infra/docker/`, `.github/workflows/`, `scripts/`, `apps/api/tests/` and `apps/web/tests/` contain only placeholders. `apps/api/tests/__init__.py` is empty.
- **Inference:** The parallel layout suggests each business area is meant to be built as a slice across both apps: `router.py` for HTTP, `service.py` for logic, `models.py` for persistence and `schemas.py` for request/response shapes. These roles come from the file names only; no code shows them.

### A3. Responsibility boundaries

- **Confirmed:** All backend routes are meant to sit under `/api`. `apps/api/app/main.py` creates `api = APIRouter(prefix="/api")`, includes it with `app.include_router(api)`, and its comment says each module's router should be included there.
- **Confirmed:** No module router is included yet. `apps/api/app/main.py` includes only `api`, and the module `router.py` files are empty.
- **Confirmed:** The frontend makes no API calls. `apps/web/src/App.jsx: App` returns a static `<h1>Supply Chain</h1>`, and `apps/web/src/api/` is empty.
- **Confirmed:** The frontend reaches the backend through a dev-server proxy. `apps/web/vite.config.js` sets `server.proxy["/api"] = "http://localhost:8000"`.
- **Inference:** Frontend code is meant to call relative `/api/...` URLs and let the proxy forward them, rather than hard-coding the backend host. This follows from the proxy and the comment in `main.py`.

### A4. Request flow: the one real call (`GET /api/health`)

There is no request list or detail call to trace. This is the only end-to-end path in the code. **Confirmed** by running it: `GET http://localhost:5174/api/health` and `GET http://localhost:8000/api/health` both returned `{"status":"ok"}`.

1. **Confirmed:** A client, such as a browser, curl or future React code, sends `GET /api/health` to the Vite dev server. React does not make this call today (see A3).
2. **Confirmed:** Vite matches the `/api` prefix and forwards the request unchanged to `http://localhost:8000` (`apps/web/vite.config.js` `server.proxy`).
3. **Confirmed:** Uvicorn receives the request and passes it to the ASGI app `app.main:app` (root `package.json` `dev:api`; module path `apps/api/app/main.py: app`).
4. **Confirmed:** FastAPI routes it through `api` (prefix `/api`) to `apps/api/app/main.py: health`.
5. **Confirmed:** `health()` returns `{"status": "ok"}` without touching any database, config or identity. FastAPI serialises it to JSON.
6. **Confirmed:** The response goes back through the proxy to the client.

```mermaid
flowchart LR
    C["Client (browser / curl)<br/>React makes no API calls yet"] -->|"GET /api/health"| V["Vite dev server<br/>apps/web/vite.config.js<br/>proxy /api → :8000"]
    V --> U["Uvicorn<br/>app.main:app"]
    U --> R["APIRouter prefix=/api<br/>apps/api/app/main.py"]
    R --> H["health()<br/>returns {status: ok}"]
    H -. "no database, no auth" .-> X[("none")]
```

- **Confirmed:** Any path that isn't registered, such as `/api/requests`, gets FastAPI's default "not found" response, because no other routes are registered.
- **Confirmed:** FastAPI's default `/docs` and `/openapi.json` are served on port 8000. `main.py` does not turn them off, and `/openapi.json` was fetched successfully.
- **Inference:** `/docs` is not reachable through the Vite port, because the proxy forwards only `/api`.

### A5. Identity and access enforcement

- **Confirmed:** None exists. `main.py` has no authentication, session, user or permission code and no middleware. `apps/api/pyproject.toml` declares no auth dependency, and `health()` takes no identity parameters.
- **Confirmed:** There is no simulated identity either: no test-user headers, fixtures or personas anywhere in the source.
- **Confirmed:** No CORS setup exists in `main.py`. Calls from the browser work in development only because the Vite proxy makes them same-origin.
- **Open question:** Where should identity be established (a gateway, FastAPI dependencies or middleware)? Should early versions use a simulated identity? See domain.md §3.

### A6. Database lifecycle

- **Confirmed:** There is no database lifecycle. Nothing connects, creates a schema, migrates, seeds or closes a database: `apps/api/app/db/session.py` is empty, `apps/api/migrations/` holds only `.gitkeep`, and `main.py` has no startup or shutdown (lifespan) handlers.
- **Confirmed:** There is no seed data or fixture file anywhere in the repo.
- **Confirmed:** There is no database driver or ORM dependency. `apps/api/pyproject.toml` lists only `fastapi` and `uvicorn[standard]`.
- **Inference:** The `migrations/` folder and the ignored `*.db` suggest a file-based database with migrations is planned. Which engine and which migration tool has not been decided in code.
- **Open question:** Which database and migration tool? Should the schema be created at startup or by an explicit migration command? Where does seed data come from?

### A7. Development versus production serving

**Development (Confirmed, by running it):**

- Backend: `npm run dev:api` runs `cd apps/api && uv run uvicorn app.main:app --reload` (root `package.json`). Uvicorn binds to `127.0.0.1:8000` by default, as its startup log shows, and reloads when files change.
- Frontend: `npm run dev:web` runs `vite` in `apps/web` on port 5173, or the next free port if 5173 is taken (`apps/web/package.json`). It serves `apps/web/index.html`, which loads `/src/main.jsx`.
- The two run as separate processes in separate terminals (README.md "Run").

**Production:**

- **Confirmed:** `npm run build:web` produces static files in `apps/web/dist/` (`index.html` plus a hashed JS bundle). It ran successfully. `dist/` is gitignored.
- **Confirmed:** Nothing serves `dist/` in production. `main.py` mounts no static files, and `infra/docker/` is empty.
- **Confirmed:** The Vite proxy exists only in the dev server (`server.proxy`). In a production build, `/api` calls would have nothing to forward them unless something else is set up.
- **Confirmed:** No production start command exists for the API. The only script uses `--reload`, which is a development setting.
- **Open question:** How will production serve the app? Options include FastAPI serving `dist/` itself, a reverse proxy in front of both, or separate hosting with CORS.

### A8. Verification commands that actually work

| Command | What it verifies | Label |
|---|---|---|
| `npm run build:web` | The frontend compiles and bundles. | Confirmed: ran with exit code 0. |
| `curl http://localhost:8000/api/health` (with `dev:api` running) | The API starts and routes `/api`. | Confirmed: returned `{"status":"ok"}`. |
| `curl http://localhost:5173/api/health` (with both servers running) | The dev proxy forwards to the API. Use whichever port Vite prints. | Confirmed: returned `{"status":"ok"}` via port 5174. |

- **Confirmed:** There is no automated test suite. `apps/api/tests/__init__.py` is empty, `apps/web/tests/` has only `.gitkeep`, and no test runner (pytest, Vitest, Jest) is a declared dependency. There is no `test` script in either `package.json`.
- **Confirmed:** FastAPI's `TestClient` cannot be used as things stand, because it needs `httpx`, which is not a declared dependency. Trying it failed with an install hint.
- **Confirmed:** There is no linter or formatter configured (no ESLint, Prettier, Ruff or similar config), and no `lint` script.
- **Confirmed:** There is no CI. `.github/workflows/` holds only `.gitkeep`.

---

## Part B: Recommendations (not implemented)

These are proposals for review. None of them exist in the code today.

1. **Add a test runner before the first feature.** For the API: pytest plus `httpx`, so `TestClient` works, starting with a test for `/api/health`. For the web: Vitest, which fits the existing Vite setup. Add `test` scripts so §A8 can name one command per app.
2. **Wire module routers under the existing `/api` router** in `main.py` as each business area is built. This keeps the dev proxy and any future production routing working with a single prefix.
3. **Decide the database and migration tool (Open question A6) before writing any `models.py`.** Put connection and session handling in `app/db/session.py` and settings in `app/core/config.py`, which is where the empty files already point.
4. **Decide the production serving model (Open question A7).** Add a non-reload production start command, and either serve `dist/` from FastAPI or document the reverse-proxy arrangement in `infra/`.
5. **Decide identity (Open question A5) before any endpoint that returns business data.** That way, visibility rules can be enforced on the server from the first endpoint rather than added later.
6. **Add a minimal CI workflow** once tests exist: install, build the web app and run both test suites.
