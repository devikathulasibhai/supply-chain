"""DR-07 v0.10: the complaint lookup's settings, Weaviate client and build command.

Spec tasks/work/OV-04/DR-07/spec.md §4, §5, §6.3, §6.4, §6.6, §9; plan T20–T23.
No test reaches Weaviate Cloud or OpenAI: the settings are cleared by a fixture, every
Weaviate request goes to an `httpx.MockTransport` that records it, and OpenAI is a fake.
"""

import json
from datetime import date

import httpx
import pytest

from app.core import config, weaviate
from app.modules.investigations import complaints

WEAVIATE_SETTINGS = ("WEAVIATE_URL", "WEAVIATE_API_KEY", "WEAVIATE_COLLECTION")


@pytest.fixture(autouse=True)
def no_weaviate(monkeypatch):
    """Whatever .env holds, every test starts with Weaviate not configured (plan OQ-15)."""
    for name in WEAVIATE_SETTINGS:
        monkeypatch.delenv(name, raising=False)


# --- T20: settings -----------------------------------------------------------------------------


def test_config_missing_settings_mean_not_configured():
    assert config.weaviate_url() is None
    assert config.weaviate_api_key() is None


def test_config_empty_settings_mean_not_configured(monkeypatch):
    monkeypatch.setenv("WEAVIATE_URL", "  ")
    monkeypatch.setenv("WEAVIATE_API_KEY", "")
    assert config.weaviate_url() is None
    assert config.weaviate_api_key() is None


@pytest.mark.parametrize("url", ["http://cluster.example.invalid", "cluster.example.invalid",
                                 "ftp://cluster.example.invalid", "https://"])
def test_config_a_url_that_is_not_https_means_not_configured(monkeypatch, url):
    monkeypatch.setenv("WEAVIATE_URL", url)
    assert config.weaviate_url() is None


def test_config_an_https_url_is_used_without_its_trailing_slash(monkeypatch):
    monkeypatch.setenv("WEAVIATE_URL", "https://cluster.example.invalid/")
    monkeypatch.setenv("WEAVIATE_API_KEY", " secret ")
    assert config.weaviate_url() == "https://cluster.example.invalid"
    assert config.weaviate_api_key() == "secret"


def test_config_collection_defaults_to_delivery_complaint_reviews(monkeypatch):
    assert config.weaviate_collection() == "DeliveryComplaintReviews"
    monkeypatch.setenv("WEAVIATE_COLLECTION", "")
    assert config.weaviate_collection() == "DeliveryComplaintReviews"
    monkeypatch.setenv("WEAVIATE_COLLECTION", "Complaints2")
    assert config.weaviate_collection() == "Complaints2"


@pytest.mark.parametrize("name", ["deliveryComplaints", "Delivery_Complaints", "Delivery Complaints",
                                  "Reviews{id}", "Reviews) { __schema", "2Reviews", "Revíews"])
def test_config_a_bad_collection_name_means_not_configured(monkeypatch, name):
    monkeypatch.setenv("WEAVIATE_COLLECTION", name)
    assert config.weaviate_collection() is None


# --- T22: the Weaviate client and the search (spec §5, §6.4, §6.6, §9) -----------------------

URL = "https://cluster.example.invalid"
KEY = "test-weaviate-key"
COLLECTION = "DeliveryComplaintReviews"


def rid(n: int) -> str:
    """A review ID shaped like Olist's: 32 lower-case hexadecimal characters."""
    return f"{n:032x}"


class Recorder:
    """An httpx.MockTransport that records every request and answers from `handler`."""

    def __init__(self, handler=None):
        self.requests: list[httpx.Request] = []
        self.handler = handler or (lambda request: httpx.Response(200, json={}))

    def __call__(self, request):
        self.requests.append(request)
        return self.handler(request)

    def client(self):
        return weaviate.WeaviateClient(URL, KEY, http=httpx.Client(transport=httpx.MockTransport(self)))

    def bodies(self):
        return [json.loads(r.content) if r.content else None for r in self.requests]


def graphql_answer(*hits, collection=COLLECTION):
    return httpx.Response(200, json={"data": {"Get": {collection: [
        {"review_id": review_id, "comment": "x", "_additional": {"distance": distance}}
        for review_id, distance in hits
    ]}}})


