"""DR-07 routes (spec tasks/work/OV-04/DR-07/spec.md §6.1, §8). HTTP only: no SQL, no rules."""

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi import Path as PathParam

from app.db.session import get_db, get_decisions_db
from app.modules.investigations import agent
from app.modules.investigations.decisions import DecisionFailure, save_decision
from app.modules.investigations.schemas import Decision, DecisionRequest, Investigation
from app.modules.risks.service import RiskDataUnavailable

router = APIRouter(prefix="/risks/orders", tags=["investigations"])

OrderId = Annotated[str, PathParam(min_length=1, max_length=64)]


@router.post("/{order_id}/investigation", response_model=Investigation)
def investigate(
    order_id: OrderId, db: Annotated[sqlite3.Connection, Depends(get_db)]
) -> Investigation:
    """AI-generated next steps for one High order on the fixed data date (spec §6.1, §7).

    Asked for on request only. Nothing is sent to anyone and no order is changed; each
    suggestion waits for a person's decision.
    """
    try:
        return agent.investigate(db, order_id)
    except agent.OrderNotHigh as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": error.code, "message": error.message},
        ) from error
    except (agent.AISuggestionsUnavailable, RiskDataUnavailable) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": error.code, "message": error.message},
        ) from error


@router.post("/{order_id}/decisions", response_model=Decision)
def decide(
    order_id: OrderId,
    request: DecisionRequest,
    conn: Annotated[sqlite3.Connection, Depends(get_decisions_db)],
) -> Decision:
    """Save a person's decision on one suggestion: approved, edited or rejected (spec §7 step 6)."""
    try:
        saved = save_decision(
            conn, order_id, request.suggestion_id, request.decision, request.final_text, agent.PENDING
        )
    except DecisionFailure as error:
        raise HTTPException(
            status_code=error.status_code,
            detail={"code": error.code, "message": error.message},
        ) from error
    return Decision(
        suggestion_id=saved.suggestion_id,
        decision=saved.decision,
        decided_at=saved.decided_at,
        final_text=saved.final_text,
    )
