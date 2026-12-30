"""DR-07 response and request models (spec tasks/work/OV-04/DR-07/spec.md §6.1)."""

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel

Action = Literal["check_payment", "contact_seller", "trace_parcel", "warn_customer", "no_action"]


class Figure(BaseModel):
    key: str
    label: str
    value: Any  # from the database, never from the AI (BR83)
    display: str


class Suggestion(BaseModel):
    suggestion_id: str
    action: Action
    action_label: str
    reason: str
    figures: list[Figure]


class Investigation(BaseModel):
    order_id: str
    data_date: date
    investigation_id: str
    status: Literal["ready", "no_suggestion"]
    checked: list[Figure]
    suggestions: list[Suggestion]


class DecisionRequest(BaseModel):
    """`decision` and `final_text` are checked by the server (INVALID_DECISION, spec §8)."""

    suggestion_id: str
    decision: str
    final_text: str | None = None


class Decision(BaseModel):
    suggestion_id: str
    decision: Literal["approved", "edited", "rejected"]
    decided_at: str  # UTC, e.g. 2026-12-29T09:15:02Z
    final_text: str
