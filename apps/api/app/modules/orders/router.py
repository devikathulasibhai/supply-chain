import sqlite3
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.db.session import get_db
from app.modules.orders import service
from app.modules.orders.schemas import OrderVolume

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("/volume", response_model=OrderVolume)
def order_volume(
    db: Annotated[sqlite3.Connection, Depends(get_db)],
    start: date | None = None,
    end: date | None = None,
) -> OrderVolume:
    """Orders placed per day in a period, with the total and the change from the previous period.

    Give both start and end (ISO dates, inclusive), or neither for the 28 days ending on the
    latest order date.
    """
    try:
        return service.order_volume(db, start, end)
    except (service.PeriodIncomplete, service.PeriodStartAfterEnd) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": error.code, "message": error.message},
        ) from error
    except service.OrderDataUnavailable as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": error.code, "message": error.message},
        ) from error
