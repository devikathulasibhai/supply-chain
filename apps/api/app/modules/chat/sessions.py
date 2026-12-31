"""Conversation history, held in memory only: lost when the API restarts, never written.

Each session keeps its last ``MAX_TURNS`` questions and replies. A session unused for
``TTL_SECONDS`` is dropped, and at most ``MAX_SESSIONS`` are kept (the oldest goes first).
"""

import re
import threading
import time
import uuid
from collections import OrderedDict, deque
from collections.abc import Callable
from dataclasses import dataclass, field

MAX_SESSIONS = 500
MAX_TURNS = 10
TTL_SECONDS = 60 * 60

_SESSION_ID = re.compile(r"[0-9a-f]{32}")


@dataclass(frozen=True)
class Turn:
    question: str
    reply: str


@dataclass
class _Session:
    turns: deque[Turn] = field(default_factory=lambda: deque(maxlen=MAX_TURNS))
    used: float = 0.0


class SessionStore:
    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self._clock = clock
        self._sessions: OrderedDict[str, _Session] = OrderedDict()
        self._lock = threading.Lock()

    def _drop_expired(self, now: float) -> None:
        while self._sessions:
            oldest_id, oldest = next(iter(self._sessions.items()))
            if now - oldest.used < TTL_SECONDS and len(self._sessions) <= MAX_SESSIONS:
                break
            del self._sessions[oldest_id]

    def open(self, session_id: str | None) -> tuple[str, list[Turn]]:
        """The session's ID and its history. An unknown, expired or malformed ID starts a
        new session with a new ID."""
        now = self._clock()
        with self._lock:
            self._drop_expired(now)
            if session_id is not None and _SESSION_ID.fullmatch(session_id) \
                    and session_id in self._sessions:
                session = self._sessions[session_id]
            else:
                session_id = uuid.uuid4().hex
                session = _Session()
                self._sessions[session_id] = session
            session.used = now
            self._sessions.move_to_end(session_id)
            self._drop_expired(now)
            return session_id, list(session.turns)

    def add(self, session_id: str, question: str, reply: str) -> None:
        with self._lock:
            session = self._sessions.get(session_id)
            if session is not None:
                session.turns.append(Turn(question, reply))
                session.used = self._clock()
                self._sessions.move_to_end(session_id)

    def clear(self) -> None:
        with self._lock:
            self._sessions.clear()


SESSIONS = SessionStore()
