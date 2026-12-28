import sqlite3
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.db.session import get_db
from app.modules.orders import service
from app.modules.orders.schemas import DeliveryPerformance, FulfilmentStages, OrderVolume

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


@router.get("/stages", response_model=FulfilmentStages)
def fulfilment_stages(
    db: Annotated[sqlite3.Connection, Depends(get_db)],
    start: date | None = None,
    end: date | None = None,
) -> FulfilmentStages:
    """Orders placed in a period, by fulfilment stage at the end of the data (spec OV-02 §6.1).

    The period works as for /orders/volume: both start and end (ISO dates, inclusive), or neither
    for the 28 days ending on the latest order date. The stage counts add up to its total.
    """
    try:
        return service.stage_counts(db, start, end)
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


@router.get("/delivery", response_model=DeliveryPerformance)
def delivery_performance(
    db: Annotated[sqlite3.Connection, Depends(get_db)],
    start: date | None = None,
    end: date | None = None,
) -> DeliveryPerformance:
    """Orders delivered on time and late in a period, and open orders past their promise (spec OV-03 §6.1).

    The period works as for /orders/volume and applies to the delivered figures only. The open
    figures cover every open order, measured on the latest order date.
    """
    try:
        return service.delivery_performance(db, start, end)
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
