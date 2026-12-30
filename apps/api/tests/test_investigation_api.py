"""DR-07 T7–T8: the investigation route and its fallback (spec tasks/work/OV-04/DR-07/spec.md §6.1, §6.6, §8).

Every model call goes to a scripted fake client; no test calls the real OpenAI API.
"""

import hashlib
import re
from pathlib import Path

import httpx
import openai
import pytest
from fastapi.testclient import TestClient

from app.core import llm
from app.main import app
from app.modules.investigations import agent
from app.modules.reviews import evidence
from tests.test_investigation_agent import GOOD, Script, final, tools
from tests.test_investigation_lookups import carrier_order, quick_route
from tests.test_review_evidence import build, past, review  # noqa: F401
from tests.test_risk_orders import fresh_cache, item, make_db, open_db, order, rk2_order  # noqa: F401

URL = "/api/risks/orders/{}/investigation"
DECIDE = "/api/risks/orders/{}/decisions"
UNAVAILABLE = {"detail": {"code": "AI_SUGGESTIONS_UNAVAILABLE",
                          "message": "AI suggestions are not available right now"}}
NOT_HIGH = {"detail": {"code": "ORDER_NOT_HIGH", "message": "Investigate is available only for High orders."}}
_REQUEST = httpx.Request("POST", "https://example.invalid/v1")

HEAVY = [("p1", "cat", 500), ("p2", "semcat", 500), ("p3", None, 500), ("ph", "cat", 20_000)]


def pairs():
    """t1 High with the seller, t2 High with the carrier, m1 Medium, l1 Low, calm not at risk."""
    medium = (order("m1", promised="2026-07-02 00:00:00", carrier="2026-06-29 10:00:00", state="RJ"),
              [item("m1", limit="2026-07-05 00:00:00")])
    low = (order("l1", promised="2026-08-30 00:00:00", state="RJ"),
           [item("l1", limit="2026-07-10 00:00:00", product="ph")])
    calm = (order("calm", promised="2026-08-30 00:00:00", state="RJ"),
            [item("calm", limit="2026-07-10 00:00:00")])
    return [rk2_order("t1"), carrier_order(), medium, low, calm, *quick_route()]


@pytest.fixture
def api(make_db, monkeypatch, tmp_path):
    """POST …/investigation over a fixture database, with a fake client and a temporary store."""
    path = make_db(pairs(), products=HEAVY)
    monkeypatch.setenv("DATABASE_PATH", str(path))
    monkeypatch.setenv("DECISIONS_DB_PATH", str(tmp_path / "store" / "decisions.db"))
    monkeypatch.setenv("REVIEW_INDEX_PATH", str(tmp_path / "no-index.db"))
    agent.PENDING.clear()
    clients = []

    def post(order_id, client=None):
        if client is not None:
            clients.append(client)
            monkeypatch.setattr(agent, "get_llm_client", lambda: client)
        return TestClient(app).post(URL.format(order_id))

    post.path = path
    post.clients = clients
    yield post
    agent.PENDING.clear()


def digest(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_size


# --- T7: the result (AC-82, AC-84 server side) ---------------------------------------------------


def test_ac82_a_high_order_answers_200_with_the_investigation_shape(api):
    client = Script(tools("get_seller_history"), final(GOOD))
    response = api("t1", client)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"order_id", "data_date", "investigation_id", "status", "checked", "suggestions"}
    assert body["order_id"] == "t1" and body["data_date"] == "2026-06-30" and body["status"] == "ready"
    assert all(set(f) == {"key", "label", "value", "display"} for f in body["checked"])
    [suggestion] = body["suggestions"]
    assert set(suggestion) == {"suggestion_id", "action", "action_label", "reason", "figures"}
    assert suggestion["action_label"] == "Contact the seller"
    assert [f["key"] for f in suggestion["figures"]] == list(GOOD[2])
    checked = {f["key"]: f for f in body["checked"]}
    assert all(f == checked[f["key"]] for f in suggestion["figures"])
    assert checked["order.days_in_transit"]["display"] == "Not available"
    assert agent.PENDING.get(suggestion["suggestion_id"]) is not None