VECTOR = [0.1, -0.2, 0.3]


def test_connect_without_settings_is_not_configured():
    with pytest.raises(complaints.ComplaintsUnavailable) as caught:
        complaints.connect()
    assert caught.value.kind == "not_configured"


@pytest.mark.parametrize("settings", [
    {"WEAVIATE_URL": URL},  # no key
    {"WEAVIATE_API_KEY": KEY},  # no URL
    {"WEAVIATE_URL": "http://cluster.example.invalid", "WEAVIATE_API_KEY": KEY},  # not HTTPS
    {"WEAVIATE_URL": URL, "WEAVIATE_API_KEY": KEY, "WEAVIATE_COLLECTION": "bad name"},
])
def test_connect_with_incomplete_or_unsafe_settings_is_not_configured(monkeypatch, settings):
    for name, value in settings.items():
        monkeypatch.setenv(name, value)
    with pytest.raises(complaints.ComplaintsUnavailable) as caught:
        complaints.connect()
    assert caught.value.kind == "not_configured"


def test_connect_with_settings_gives_the_client_and_collection(monkeypatch):
    monkeypatch.setenv("WEAVIATE_URL", URL + "/")
    monkeypatch.setenv("WEAVIATE_API_KEY", KEY)
    recorder = Recorder(lambda r: graphql_answer())
    client, collection = complaints.connect(http=httpx.Client(transport=httpx.MockTransport(recorder)))
    assert collection == COLLECTION
    complaints.search(client, collection, VECTOR, [rid(1)], timeout=1)
    assert str(recorder.requests[0].url) == URL + "/v1/graphql"


def test_search_sends_only_the_vector_ids_distance_and_limit_with_a_bearer_key():
    recorder = Recorder(lambda r: graphql_answer((rid(2), 0.31), (rid(1), 0.12)))
    hits = complaints.search(recorder.client(), COLLECTION, VECTOR, [rid(1), rid(2), rid(3)], timeout=2)
    assert hits == [complaints.Hit(rid(1), 0.12), complaints.Hit(rid(2), 0.31)]
    (request,) = recorder.requests
    assert request.method == "POST" and str(request.url) == URL + "/v1/graphql"
    assert request.headers["Authorization"] == f"Bearer {KEY}"
    (body,) = recorder.bodies()
    assert set(body) == {"query"}
    query = body["query"]
    assert f"Get {{ {COLLECTION}(" in query
    assert "nearVector: {vector: [0.1, -0.2, 0.3], distance: 0.6}" in query
    assert f'where: {{path: ["review_id"], operator: ContainsAny, valueText: ["{rid(1)}", "{rid(2)}", "{rid(3)}"]}}' in query
    assert "limit: 5" in query
    assert "review_id comment _additional { distance }" in query


def test_search_never_sends_a_seller_order_or_customer_id():
    recorder = Recorder(lambda r: graphql_answer())
    complaints.search(recorder.client(), COLLECTION, VECTOR, [rid(1)], timeout=2)
    query = recorder.bodies()[0]["query"]
    for word in ("seller", "order", "customer", "product"):
        assert word not in query.lower()


@pytest.mark.parametrize("bad", ["", "ABCDEF" * 6, rid(1)[:-1], rid(1) + "0", '"]}) { x', rid(1)[:-1] + "g",
                                 rid(1) + "\n"])
def test_search_leaves_a_review_id_that_is_not_32_hex_characters_out_of_the_query(bad):
    recorder = Recorder(lambda r: graphql_answer())
    complaints.search(recorder.client(), COLLECTION, VECTOR, [rid(1), bad], timeout=2)
    query = recorder.bodies()[0]["query"]
    assert json.dumps([rid(1)]) in query
    if bad:
        assert json.dumps(bad)[1:-1] not in query.replace(rid(1), "")


def test_search_with_no_usable_id_makes_no_request():
    recorder = Recorder()
    assert complaints.search(recorder.client(), COLLECTION, VECTOR, ["not-an-id"], timeout=2) == []
    assert complaints.search(recorder.client(), COLLECTION, VECTOR, [], timeout=2) == []
    assert recorder.requests == []


