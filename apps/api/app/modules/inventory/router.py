"""Inventory page routes (feature 3.3). Thin: parse, call the service, map errors.

The list and the details never use AI. Only POST .../explanation runs the inventory agent,
and it answers 200 with the numbers even when the AI is not available.
"""

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.db.session import get_db
from app.modules.chat.router import DbFactory, get_db_factory
from app.modules.inventory import schemas, service, views

router = APIRouter(prefix="/inventory", tags=["inventory"])

OlistId = Annotated[str, Path(pattern="^[0-9a-f]{32}$")]
UNAVAILABLE = {"code": "INVENTORY_UNAVAILABLE", "message": "Inventory is not available right now."}
NOT_FOUND = {"code": "POSITION_NOT_FOUND", "message": "That product is not in the stock list."}


def _unavailable(error: Exception) -> HTTPException:
    return HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=UNAVAILABLE)


def _book(db: sqlite3.Connection) -> service.StockBook:
    try:
        return service.stock_book(db)
    except service.InventoryUnavailable as error:
        raise _unavailable(error) from error


def _position(book: service.StockBook, store_id: str, product_id: str) -> service.Position:
    found = book.find(store_id, product_id)
    if found is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=NOT_FOUND)
    return found


@router.get("/positions", response_model=schemas.InventoryList)
def positions(
    db: Annotated[sqlite3.Connection, Depends(get_db)],
    status_filter: Annotated[str | None, Query(alias="status", max_length=40)] = None,
    category: Annotated[str | None, Query(max_length=100)] = None,
    location: Annotated[str | None, Query(max_length=40)] = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
    page: Annotated[int, Query(ge=1, le=10_000)] = 1,
) -> schemas.InventoryList:
    """Every stock position with its status and suggestion, most urgent first, in pages."""
    book = _book(db)
    try:
        chosen = service.select(book, status=status_filter or None, category=category or None,
                                location=location or None, search=q)
    except service.InvalidFilter as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "INVALID_FILTER", "message": "That filter value is not recognised.",
                    "field": error.name},
        ) from error
    return views.inventory_list(book, chosen, page)


@router.get("/positions/{store_id}/{product_id}", response_model=schemas.PositionDetail)
def position(db: Annotated[sqlite3.Connection, Depends(get_db)], store_id: OlistId,
             product_id: OlistId) -> schemas.PositionDetail:
    """One product at one seller: every input, how the quantity was worked out. No AI."""
    book = _book(db)
    return views.detail(_position(book, store_id, product_id), book)


@router.post("/positions/{store_id}/{product_id}/explanation", response_model=schemas.Explanation)
def explanation(db: Annotated[sqlite3.Connection, Depends(get_db)],
                db_factory: Annotated[DbFactory, Depends(get_db_factory)],
                store_id: OlistId, product_id: OlistId) -> schemas.Explanation:
    """The inventory agent's short reason for one position, labelled AI-generated. Nothing is
    saved, ordered or changed; without a key or when the AI fails, ``status`` says so."""
    # Imported here so that the list and details never load the AI modules.
    from app.core.llm import LLMNotConfiguredError, get_llm_client
    from app.modules.inventory import agent

    book = _book(db)
    found = _position(book, store_id, product_id)
    client = None  # without a key the numbers are still given
    if found.assessment.action is not agent.rp.Action.NOT_ENOUGH_DATA:  # that one needs no AI
        try:
            client = get_llm_client()
        except LLMNotConfiguredError:
            pass
    return agent.explain(found, book, db_factory=db_factory, client=client)