def test_a_suggestion_from_the_route_can_be_decided_through_the_route(api, tmp_path):
    body = api("t1", Script(final(GOOD))).json()
    sid = body["suggestions"][0]["suggestion_id"]
    saved = TestClient(app).post(DECIDE.format("t1"), json={"suggestion_id": sid, "decision": "approved"})
    assert saved.status_code == 200 and saved.json()["final_text"] == GOOD[1]
    again = TestClient(app).post(DECIDE.format("t1"), json={"suggestion_id": sid, "decision": "rejected"})
    assert again.json()["detail"]["code"] == "DECISION_ALREADY_MADE"


def test_ac82_no_suggestion_answers_200_with_the_checked_figures(api):
    response = api("t1", Script(final(("send_email", "Write.", ("order.days_left",)))))
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "no_suggestion" and body["suggestions"] == [] and body["checked"]


# --- T7: High only (AC-83) ------------------------------------------------------------------------


@pytest.mark.parametrize("order_id", ["m1", "l1", "calm", "unknown"])
def test_ac83_an_order_that_is_not_high_answers_422_order_not_high(api, order_id):
    client = Script()
    response = api(order_id, client)
    assert response.status_code == 422
    assert response.json() == NOT_HIGH
    assert client.calls == []


def test_ac83_the_fixture_levels(make_db, open_db):
    from app.modules.risks import service
    db = open_db(make_db(pairs(), products=HEAVY))
    levels = {s.order.order_id: s.order.level for s in service.score_orders(db).at_risk}
    assert levels == {"t1": "High", "t2": "High", "m1": "Medium", "l1": "Low"}


def test_an_order_id_over_sixty_four_characters_keeps_fastapis_422(api):
    response = api("x" * 65, Script())
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)


# --- T7: read only, nothing sent (AC-87, AC-96) -----------------------------------------------------


def test_ac87_the_imported_database_is_unchanged_and_only_the_fake_is_called(api, tmp_path):
    before = digest(api.path)
    client = Script(tools("get_seller_history", "get_route_stats"), final(GOOD))
    assert api("t1", client).status_code == 200
    assert api("t2", Script(final(("trace_parcel", "The parcel is slow.", ("order.days_in_transit",)))))\
        .status_code == 200
    assert digest(api.path) == before
    assert len(client.calls) == 2
    assert not (tmp_path / "store").exists()  # an investigation never opens the decision store


def test_ac87_no_investigation_module_imports_a_network_or_mail_library():
    folder = Path(agent.__file__).parent
    pattern = re.compile(r"^\s*(?:import|from)\s+(httpx|requests|urllib|smtplib|socket|http|aiohttp)\b",
                         re.MULTILINE)
    for source in folder.glob("*.py"):
        assert not pattern.search(source.read_text(encoding="utf-8")), source.name


