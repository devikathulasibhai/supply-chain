import sqlite3
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.db.session import get_db
from app.modules.demand import service
from app.modules.demand.schemas import CategoryDemand, DemandTrend

router = APIRouter(prefix="/demand", tags=["demand"])


@router.get("/trend", response_model=DemandTrend)
def demand_trend(
    db: Annotated[sqlite3.Connection, Depends(get_db)],
    start_from: Annotated[date | None, Query(alias="from")] = None,
) -> DemandTrend:
    """Units ordered per day up to the data date, the 28-day change and the clearest
    category increases and decreases (spec OV-07 §6.1).

    ``from`` (ISO date, optional) is the overview period's start. It only moves the
    chart's start earlier; the totals, the change and the lists never follow it.
    """
    try:
        return service.demand_trend(db, start_from)
    except service.DemandDataUnavailable as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": error.code, "message": error.message},
        ) from error


@router.get("/categories/{key}", response_model=CategoryDemand)
def category_demand(
    db: Annotated[sqlite3.Connection, Depends(get_db)],
    key: str,
) -> CategoryDemand:
    """One category's units per day for the 56 days ending on the data date (spec OV-07 §6.1).

    ``key`` is a stored category name, or ``uncategorised`` for products with no category.
    """
    try:
        return service.category_demand(db, key)
    except service.CategoryNotFound as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": error.code, "message": error.message},
        ) from error
    except service.CategoryDemandUnavailable as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": error.code, "message": error.message},
        ) from error
