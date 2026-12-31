from fastapi import APIRouter, Depends, FastAPI

from app.db.router import router as dataset_router
from app.modules.auth.router import require_session
from app.modules.auth.router import router as auth_router
from app.modules.chat.router import router as chat_router
from app.modules.demand.router import router as demand_router
from app.modules.inventory.router import router as inventory_router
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


# Open to everyone: health (above) and signing in.
api.include_router(auth_router)

# Every other route needs a signed-in session when sign-in is on (app/core/auth.py).
# Include new module routers here, on `protected`, not on `api`.
protected = APIRouter(dependencies=[Depends(require_session)])
protected.include_router(dataset_router)
protected.include_router(orders_router)
protected.include_router(risks_router)
protected.include_router(investigations_router)
protected.include_router(demand_router)
protected.include_router(outlook_router)
protected.include_router(inventory_router)
protected.include_router(chat_router)
api.include_router(protected)
app.include_router(api)