def test_search_keeps_only_candidates_within_the_distance_closest_first_at_most_five():
    candidates = [rid(n) for n in range(1, 9)]
    recorder = Recorder(lambda r: graphql_answer(
        (rid(99), 0.01),  # not a candidate: dropped whatever Weaviate says
        (rid(1), 0.61),  # over 0.60: dropped
        (rid(2), 0.60),  # exactly 0.60: kept
        (rid(3), 0.50), (rid(4), 0.10), (rid(5), 0.20), (rid(6), 0.30), (rid(7), 0.40),
        (rid(8), "0.05"),  # distance not a number: dropped
        (rid(4), 0.15),  # the same review twice: once, at its closest
    ))
    hits = complaints.search(recorder.client(), COLLECTION, VECTOR, candidates, timeout=2)
    assert [(h.review_id, h.distance) for h in hits] == [
        (rid(4), 0.10), (rid(5), 0.20), (rid(6), 0.30), (rid(7), 0.40), (rid(3), 0.50)]


@pytest.mark.parametrize("answer, kind", [
    (lambda r: httpx.Response(401), "unauthorized"),
    (lambda r: httpx.Response(403), "unauthorized"),
    (lambda r: httpx.Response(429), "rate_limited"),
    (lambda r: httpx.Response(500), "http_500"),
    (lambda r: httpx.Response(302, headers={"Location": "https://elsewhere.invalid/"}), "http_302"),
    (lambda r: httpx.Response(200, content=b"<html>not json</html>"), "bad_response"),
    (lambda r: httpx.Response(200, json={"errors": [{"message": "no such class"}]}), "graphql_error"),
    (lambda r: httpx.Response(200, json={"data": {"Get": {"Other": []}}}), "bad_response"),
    (lambda r: httpx.Response(200, json={"data": {"Get": {COLLECTION: [1, 2]}}}), "bad_response"),
    (lambda r: httpx.Response(200, json=[1]), "bad_response"),
])
def test_every_search_failure_is_unavailable(answer, kind):
    recorder = Recorder(answer)
    with pytest.raises(complaints.ComplaintsUnavailable) as caught:
        complaints.search(recorder.client(), COLLECTION, VECTOR, [rid(1)], timeout=2)
    assert caught.value.kind == kind
    assert len(recorder.requests) == 1  # no retry, no redirect followed


@pytest.mark.parametrize("error, kind", [
    (httpx.ReadTimeout("slow"), "timeout"),
    (httpx.ConnectTimeout("slow"), "timeout"),
    (httpx.ConnectError("refused"), "unreachable"),
])
def test_a_timeout_or_network_error_is_unavailable(error, kind):
    def fail(request):
        raise error

    with pytest.raises(complaints.ComplaintsUnavailable) as caught:
        complaints.search(Recorder(fail).client(), COLLECTION, VECTOR, [rid(1)], timeout=2)
    assert caught.value.kind == kind


def test_the_search_timeout_is_passed_to_the_request():
    seen = []
    recorder = Recorder(lambda r: (seen.append(r.extensions["timeout"]), graphql_answer())[1])
    complaints.search(recorder.client(), COLLECTION, VECTOR, [rid(1)], timeout=2.5)
    assert seen == [{"connect": 2.5, "read": 2.5, "write": 2.5, "pool": 2.5}]


def test_a_vector_that_is_not_finite_is_never_sent():
    recorder = Recorder()
    with pytest.raises(complaints.ComplaintsUnavailable) as caught:
        complaints.search(recorder.client(), COLLECTION, [0.1, float("nan")], [rid(1)], timeout=2)
    assert caught.value.kind == "bad_vector" and recorder.requests == []


def test_the_client_refuses_a_url_that_is_not_https():
    with pytest.raises(weaviate.WeaviateUnavailable):
        weaviate.WeaviateClient("http://cluster.example.invalid", KEY)


def test_only_the_configured_collection_is_ever_touched():
    recorder = Recorder()
    client = recorder.client()
    for call in (lambda: complaints.delete_collection(client, "Other"),
                 lambda: complaints.ensure_collection(client, "Other"),
                 lambda: complaints.write_objects(client, "Other", []),
                 lambda: complaints.search(client, "Other", VECTOR, [rid(1)], timeout=1)):
        with pytest.raises(ValueError):
            call()
    assert recorder.requests == []


