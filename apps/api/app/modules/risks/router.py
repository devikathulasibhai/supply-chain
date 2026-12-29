import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.db.session import get_db
from app.modules.reviews import evidence
from app.modules.risks import service
from app.modules.risks.schemas import AtRiskOrders, Level, ReviewEvidence, RiskSummary, RuleCode

router = APIRouter(prefix="/risks", tags=["risks"])


@router.get("/orders", response_model=AtRiskOrders)
def at_risk_orders(
    db: Annotated[sqlite3.Connection, Depends(get_db)],
    level: Level | None = None,
    risk: RuleCode | None = None,
    category: str | None = None,
    seller: str | None = None,
    seller_state: str | None = None,
    customer_state: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
) -> AtRiskOrders:
    """Open orders at risk of late delivery on the fixed data date, ranked (spec OV-04 #55 §6.1).

    Every filter is optional and they combine. The data date cannot be changed (intent BR21).
    """
    filters = service.Filters(
        level=level,
        risk=risk,
        category=category,
        seller=seller,
        seller_state=seller_state,
        customer_state=customer_state,
    )
    try:
        return service.at_risk_orders(db, filters, page)
    except service.RiskDataUnavailable as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": error.code, "message": error.message},
        ) from error


@router.get("/summary", response_model=RiskSummary)
def risk_summary(db: Annotated[sqlite3.Connection, Depends(get_db)]) -> RiskSummary:
    """Counts of the at-risk orders on the fixed data date, by level and by risk (spec OV-13 #57 §6.1).

    Takes no parameters: the data date cannot be changed (OV-04 intent BR21).
    """
    try:
        return service.risk_summary(db)
    except service.RiskDataUnavailable as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": error.code, "message": error.message},
        ) from error


@router.get("/orders/{order_id}/review-evidence", response_model=ReviewEvidence)
def order_review_evidence(
    order_id: str, db: Annotated[sqlite3.Connection, Depends(get_db)]
) -> ReviewEvidence:
    """What past customers of the order's seller or region said, with sources (spec DR-06 #58 §6.1).

    Asked for on request only. Takes no query parameters: the data date cannot be changed.
    """
    try:
        return evidence.review_evidence(db, order_id)
    except evidence.OrderNotAtRisk as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": error.code, "message": error.message},
        ) from error
    except (evidence.ReviewEvidenceUnavailable, service.RiskDataUnavailable) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": error.code, "message": error.message},
        ) from error
