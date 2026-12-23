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

## Data: Olist Brazilian E-Commerce dataset

The API reads the Kaggle [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
from a local SQLite file, `data/olist.db`. The raw files and the database are gitignored, so each developer
builds their own copy:

1. Download the dataset from Kaggle (needs a free Kaggle account) and unzip its 9 CSVs into `data/raw/`.
   With the Kaggle CLI: `kaggle datasets download olistbr/brazilian-ecommerce -p data/raw --unzip`.
2. Run `npm run data:import`. This rebuilds `data/olist.db` from scratch. Missing CSVs are skipped with a warning.
3. Check what loaded: `GET /api/dataset` lists each table and its row count (it returns 503 if the database is missing).

Each CSV becomes one `olist_*` table, with the source's column names left unchanged. Set `DATABASE_PATH` or
`OLIST_RAW_DIR` to use other locations.