def test_the_collection_has_the_spec_fields_no_vectorizer_and_cosine_distance():
    recorder = Recorder()
    complaints.ensure_collection(recorder.client(), COLLECTION)
    (request,) = recorder.requests
    assert request.method == "POST" and str(request.url) == URL + "/v1/schema"
    (body,) = recorder.bodies()
    assert body["class"] == COLLECTION and body["vectorizer"] == "none"
    assert body["vectorIndexConfig"] == {"distance": "cosine"}
    assert [(p["name"], p["dataType"], p.get("tokenization")) for p in body["properties"]] == [
        ("review_id", ["text"], "field"), ("score", ["int"], None),
        ("answered_on", ["text"], "field"), ("comment", ["text"], None)]


def test_delete_names_only_the_collection_and_accepts_a_missing_one():
    recorder = Recorder(lambda r: httpx.Response(404))
    complaints.delete_collection(recorder.client(), COLLECTION)
    (request,) = recorder.requests
    assert request.method == "DELETE" and str(request.url) == f"{URL}/v1/schema/{COLLECTION}"


def obj(n, score=1, comment="Atrasou", vector=(0.5, 0.5)):
    return complaints.ComplaintObject(rid(n), score, date(2026, 5, n), comment, list(vector))


def test_write_objects_sends_exactly_the_spec_fields_in_batches():
    recorder = Recorder(lambda r: httpx.Response(200, json=[{"result": {}}] * len(json.loads(r.content)["objects"])))
    written = complaints.write_objects(recorder.client(), COLLECTION, [obj(1), obj(2), obj(3)], batch_size=2)
    assert written == 3
    batches = recorder.bodies()
    assert [len(b["objects"]) for b in batches] == [2, 1]
    first = batches[0]["objects"][0]
    assert set(first) == {"class", "id", "properties", "vector"}
    assert set(first["properties"]) == {"review_id", "score", "answered_on", "comment"}
    assert first["properties"] == {"review_id": rid(1), "score": 1, "answered_on": "2026-05-01",
                                   "comment": "Atrasou"}
    assert first["id"] == complaints.object_id(rid(1)) == complaints.object_id(rid(1))
    assert first["id"] != complaints.object_id(rid(2))
    assert all(str(r.url) == URL + "/v1/batch/objects" for r in recorder.requests)


def test_an_object_weaviate_rejects_fails_the_write():
    recorder = Recorder(lambda r: httpx.Response(200, json=[
        {"result": {}}, {"result": {"errors": {"error": [{"message": "bad vector"}]}}}]))
    with pytest.raises(complaints.ComplaintsUnavailable) as caught:
        complaints.write_objects(recorder.client(), COLLECTION, [obj(1), obj(2)])
    assert caught.value.kind == "write_rejected"


# --- §18 #21: the build retries a 429 only; the search never does --------------------------------

def ok_batch(request):
    return httpx.Response(200, json=[{"result": {}}] * len(json.loads(request.content)["objects"]))


def refuse_first(times, then):
    count = {"n": 0}

    def handler(request):
        count["n"] += 1
        return httpx.Response(429) if count["n"] <= times else then(request)

    return handler


@pytest.fixture
def waits(monkeypatch):
    slept = []
    monkeypatch.setattr(complaints, "_sleep", slept.append)
    return slept


def test_a_rate_limited_write_is_sent_again_after_a_wait(waits):
    recorder = Recorder(refuse_first(2, ok_batch))
    assert complaints.write_objects(recorder.client(), COLLECTION, [obj(1), obj(2)]) == 2
    assert waits == [2.0, 5.0]
    assert len(recorder.requests) == 3
    assert recorder.bodies()[0] == recorder.bodies()[2]  # the same batch, unchanged


def test_a_write_still_refused_after_five_waits_fails_as_rate_limited(waits):
    recorder = Recorder(lambda r: httpx.Response(429))
    with pytest.raises(complaints.ComplaintsUnavailable) as caught:
        complaints.write_objects(recorder.client(), COLLECTION, [obj(1)])
    assert caught.value.kind == "rate_limited"
    assert waits == list(complaints.BUILD_RETRY_WAITS)
    assert len(recorder.requests) == 6


