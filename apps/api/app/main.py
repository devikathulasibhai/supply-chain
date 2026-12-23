from fastapi import APIRouter, FastAPI

from app.db.router import router as dataset_router

app = FastAPI(title="Supply Chain API")

# All routes live under /api so the Vite dev proxy (apps/web/vite.config.js)
# forwards them unchanged. Include each module's router here as it is built.
api = APIRouter(prefix="/api")


@api.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


api.include_router(dataset_router)
app.include_router(api)
