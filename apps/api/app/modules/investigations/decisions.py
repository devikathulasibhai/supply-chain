"""DR-07 decision store (spec tasks/work/OV-04/DR-07/spec.md §5, §7 step 6, §8).

The only module that writes, and only to the decision store (`DECISIONS_DB_PATH`), never to
the imported database. It imports neither the agent nor the AI client (spec §9).
"""

import json
import logging
import re
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

logger = logging.getLogger(__name__)

# apps/api/app/modules/investigations/decisions.py -> apps/api/migrations/decisions
MIGRATIONS_DIR = Path(__file__).resolve().parents[3] / "migrations" / "decisions"

DECISIONS = ("approved", "edited", "rejected")
MAX_FINAL_TEXT = 500  # spec §6.1, §13 OQ-10


class DecisionFailure(Exception):
    """A decision that cannot be saved (spec §8)."""

    code = ""
    message = ""
    status_code = 422

    def __init__(self) -> None:
        super().__init__(self.message)


class InvalidDecision(DecisionFailure):
    code = "INVALID_DECISION"
    message = "The decision is not valid."


class SuggestionNotFound(DecisionFailure):
    code = "SUGGESTION_NOT_FOUND"
    message = "This suggestion is no longer available."


class DecisionAlreadyMade(DecisionFailure):
    code = "DECISION_ALREADY_MADE"
    message = "A decision has already been saved for this suggestion."


class DecisionsUnavailable(DecisionFailure):
    code = "DECISIONS_UNAVAILABLE"
    message = "Your decision could not be saved."
    status_code = 503


# --- migrations (spec §5) --------------------------------------------------------------------

_NUMBERED = re.compile(r"^(\d+)_.+\.sql$")


def _migrations(directory: Path) -> list[tuple[int, Path]]:
    found = []
    for path in directory.glob("*.sql"):
        match = _NUMBERED.match(path.name)
        if match:
            found.append((int(match.group(1)), path))
    return sorted(found)


def _statements(script: str) -> list[str]:
    """The SQL statements of a migration file, split where SQLite sees a complete statement
    (a `;` inside a string or a comment does not end one)."""
    statements, buffer = [], ""
    pieces = script.split(";")
    for index, piece in enumerate(pieces):
        buffer += piece if index == len(pieces) - 1 else piece + ";"
        if index < len(pieces) - 1 and sqlite3.complete_statement(buffer):
            statements.append(buffer.strip())
            buffer = ""
    leftover = [line.strip() for line in buffer.splitlines() if line.strip()]
    if any(not line.startswith("--") for line in leftover):
        raise sqlite3.OperationalError("incomplete statement at the end of a migration")
    return statements


def _version(conn: sqlite3.Connection) -> int:
    return conn.execute("PRAGMA user_version").fetchone()[0]


def migrate(conn: sqlite3.Connection, directory: Path = MIGRATIONS_DIR) -> None:
    """Apply the numbered SQL files after `PRAGMA user_version`, one transaction each.

    With nothing pending it does nothing and takes no lock. Each file is applied under
    `BEGIN IMMEDIATE`, with the version read again inside the transaction, so two
    connections migrating a new store at once apply it only once. A failure rolls that
    file back and raises `DecisionsUnavailable`; files applied before it stay applied.
    """
    try:
        migrations = _migrations(directory)
        while migrations and migrations[-1][0] > _version(conn):
            conn.execute("BEGIN IMMEDIATE")
            try:
                current = _version(conn)
                pending = [(n, path) for n, path in migrations if n > current]
                if pending:
                    number, path = pending[0]
                    for statement in _statements(path.read_text(encoding="utf-8")):
                        conn.execute(statement)
                    conn.execute(f"PRAGMA user_version = {number:d}")
                conn.execute("COMMIT")
            except BaseException:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
                raise
    except (sqlite3.Error, OSError) as exc:
        raise DecisionsUnavailable() from exc


# --- saving a decision (spec §7 step 6) ------------------------------------------------------


class PendingStore(Protocol):
    """The agent's pending suggestions (agent.Pending), passed in so that neither module
    imports the other's writing or AI code (spec §9; plan §21 OQ-09). `get` returns an
    object with suggestion_id, investigation_id, order_id, data_date, action, reason and
    figures, or None."""

    def get(self, suggestion_id: str) -> Any: ...

    def remove(self, suggestion_id: str) -> None: ...


@dataclass(frozen=True)
class SavedDecision:
    suggestion_id: str
    decision: str
    decided_at: str
    final_text: str


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _final_text(decision: Any, final_text: Any) -> str | None:
    """The checked final text for `edited`; None for the other two. Raises InvalidDecision."""
    if decision not in DECISIONS:
        raise InvalidDecision()
    if decision == "edited":
        if not isinstance(final_text, str):
            raise InvalidDecision()
        text = final_text.strip()
        if not text or len(text) > MAX_FINAL_TEXT:
            raise InvalidDecision()
        return text
    if final_text is not None:
        raise InvalidDecision()
    return None


_INSERT_SQL = """
INSERT INTO decisions (suggestion_id, investigation_id, order_id, data_date, action,
                       suggested_text, final_text, decision, decided_at, figures)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""

_DECIDED_SQL = "SELECT 1 FROM decisions WHERE suggestion_id = ? AND order_id = ?"


def save_decision(
    conn: sqlite3.Connection,
    order_id: str,
    suggestion_id: Any,
    decision: Any,
    final_text: Any,
    pending: PendingStore,
    now: Callable[[], datetime] = _now,
) -> SavedDecision:
    """Check the request, find the pending suggestion and write one row (spec §7 step 6)."""
    edited_text = _final_text(decision, final_text)
    suggestion = pending.get(suggestion_id) if isinstance(suggestion_id, str) else None
    if suggestion is None or suggestion.order_id != order_id:
        try:
            decided = conn.execute(_DECIDED_SQL, (suggestion_id, order_id)).fetchone()
        except sqlite3.Error as exc:
            raise DecisionsUnavailable() from exc
        if decided is not None:
            raise DecisionAlreadyMade()  # plan §21 OQ-08
        raise SuggestionNotFound()
    final = edited_text if edited_text is not None else suggestion.reason
    decided_at = now().astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    row = (
        suggestion.suggestion_id,
        suggestion.investigation_id,
        suggestion.order_id,
        suggestion.data_date,
        suggestion.action,
        suggestion.reason,
        final,
        decision,
        decided_at,
        json.dumps([{"key": f["key"], "label": f["label"], "value": f["value"]} for f in suggestion.figures]),
    )
    try:
        with conn:  # one transaction: commits, or rolls back on error
            conn.execute(_INSERT_SQL, row)
    except sqlite3.IntegrityError as exc:
        if "UNIQUE" in str(exc).upper():
            raise DecisionAlreadyMade() from exc
        raise DecisionsUnavailable() from exc
    except sqlite3.Error as exc:
        raise DecisionsUnavailable() from exc
    pending.remove(suggestion.suggestion_id)
    logger.info("investigation decision saved: %s", decision)
    return SavedDecision(suggestion.suggestion_id, decision, decided_at, final)
