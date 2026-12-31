import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.db.session import get_db
from app.modules.outlook import service
from app.modules.outlook.schemas import CategoryForecast, DemandAgentResult, Outlook

# Under /demand, beside OV-07's routes, as the issue names them (spec §13 OQ-01).
router = APIRouter(prefix="/demand/outlook", tags=["demand"])


@router.get("", response_model=Outlook)
def expected_demand(db: Annotated[sqlite3.Connection, Depends(get_db)]) -> Outlook:
    """The standard estimate of units for the 28 days after the data date, its range and
    its accuracy in past tests (spec OV-08 §6.1). Never uses the AI.
    """
    try:
        return service.outlook(db)
    except service.ExpectedDemandUnavailable as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": error.code, "message": error.message},
        ) from error


# The section's two filters; an empty value is "all". A state or category the data does not
# hold gives an empty table, never an error.
StateFilter = Annotated[str | None, Query(max_length=2, pattern="^[A-Za-z]{0,2}$")]
CategoryFilter = Annotated[str | None, Query(max_length=100)]


def _scope(customer_state: str | None, category: str | None) -> service.Scope:
    state = (customer_state or "").strip().upper() or None
    key = (category or "").strip() or None
    return service.Scope(customer_state=state, category=key)


@router.get("/categories", response_model=CategoryForecast)
def expected_demand_by_category(
    db: Annotated[sqlite3.Connection, Depends(get_db)],
    customer_state: StateFilter = None,
    category: CategoryFilter = None,
) -> CategoryForecast:
    """Units ordered and expected demand by category, and their totals, for the filters.

    Worked out by the server with the standard method; never uses the AI. The demand agent
    (POST /agent) answers with exactly these numbers.
    """
    try:
        return service.category_forecast(db, _scope(customer_state, category))
    except service.ExpectedDemandUnavailable as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": error.code, "message": error.message},
        ) from error


@router.post("/agent", response_model=DemandAgentResult)
def demand_agent(
    db: Annotated[sqlite3.Connection, Depends(get_db)],
    customer_state: StateFilter = None,
    category: CategoryFilter = None,
) -> DemandAgentResult:
    """The expected demand by category for the filters, with the demand agent's explanation
    (spec §6.1, §7.5). The numbers are always given, also when the AI fails (``status`` says
    so); nothing is saved and no stock is changed.
    """
    # Imported here so that GET and every other route never load the AI module (AC-127).
    from app.modules.outlook import agent

    try:
        return agent.explain_expected_demand(db, _scope(customer_state, category))
    except service.ExpectedDemandUnavailable as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": error.code, "message": error.message},
        ) from error