@pytest.mark.parametrize("status, kind", [(500, "http_500"), (401, "unauthorized")])
def test_any_other_write_failure_is_not_retried(waits, status, kind):
    recorder = Recorder(lambda r: httpx.Response(status))
    with pytest.raises(complaints.ComplaintsUnavailable) as caught:
        complaints.write_objects(recorder.client(), COLLECTION, [obj(1)])
    assert caught.value.kind == kind
    assert waits == [] and len(recorder.requests) == 1


def test_creating_and_deleting_the_collection_also_wait_on_429(waits):
    recorder = Recorder(refuse_first(1, lambda r: httpx.Response(200, json={})))
    complaints.ensure_collection(recorder.client(), COLLECTION)
    recorder2 = Recorder(refuse_first(1, lambda r: httpx.Response(404)))
    complaints.delete_collection(recorder2.client(), COLLECTION)
    assert waits == [2.0, 2.0]
    assert len(recorder.requests) == 2 and len(recorder2.requests) == 2


def test_the_search_is_never_retried_on_429(waits):
    recorder = Recorder(lambda r: httpx.Response(429))
    with pytest.raises(complaints.ComplaintsUnavailable) as caught:
        complaints.search(recorder.client(), COLLECTION, VECTOR, [rid(1)], timeout=2)
    assert caught.value.kind == "rate_limited"
    assert waits == [] and len(recorder.requests) == 1


# --- T23: the build command (spec §6.3, §13 OQ-25) ----------------------------------------------

import hashlib  # noqa: E402

from app.modules.investigations import complaints_index  # noqa: E402
from app.modules.risks import service  # noqa: E402
from tests.test_llm_embeddings import FakeEmbeddingClient  # noqa: E402
from tests.test_review_evidence import build as build_db  # noqa: E402,F401
from tests.test_review_evidence import past, review  # noqa: E402
from tests.test_risk_orders import fresh_cache, make_db, open_db, rk2_order  # noqa: E402,F401


def build_reviews():
    """Five past reviews: one names a person, one has a phone number, one is after D."""
    pairs = [rk2_order("t1"), past("ps1"), past("ps2"), past("ps3")]
    reviews = [review(rid(1), "ps1", text="Atrasou muito", score=1),
               review(rid(2), "ps2", text="Liguei no (11) 98765-4321", score=2),
               review(rid(3), "ps3", text="Falei com a Sra. Helena", score=1),
               review(rid(4), "ps3", text="Chegou antes do prazo", score=5),
               review(rid(5), "ps1", text="Nunca chegou", answered="2026-07-02 10:00:00")]
    return pairs, reviews


def weaviate_ok(request):
    if request.url.path == "/v1/batch/objects":
        return httpx.Response(200, json=[{"result": {}}] * len(json.loads(request.content)["objects"]))
    return httpx.Response(200, json={})


def run_build(db, openai_client, recorder, **kwargs):
    return complaints_index.build(db, openai_client=openai_client, weaviate_client=recorder.client(),
                                  collection=COLLECTION, model="m", dimensions=2, as_of=service.DATA_DATE,
                                  **kwargs)


def test_build_writes_each_screened_review_with_exactly_five_fields_and_a_vector(build_db, open_db):
    db = open_db(build_db(*build_reviews()))
    openai_client, recorder = FakeEmbeddingClient(), Recorder(weaviate_ok)
    result = run_build(db, openai_client, recorder, batch_size=2)
    assert result == complaints_index.BuildResult(read=4, screened_out=1, written=3)
    assert [len(call["input"]) for call in openai_client.calls] == [2, 1]  # embedded in batches
    sent = [text for call in openai_client.calls for text in call["input"]]
    assert "Falei com a Sra. Helena" not in sent and all("98765" not in t for t in sent)
    assert [(r.method, r.url.path) for r in recorder.requests] == [
        ("DELETE", f"/v1/schema/{COLLECTION}"), ("POST", "/v1/schema"), ("POST", "/v1/batch/objects")]
    objects = recorder.bodies()[2]["objects"]
    assert [o["properties"]["review_id"] for o in objects] == [rid(1), rid(2), rid(4)]
    for o in objects:
        assert set(o) == {"class", "id", "properties", "vector"} and o["class"] == COLLECTION
        assert set(o["properties"]) == {"review_id", "score", "answered_on", "comment"}
        assert o["id"] == complaints.object_id(o["properties"]["review_id"])
        assert len(o["vector"]) == 2
    assert "[removed]" in objects[1]["properties"]["comment"]
    everything = json.dumps(recorder.bodies())
    for word in ("seller", "order", "customer", "t1", "ps1"):
        assert word not in everything


