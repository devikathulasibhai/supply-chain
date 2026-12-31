"""POST /api/chat and the in-memory conversation store."""

import pytest

from app.core.llm import LLMNotConfiguredError
from app.main import app
from app.modules.chat import router as chat_router
from app.modules.chat import sessions
from app.modules.chat.sessions import SESSIONS, SessionStore
from tests.chat_helpers import DELIVERY as DELIVERY_ROLE
from tests.chat_helpers import Fake, answer, build_db, call, db_factory, route, tools
from tests.test_chat_tools import JUNE, ORDERS

DELIVERED = "{delivery_1.delivered} June orders were delivered."


@pytest.fixture
def chat(client, tmp_path):
    """Calls the endpoint with the fake model and a test database."""
    path = build_db(tmp_path / "olist.db", ORDERS)
    app.dependency_overrides[chat_router.get_db_factory] = lambda: db_factory(path)
    SESSIONS.clear()

    def send(fake, message, session_id=None):
        app.dependency_overrides[chat_router.get_chat_client] = lambda: fake
        return client.post("/api/chat", json={"session_id": session_id, "message": message})

    yield send
    app.dependency_overrides.clear()
    SESSIONS.clear()


def delivery_fake(*routes):
    steps = []
    for _ in routes:
        steps += [tools(call("get_delivery_performance", **JUNE)), answer(DELIVERED)]
    return Fake(route=list(routes), **{DELIVERY_ROLE: steps})


def test_a_question_gets_a_reply_with_its_agents_figures_and_a_new_session(chat):
    response = chat(delivery_fake(route(agents=[("delivery", "June deliveries")])),
                    "How many orders were delivered this month?")
    assert response.status_code == 200
    body = response.json()
    assert len(body["session_id"]) == 32
    assert body["kind"] == "answer" and body["ai_generated"] is True
    assert body["reply"] == "2 June orders were delivered."
    assert body["agents"] == [{"agent": "delivery", "label": "Orders & delivery", "status": "answered"}]
    assert body["figures"] == [{"key": "delivery.delivery_1.delivered",
                                "label": "Orders placed in the period and delivered", "display": "2"}]
    assert body["data_date"] == "2026-06-30"


def test_the_session_keeps_the_conversation_for_the_next_question(chat):
    fake = delivery_fake(route(agents=[("delivery", "June")]), route(agents=[("delivery", "May")]))
    first = chat(fake, "Delivered this month?").json()
    second = chat(fake, "And in May?", first["session_id"]).json()
    assert second["session_id"] == first["session_id"]
    history = fake.calls["route"][1]["messages"]
    assert [m["content"] for m in history[1:]] == ["Delivered this month?",
                                                  "2 June orders were delivered.", "And in May?"]


def test_an_unknown_session_starts_a_new_one(chat):
    body = chat(Fake(route=[route("out_of_scope")]), "Hi", "0" * 32).json()
    assert body["session_id"] != "0" * 32 and body["kind"] == "out_of_scope"
    assert body["ai_generated"] is False and body["agents"] == []


@pytest.mark.parametrize("message", ["", "x" * 1001])
def test_an_empty_or_too_long_message_is_refused(chat, message):
    assert chat(Fake(), message).status_code == 422


def test_a_blank_message_is_refused(chat):
    response = chat(Fake(), "   ")
    assert response.status_code == 422 and response.json()["detail"]["code"] == "EMPTY_MESSAGE"


def test_without_an_openai_key_the_chat_answers_503_and_the_rest_keeps_working(client, monkeypatch):
    def no_key():
        raise LLMNotConfiguredError("no key")

    monkeypatch.setattr(chat_router, "get_llm_client", no_key)
    response = client.post("/api/chat", json={"message": "Delivered this month?"})
    assert response.status_code == 503
    assert response.json()["detail"] == {"code": "CHAT_UNAVAILABLE",
                                         "message": "The assistant is not available right now"}
    assert client.get("/api/health").status_code == 200


def test_when_the_master_cannot_route_the_chat_answers_503(chat):
    from tests.chat_helpers import content
    response = chat(Fake(route=[content("not json")]), "Delivered this month?")
    assert response.status_code == 503 and response.json()["detail"]["code"] == "CHAT_UNAVAILABLE"


def test_without_the_database_the_chat_answers_503(client, tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "missing.db"))
    response = client.post("/api/chat", json={"message": "Delivered this month?"})
    assert response.status_code == 503 and "data:import" in response.json()["detail"]


# --- the session store -----------------------------------------------------------------------

def test_a_session_keeps_only_its_last_ten_turns():
    store = SessionStore()
    session_id, history = store.open(None)
    for n in range(12):
        store.add(session_id, f"q{n}", f"a{n}")
    _, history = store.open(session_id)
    assert [t.question for t in history] == [f"q{n}" for n in range(2, 12)]


def test_a_session_unused_for_an_hour_is_dropped():
    now = [0.0]
    store = SessionStore(clock=lambda: now[0])
    session_id, _ = store.open(None)
    store.add(session_id, "q", "a")
    now[0] = sessions.TTL_SECONDS + 1
    new_id, history = store.open(session_id)
    assert new_id != session_id and history == []


def test_the_oldest_session_goes_when_there_are_too_many(monkeypatch):
    monkeypatch.setattr(sessions, "MAX_SESSIONS", 2)
    store = SessionStore()
    first, _ = store.open(None)
    store.open(None)
    store.open(None)
    again, _ = store.open(first)
    assert again != first


def test_a_malformed_session_id_is_never_used():
    store = SessionStore()
    assert store.open("../../etc")[0] != "../../etc"
