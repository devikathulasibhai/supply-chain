import sqlite3
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from typing import Annotated

import openai
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import database_path
from app.core.llm import LLMNotConfiguredError, get_llm_client
from app.db.session import DATABASE_MISSING, connect_readonly
from app.modules.chat.schemas import AgentAnswer, ChatRequest, ChatResponse, ShownFigure
from app.modules.risks.service import DATA_DATE

router = APIRouter(prefix="/chat", tags=["chat"])

# The same type as subagent.DbFactory, written here so this module does not load LangGraph.
DbFactory = Callable[[], AbstractContextManager[sqlite3.Connection]]


def _unavailable() -> HTTPException:
    from app.modules.chat.master import ChatUnavailable

    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail={"code": ChatUnavailable.code, "message": ChatUnavailable.message},
    )


def get_db_factory() -> DbFactory:
    """FastAPI dependency: opens one read-only connection per sub-agent, since sub-agents run
    in parallel threads. Responds 503 when the database has not been built."""
    path = database_path()
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=DATABASE_MISSING)

    @contextmanager
    def open_db() -> Iterator[sqlite3.Connection]:
        conn = connect_readonly(path)
        try:
            yield conn
        finally:
            conn.close()

    return open_db


def get_chat_client() -> openai.OpenAI:
    """FastAPI dependency: the shared OpenAI client, or 503 CHAT_UNAVAILABLE without a key."""
    try:
        return get_llm_client()
    except LLMNotConfiguredError as exc:
        raise _unavailable() from exc


@router.post("", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    db_factory: Annotated[DbFactory, Depends(get_db_factory)],
    client: Annotated[openai.OpenAI, Depends(get_chat_client)],
) -> ChatResponse:
    """One chat message: the master agent asks its read-only sub-agents and combines their
    results. Every number in the reply comes from a tool. Nothing is saved but the
    conversation, in memory only; no data is changed and nothing is sent to anyone."""
    # Imported here so that the other routes never load the agent modules.
    from app.modules.chat.master import ChatUnavailable, run_turn
    from app.modules.chat.sessions import SESSIONS

    question = request.message.strip()
    if not question:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail={"code": "EMPTY_MESSAGE", "message": "Type a question first."})
    session_id, history = SESSIONS.open(request.session_id)
    try:
        turn = run_turn(question, history, db_factory=db_factory, client=client)
    except ChatUnavailable as error:
        raise _unavailable() from error
    SESSIONS.add(session_id, question, turn.reply)
    return ChatResponse(
        session_id=session_id,
        kind=turn.kind,
        reply=turn.reply,
        agents=[AgentAnswer(agent=spec.name, label=spec.label, status=result.status)
                for spec, result in turn.agents],
        figures=[ShownFigure(key=f.key, label=f.label, display=f.display) for f in turn.figures],
        ai_generated=turn.ai_generated,
        data_date=DATA_DATE,
    )