def test_ac96_an_investigation_works_without_the_review_index_and_never_asks_dr06(api, monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("review evidence must not be called")

    monkeypatch.setattr(evidence, "review_evidence", refuse)
    response = api("t1", Script(final(GOOD)))
    assert response.status_code == 200 and response.json()["status"] == "ready"


# --- T7: data unavailable --------------------------------------------------------------------------


def test_a_missing_table_answers_503_risk_data_unavailable(make_db, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(make_db([rk2_order("t1")], skip=("olist_sellers",))))
    response = TestClient(app).post(URL.format("t1"))
    assert response.status_code == 503
    assert response.json() == {"detail": {"code": "RISK_DATA_UNAVAILABLE",
                                          "message": "At-risk orders are not available right now."}}


def test_a_review_lookup_without_the_reviews_table_answers_503_risk_data_unavailable(api):
    response = api("t1", Script(tools("get_review_scores"), final(GOOD)))
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "RISK_DATA_UNAVAILABLE"
    assert len(agent.PENDING) == 0


# --- T8: fallback (AC-91, BR90) ------------------------------------------------------------------------


FAILURES = {
    "timeout": lambda: Script(openai.APITimeoutError(request=_REQUEST)),
    "rate limit": lambda: Script(openai.RateLimitError(
        "rate limited", response=httpx.Response(429, request=_REQUEST), body=None)),
    "connection": lambda: Script(openai.APIConnectionError(request=_REQUEST)),
    "api error": lambda: Script(openai.InternalServerError(
        "boom", response=httpx.Response(500, request=_REQUEST), body=None)),
    "refusal": lambda: Script(final(GOOD, refusal="I can't help with that.")),
    "invalid JSON": lambda: Script(final(content="not json {")),
    "schema failure": lambda: Script(final(content='{"answer": []}')),
    "length": lambda: Script(final(GOOD, finish="length")),
    "after a lookup": lambda: Script(tools("get_route_stats"), openai.APITimeoutError(request=_REQUEST)),
}


@pytest.mark.parametrize("case", sorted(FAILURES))
def test_ac91_every_ai_failure_answers_503_and_keeps_nothing(api, case):
    response = api("t1", FAILURES[case]())
    assert response.status_code == 503
    assert response.json() == UNAVAILABLE
    assert len(agent.PENDING) == 0


def test_ac91_no_key_answers_503_before_any_lookup_is_sent(api, monkeypatch):
    llm.get_llm_client.cache_clear()
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    response = api("t1")
    assert response.status_code == 503
    assert response.json() == UNAVAILABLE
    llm.get_llm_client.cache_clear()


def test_no_key_still_refuses_an_order_that_is_not_high_first(api, monkeypatch):
    llm.get_llm_client.cache_clear()
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert api("m1").json() == NOT_HIGH
    llm.get_llm_client.cache_clear()


def test_a_decision_without_a_suggestion_from_an_investigation_is_refused(api):
    """No approval step can be skipped: a made-up suggestion cannot be decided."""
    api("t1", Script(openai.APITimeoutError(request=_REQUEST)))
    response = TestClient(app).post(DECIDE.format("t1"), json={"suggestion_id": "sug_made_up",
                                                               "decision": "approved"})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "SUGGESTION_NOT_FOUND"


# --- T8: the rest keeps working (AC-92, AC-99, BR91) ------------------------------------------------------


def snapshot():
    client = TestClient(app)
    return (
        client.get("/api/risks/orders").json(),
        client.get("/api/risks/orders", params={"level": "High"}).json(),
        client.get("/api/risks/summary").json(),
        client.get("/api/risks/orders/t1/review-evidence").json(),
    )


def test_ac92_with_ai_failing_the_list_summary_reasons_and_evidence_are_unchanged(api, monkeypatch):
    before = snapshot()
    llm.get_llm_client.cache_clear()
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert api("t1").status_code == 503
    assert api("t2", Script(openai.RateLimitError(
        "rate limited", response=httpx.Response(429, request=_REQUEST), body=None))).status_code == 503
    after = snapshot()
    assert after == before
    assert all(o["reasons"] for o in after[0]["orders"])
    llm.get_llm_client.cache_clear()


def test_br91_the_list_is_identical_before_and_after_an_investigation_and_a_decision(api):
    before = snapshot()
    body = api("t1", Script(tools("get_seller_history"), final(GOOD))).json()
    TestClient(app).post(DECIDE.format("t1"), json={
        "suggestion_id": body["suggestions"][0]["suggestion_id"], "decision": "edited",
        "final_text": "Call the seller."})
    assert snapshot() == before


def test_spec9_agent_and_service_never_import_the_decision_store():
    folder = Path(agent.__file__).parent
    pattern = re.compile(r"^\s*(?:import|from)\s+\S*decisions\b|import\s+.*\bdecisions\b", re.MULTILINE)
    for name in ("agent.py", "service.py"):
        assert not pattern.search((folder / name).read_text(encoding="utf-8")), name


# --- T25 (v0.17): the route with the complaint lookup, Weaviate unset and set (AC-99, AC-102) ----

from app.modules.investigations import complaints  # noqa: E402
from tests.test_complaints import COLLECTION, Recorder, graphql_answer, rid  # noqa: E402
from tests.test_investigation_agent import ScriptWithEmbeddings  # noqa: E402

COMPLAINT = "get_delivery_complaints"
LATE = "Atrasou muito, chegou depois do prazo"


@pytest.fixture(autouse=True)
def no_weaviate_and_a_fresh_query_vector(monkeypatch):
    """Whatever .env holds, no API test reaches Weaviate; the query vector is re-embedded."""
    for name in ("WEAVIATE_URL", "WEAVIATE_API_KEY", "WEAVIATE_COLLECTION"):
        monkeypatch.delenv(name, raising=False)
    complaints.clear_cache()
    yield
    complaints.clear_cache()


@pytest.fixture
def reviews_api(build, monkeypatch, tmp_path):
    """POST …/investigation over t1 and its seller's past reviews (two scored 1–2, one 5)."""
    path = build([rk2_order("t1"), past("p1"), past("p2"), past("p3")],
                 [review(rid(1), "p1", text=LATE, score=1), review(rid(2), "p2", text="Veio errado", score=2),
                  review(rid(3), "p3", text="Ótimo", score=5)])
    monkeypatch.setenv("DATABASE_PATH", str(path))
    monkeypatch.setenv("DECISIONS_DB_PATH", str(tmp_path / "store" / "decisions.db"))
    agent.PENDING.clear()

    def post(client):
        monkeypatch.setattr(agent, "get_llm_client", lambda: client)
        return TestClient(app).post(URL.format("t1"))

    post.path = path
    yield post
    agent.PENDING.clear()


def complaints_figure(response):
    return next(f for f in response.json()["checked"] if f["key"] == "complaints.found")


def test_ac102_with_weaviate_unset_the_route_answers_ready_with_not_available(reviews_api):
    before = digest(reviews_api.path)
    client = ScriptWithEmbeddings(tools(COMPLAINT), final(GOOD))
    response = reviews_api(client)
    assert response.status_code == 200 and response.json()["status"] == "ready"
    assert complaints_figure(response) == {"key": "complaints.found", "label": "Past reviews about delivery problems",
                                           "value": None, "display": "Not available"}
    assert client.embeddings.calls == []
    assert digest(reviews_api.path) == before


def test_ac100_with_weaviate_set_the_route_shows_the_count_and_never_a_comment(reviews_api, monkeypatch):
    before = digest(reviews_api.path)
    recorder = Recorder(lambda r: graphql_answer((rid(1), 0.2)))
    monkeypatch.setattr(complaints, "connect", lambda: (recorder.client(), COLLECTION))
    client = ScriptWithEmbeddings(tools(COMPLAINT), final(GOOD))
    response = reviews_api(client)
    assert response.status_code == 200 and response.json()["status"] == "ready"
    assert complaints_figure(response)["value"] == 1 and complaints_figure(response)["display"] == "1"
    assert LATE not in response.text and rid(1) not in response.text
    assert len(recorder.requests) == 1
    assert digest(reviews_api.path) == before


def test_ac102_a_dummy_weaviate_url_that_cannot_be_reached_still_answers_ready(reviews_api, monkeypatch):
    """Settings present but the cluster is unreachable: "Not available", never a 503 (BR96).
    The transport refuses the connection, so nothing leaves the machine."""
    monkeypatch.setenv("WEAVIATE_URL", "https://127.0.0.1:9")
    monkeypatch.setenv("WEAVIATE_API_KEY", "dummy-key")
    real = complaints.connect

    def refused(request):
        raise httpx.ConnectError("refused")

    monkeypatch.setattr(complaints, "connect",
                        lambda: real(http=httpx.Client(transport=httpx.MockTransport(refused))))
    response = reviews_api(ScriptWithEmbeddings(tools(COMPLAINT), final(GOOD)))
    assert response.status_code == 200 and response.json()["status"] == "ready"
    assert complaints_figure(response)["display"] == "Not available"


def test_ac99_without_the_complaint_lookup_the_answer_is_as_before(reviews_api):
    response = reviews_api(ScriptWithEmbeddings(final(GOOD)))
    assert response.status_code == 200
    assert all(f["key"] != "complaints.found" for f in response.json()["checked"])
