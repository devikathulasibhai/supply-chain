# Supply Chain

- `apps/api`: Python backend (FastAPI)
- `apps/web`: React frontend (Vite)
- `infra`: Docker and deployment files
- `docs`, `scripts`: documentation and helper scripts

## Run

Needs Node 22+ and [uv](https://docs.astral.sh/uv/).

```
npm install
npm run dev:api   # http://localhost:8000/docs
npm run dev:web   # http://localhost:5173 (in a second terminal)
```

Each business area has one folder in `apps/api/app/modules` and a matching one in
`apps/web/src/features`.
