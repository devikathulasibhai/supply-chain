from fastapi import APIRouter, FastAPI

app = FastAPI(title="Supply Chain API")

# All routes live under /api so the Vite dev proxy (apps/web/vite.config.js)
# forwards them unchanged. Include each module's router here as it is built.
api = APIRouter(prefix="/api")


@api.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(api)
