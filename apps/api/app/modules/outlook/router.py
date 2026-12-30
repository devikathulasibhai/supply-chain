import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.db.session import get_db
from app.modules.outlook import service
from app.modules.outlook.schemas import DemandAgentResult, Outlook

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


@router.post("/agent", response_model=DemandAgentResult)
def demand_agent(db: Annotated[sqlite3.Connection, Depends(get_db)]) -> DemandAgentResult:
    """The demand agent's estimate for the same 28 days, checked on the server (spec §6.1,
    §7.5). Asked for on request only; nothing is saved and no stock is changed.
    """
    # Imported here so that GET and every other route never load the AI module (AC-127).
    from app.modules.outlook import agent

    try:
        return agent.run_demand_agent(db)
    except service.TooFewSales as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": error.code, "message": error.message},
        ) from error
    except (service.ExpectedDemandUnavailable, agent.DemandAgentUnavailable) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": error.code, "message": error.message},
        ) from error
