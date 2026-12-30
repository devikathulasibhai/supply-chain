"""Request and response models for POST /api/chat."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

MAX_MESSAGE = 1000


class ChatRequest(BaseModel):
    # None, or an ID the API gave earlier. An unknown or expired ID starts a new conversation.
    session_id: str | None = Field(default=None, max_length=64)
    message: str = Field(min_length=1, max_length=MAX_MESSAGE)


class AgentAnswer(BaseModel):
    agent: str
    label: str
    # answered: it found the data; no_data: none of its lookups could answer;
    # failed: it could not answer right now (the reply says what is missing).
    status: Literal["answered", "no_data", "failed"]


class ShownFigure(BaseModel):
    """A figure the reply cites, as a tool returned it (never written by the AI)."""

    key: str
    label: str
    display: str


class ChatResponse(BaseModel):
    session_id: str
    kind: Literal["answer", "clarify", "out_of_scope"]
    reply: str
    agents: list[AgentAnswer]
    figures: list[ShownFigure]
    # True when the reply's wording was written by the AI (its numbers never are).
    ai_generated: bool
    # "Today" for every answer: the data date the dashboard's risk and demand views use.
    data_date: date