def test_build_names_no_collection_but_its_own(build_db, open_db):
    db = open_db(build_db(*build_reviews()))
    recorder = Recorder(weaviate_ok)
    run_build(db, FakeEmbeddingClient(), recorder)
    for request, body in zip(recorder.requests, recorder.bodies()):
        assert request.url.path in (f"/v1/schema/{COLLECTION}", "/v1/schema", "/v1/batch/objects")
        if request.url.path == "/v1/schema":
            assert body["class"] == COLLECTION
        if body and "objects" in body:
            assert {o["class"] for o in body["objects"]} == {COLLECTION}


def test_build_a_failure_in_write_batch_2_deletes_the_collection_and_raises(build_db, open_db):
    db = open_db(build_db(*build_reviews()))
    batches = []

    def second_fails(request):
        if request.url.path == "/v1/batch/objects":
            batches.append(request)
            if len(batches) == 2:
                return httpx.Response(500)
        return weaviate_ok(request)

    recorder = Recorder(second_fails)
    with pytest.raises(complaints.ComplaintsUnavailable):
        run_build(db, FakeEmbeddingClient(), recorder, write_batch_size=2)
    assert [(r.method, r.url.path) for r in recorder.requests] == [
        ("DELETE", f"/v1/schema/{COLLECTION}"), ("POST", "/v1/schema"),
        ("POST", "/v1/batch/objects"), ("POST", "/v1/batch/objects"),
        ("DELETE", f"/v1/schema/{COLLECTION}")]


def test_build_an_embedding_failure_never_touches_weaviate(build_db, open_db):
    db = open_db(build_db(*build_reviews()))
    recorder = Recorder(weaviate_ok)
    with pytest.raises(RuntimeError):
        run_build(db, FakeEmbeddingClient(error=RuntimeError("down")), recorder)
    assert recorder.requests == []


def test_build_main_without_settings_exits_1_and_sends_nothing(monkeypatch, capsys):
    from app.core import llm

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-used")
    llm.get_llm_client.cache_clear()
    try:
        assert complaints_index.main() == 1
    finally:
        llm.get_llm_client.cache_clear()
    assert "not built" in capsys.readouterr().out


def test_build_main_reads_the_database_read_only_and_leaves_it_unchanged(build_db, monkeypatch, capsys):
    from app.core import llm

    path = build_db(*build_reviews())
    before = hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_size
    recorder = Recorder(weaviate_ok)
    monkeypatch.setenv("DATABASE_PATH", str(path))
    monkeypatch.setattr(llm, "get_llm_client", lambda: FakeEmbeddingClient())
    monkeypatch.setattr(complaints, "connect", lambda: (recorder.client(), COLLECTION))
    assert complaints_index.main() == 0
    out = capsys.readouterr().out
    assert "4 reviews read, 1 screened out, 3 written" in out
    assert KEY not in out and URL not in out
    assert (hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_size) == before


def test_build_main_reports_the_failure_kind_only(build_db, monkeypatch, capsys):
    from app.core import llm

    path = build_db(*build_reviews())
    recorder = Recorder(lambda r: httpx.Response(401))
    monkeypatch.setenv("DATABASE_PATH", str(path))
    monkeypatch.setattr(llm, "get_llm_client", lambda: FakeEmbeddingClient())
    monkeypatch.setattr(complaints, "connect", lambda: (recorder.client(), COLLECTION))
    assert complaints_index.main() == 1
    out = capsys.readouterr().out
    assert "(unauthorized)" in out and KEY not in out and URL not in out
