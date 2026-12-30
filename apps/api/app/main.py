from fastapi import APIRouter, FastAPI

from app.db.router import router as dataset_router
from app.modules.chat.router import router as chat_router
from app.modules.demand.router import router as demand_router
from app.modules.investigations.router import router as investigations_router
from app.modules.orders.router import router as orders_router
from app.modules.outlook.router import router as outlook_router
from app.modules.risks.router import router as risks_router

app = FastAPI(title="Supply Chain API")

# All routes live under /api so the Vite dev proxy (apps/web/vite.config.js)
# forwards them unchanged. Include each module's router here as it is built.
api = APIRouter(prefix="/api")


@api.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


api.include_router(dataset_router)
api.include_router(orders_router)
api.include_router(risks_router)
api.include_router(investigations_router)
api.include_router(demand_router)
api.include_router(outlook_router)
api.include_router(chat_router)
app.include_router(api)
