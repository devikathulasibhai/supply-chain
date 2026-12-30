"""OV-08: expected demand, service and HTTP (spec tasks/work/OV-08/spec.md §§6–8, plan §9)."""

import json
import sqlite3
import sys
from datetime import date, timedelta
from itertools import count

import httpx
import openai
import pytest
from fastapi.testclient import TestClient
from openai.types.chat import ChatCompletionMessage

from app.core import llm
from app.db.olist import TABLES
from app.main import app
from app.modules.outlook import forecast as fc
from app.modules.outlook import service
from tests.test_investigation_agent import Script, completion, tools

TABLE_DEFS = {table.name: table for table in TABLES}
D = date(2018, 6, 30)
TABLE_NAMES = (
    "olist_orders",
    "olist_order_items",
    "olist_products",
    "olist_product_category_name_translation",
    "olist_customers",
)


def _create(conn: sqlite3.Connection, name: str) -> None:
    table = TABLE_DEFS[name]
    cols = ", ".join(f'"{col}" {kind}' for col, kind in table.columns)
    conn.execute(f'CREATE TABLE "{name}" ({cols})')


class Data:
    """Rows for a small Olist-shaped database.

    ``sale(day, units=…)`` adds one order placed on ``day`` holding ``units`` items.
    """

    def __init__(self) -> None:
        self.orders: list[tuple[str, str, str, str]] = []
        self.items: list[tuple[str, int, str]] = []
        self.products: list[tuple[str, str | None]] = [("p1", "cama_mesa_banho")]
        self.translations: list[tuple[str, str]] = [("cama_mesa_banho", "bed_bath_table")]
        self.customers: dict[str, str | None] = {}
        self._ids = count(1)

    def product(self, product_id: str, category: str | None, english: str | None = None) -> "Data":
        self.products.append((product_id, category))
        if category is not None and english is not None:
            self.translations.append((category, english))
        return self

    def sale(self, day: date, units: int = 1, product: str = "p1", state: str | None = "SP",
             status: str = "delivered", stamp: str | None = None) -> str:
        order_id = f"o{next(self._ids)}"
        customer_id = f"c-{order_id}"
        self.customers[customer_id] = state
        self.orders.append((order_id, customer_id, status, stamp or f"{day.isoformat()} 12:00:00"))
        self.items.extend((order_id, n, product) for n in range(1, units + 1))
        return order_id

    def daily(self, start: date, days: int, units: int, **kwargs) -> "Data":
        for k in range(days):
            self.sale(start + timedelta(days=k), units, **kwargs)
        return self


def steady(days: int = 200, units: int = 2) -> Data:
    """``units`` a day on each of the ``days`` days ending on D."""
    return Data().daily(D - timedelta(days=days - 1), days, units)


@pytest.fixture
def make_db(tmp_path):
    builds = count(1)

    def build(data: Data, skip: tuple[str, ...] = ()):
        path = tmp_path / f"olist-{next(builds)}.db"
        conn = sqlite3.connect(path)
        for name in TABLE_NAMES:
            if name not in skip:
                _create(conn, name)
        inserts = {
            "olist_orders": (
                "INSERT INTO olist_orders (order_id, customer_id, order_status, order_purchase_timestamp)"
                " VALUES (?, ?, ?, ?)",
                data.orders,
            ),
            "olist_order_items": (
                "INSERT INTO olist_order_items (order_id, order_item_id, product_id, seller_id)"
                " VALUES (?, ?, ?, 's1')",
                data.items,
            ),
            "olist_products": (
                "INSERT INTO olist_products (product_id, product_category_name) VALUES (?, ?)",
                data.products,
            ),
            "olist_product_category_name_translation": (
                "INSERT INTO olist_product_category_name_translation"
                " (product_category_name, product_category_name_english) VALUES (?, ?)",
                data.translations,
            ),
            "olist_customers": (
                "INSERT INTO olist_customers (customer_id, customer_state) VALUES (?, ?)",
                list(data.customers.items()),
            ),
        }
        for name, (sql, rows) in inserts.items():
            if name not in skip:
                conn.executemany(sql, rows)
        conn.commit()
        conn.close()
        return path

    return build


@pytest.fixture
def open_db():
    """Open a database the way get_db does: read-only, rows by column name."""
    opened = []

    def connect(path):
        conn = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        opened.append(conn)
        return conn

    yield connect
    for conn in opened:
        conn.close()


@pytest.fixture
def client(make_db, monkeypatch):
    def build(data: Data, **kwargs) -> TestClient:
        monkeypatch.setenv("DATABASE_PATH", str(make_db(data, **kwargs)))
        return TestClient(app)

    return build


def get_outlook(client_for, data: Data, **kwargs):
    return client_for(data, **kwargs).get("/api/demand/outlook")


# --- Service: the series (spec §7.1) -----------------------------------------------------


def test_BR110_series_counts_every_item_line_of_every_status(make_db, open_db):
    data = Data()
    data.sale(D, units=3)
    data.sale(D, units=2, status="canceled")
    data.sale(D - timedelta(days=1), units=1, status="unavailable")
    series = service.daily_units_to(open_db(make_db(data)), D)
    assert series == {D: 5, D - timedelta(days=1): 1}


def test_BR111_series_ends_on_D(make_db, open_db):
    data = Data()
    data.sale(D, stamp=f"{D.isoformat()} 23:59:59")
    data.sale(D + timedelta(days=1), stamp=f"{(D + timedelta(days=1)).isoformat()} 00:00:00")
    data.sale(date(2018, 10, 17))
    series = service.daily_units_to(open_db(make_db(data)), D)
    assert series == {D: 1}


def test_series_starts_on_the_first_order_day(make_db, open_db):
    data = Data()
    data.sale(date(2016, 9, 4))
    data.sale(D)
    series = service.daily_units_to(open_db(make_db(data)), D)
    assert series == {date(2016, 9, 4): 1, D: 1}


def test_series_is_empty_with_no_orders_or_only_later_orders(make_db, open_db):
    assert service.daily_units_to(open_db(make_db(Data())), D) == {}
    later = Data()
    later.sale(D + timedelta(days=3))
    assert service.daily_units_to(open_db(make_db(later)), D) == {}


@pytest.mark.parametrize("skip", ["olist_orders", "olist_order_items"])
def test_BR128_missing_table_is_unavailable(make_db, open_db, skip):
    data = steady(60)
    with pytest.raises(service.ExpectedDemandUnavailable):
        service.daily_units_to(open_db(make_db(data, skip=(skip,))), D)


# Stored text that the date bounds select but that is not an ISO date: inside the range
# (an impossible day), or sorting first (read as the first order day). Text such as
# "30/06/2018" sorts after "2018-07-01" and is never selected.
BAD_STAMPS = ["2018-06-31 10:00:00", "1/1/2017 10:00"]


@pytest.mark.parametrize("stamp", BAD_STAMPS)
def test_BR128_non_iso_date_is_unavailable(make_db, open_db, stamp):
    data = steady(60)
    data.sale(D, stamp=stamp)
    with pytest.raises(service.ExpectedDemandUnavailable):
        service.daily_units_to(open_db(make_db(data)), D)


def test_enough_sales_from_twenty_units_in_the_56_days():
    days = fc.history(D)
    nineteen = {day: 1 for day in days[:19]}
    assert service.has_enough_sales(nineteen, D) is False
    twenty = {day: 1 for day in days[:20]}
    assert service.has_enough_sales(twenty, D) is True
    # Units before the 56 days do not count.
    early = {D - timedelta(days=56): 100, **nineteen}
    assert service.has_enough_sales(early, D) is False


def test_last_28_total_is_the_28_days_ending_on_D():
    series = {D - timedelta(days=k): 1 for k in range(40)}
    assert service.last_28_total(series, D) == 28


# --- Service: change breakdown (spec §7.1 step 5) ----------------------------------------


def breakdown_data() -> Data:
    data = Data()
    data.product("p2", "beleza_saude", "health_beauty")
    data.product("p3", "brinquedos")  # no translation: the stored name is shown
    data.product("p4", None)  # no category: "Uncategorised"
    last, previous = D - timedelta(days=5), D - timedelta(days=40)
    data.sale(last, units=9, product="p1", state="RJ")
    data.sale(previous, units=2, product="p1", state="RJ")
    data.sale(last, units=1, product="p2", state="SP")
    data.sale(previous, units=6, product="p2", state="SP")
    data.sale(last, units=4, product="p3", state="MG")
    data.sale(previous, units=4, product="p3", state="MG")
    data.sale(last, units=3, product="p4", state="MG")
    data.sale(D - timedelta(days=60), units=50, product="p2", state="SP")  # before the 56 days
    data.sale(D + timedelta(days=1), units=50, product="p3", state="MG")  # after D
    return data


def test_breakdown_by_category_uses_display_names(make_db, open_db):
    result = service.change_breakdown(open_db(make_db(breakdown_data())), "category", D)
    assert result.rises == [
        service.BreakdownRow(name="bed_bath_table", units=9, previous_units=2),
        service.BreakdownRow(name="Uncategorised", units=3, previous_units=0),
    ]
    assert result.falls == [service.BreakdownRow(name="health_beauty", units=1, previous_units=6)]


def test_breakdown_by_customer_state(make_db, open_db):
    result = service.change_breakdown(open_db(make_db(breakdown_data())), "customer_state", D)
    assert result.rises == [
        service.BreakdownRow(name="RJ", units=9, previous_units=2),
        service.BreakdownRow(name="MG", units=7, previous_units=4),
    ]
    assert result.falls == [service.BreakdownRow(name="SP", units=1, previous_units=6)]


def test_breakdown_keeps_the_five_largest_each_way(make_db, open_db):
    data = Data()
    for n in range(7):
        data.product(f"r{n}", f"rise_{n}")
        data.sale(D - timedelta(days=1), units=n + 1, product=f"r{n}")
    result = service.change_breakdown(open_db(make_db(data)), "category", D)
    assert [row.name for row in result.rises] == [f"rise_{n}" for n in (6, 5, 4, 3, 2)]
    assert result.falls == []


def test_breakdown_refuses_any_other_grouping(make_db, open_db):
    with pytest.raises(KeyError):
        service.change_breakdown(open_db(make_db(Data())), "customer_city", D)  # type: ignore[arg-type]


def test_breakdown_missing_table_is_unavailable(make_db, open_db):
    db = open_db(make_db(breakdown_data(), skip=("olist_customers",)))
    with pytest.raises(service.ExpectedDemandUnavailable):
        service.change_breakdown(db, "customer_state", D)


# --- HTTP: GET /api/demand/outlook (spec §6.1, §8) ---------------------------------------


def test_AC115_GET_gives_the_standard_estimate_for_D_plus_1_to_D_plus_28(client):
    response = get_outlook(client, steady(200, 2))
    assert response.status_code == 200
    body = response.json()
    assert body["data_date"] == "2018-06-30"
    assert body["period"] == {"start": "2018-07-01", "end": "2018-07-28"}
    assert body["enough_sales"] is True
    estimate = body["estimate"]
    assert estimate["method"] == "recent_average"
    assert estimate["method_label"] == "Recent average"
    assert estimate["total"] == 56
    assert estimate["low"] <= estimate["total"] <= estimate["high"]
    assert estimate["accuracy"] == {"average_error_percent": 0.0, "ranges_held": 9, "tests": 9}
    assert estimate["uncertain"] is False
    assert [e["date"] for e in body["expected"]] == [
        (D + timedelta(days=k)).isoformat() for k in range(1, 29)
    ]
    assert sum(e["units"] for e in body["expected"]) == estimate["total"]
    assert len(body["recorded"]) == 56
    assert body["recorded"][0]["date"] == "2018-05-06"
    assert body["recorded"][-1]["date"] == "2018-06-30"


def test_AC115_estimate_matches_the_forecast_module(client, make_db, open_db):
    data = steady(300, 3)
    for k in range(0, 300, 9):
        data.sale(D - timedelta(days=k), units=k % 7)  # an uneven pattern
    body = get_outlook(client, data).json()
    series = service.daily_units_to(open_db(make_db(data)), D)
    result = fc.forecast("recent_average", series, D)
    assert (body["estimate"]["total"], body["estimate"]["low"], body["estimate"]["high"]) == (
        result.total, result.low, result.high,
    )
    assert body["estimate"]["accuracy"]["tests"] == result.accuracy.tests
    assert [e["units"] for e in body["expected"]] == result.daily


def test_AC118_last_28_total_is_the_28_days_ending_on_D(client):
    data = steady(200, 2)
    data.sale(D - timedelta(days=27), units=5)  # inside the 28 days
    data.sale(D - timedelta(days=28), units=7)  # the day before them
    body = get_outlook(client, data).json()
    assert body["last_28_total"] == 28 * 2 + 5


def test_recorded_days_include_zero_days(client):
    data = Data()
    data.sale(D, units=25)
    body = get_outlook(client, data).json()
    assert len(body["recorded"]) == 56
    assert sum(d["units"] for d in body["recorded"]) == 25
    assert body["recorded"][0] == {"date": "2018-05-06", "units": 0}


@pytest.mark.parametrize(("units", "enough"), [(19, False), (20, True)])
def test_AC120_too_few_sales_give_no_estimate(client, units, enough):
    data = Data()
    for k in range(units):
        data.sale(D - timedelta(days=k))
    data.sale(D - timedelta(days=80), units=100)  # before the 56 days: does not count
    body = get_outlook(client, data).json()
    assert body["enough_sales"] is enough
    if enough:
        assert body["estimate"] is not None
        assert len(body["expected"]) == 28
    else:
        assert body["estimate"] is None
        assert body["expected"] == []
        assert len(body["recorded"]) == 56
        assert sum(d["units"] for d in body["recorded"]) == 19


def test_AC120_no_orders_at_all_is_too_few_sales(client):
    body = get_outlook(client, Data()).json()
    assert body["enough_sales"] is False
    assert body["estimate"] is None
    assert body["last_28_total"] == 0


def test_AC121_sales_after_D_change_no_figure(client):
    before = get_outlook(client, steady(200, 2)).json()
    later = steady(200, 2)
    later.sale(D + timedelta(days=1), units=40)
    later.sale(date(2018, 10, 17), units=40)
    later.daily(D + timedelta(days=2), 60, 9)
    assert get_outlook(client, later).json() == before


def test_too_little_history_gives_no_accuracy(client):
    body = get_outlook(client, steady(70, 2)).json()  # no test date has 56 earlier days
    assert body["enough_sales"] is True
    estimate = body["estimate"]
    assert estimate["accuracy"] is None
    assert estimate["low"] == estimate["high"] == estimate["total"]
    assert estimate["uncertain"] is False


@pytest.mark.parametrize("skip", ["olist_orders", "olist_order_items"])
def test_AC132_missing_table_gives_503_never_zero(client, skip):
    response = get_outlook(client, steady(60), skip=(skip,))
    assert response.status_code == 503
    assert response.json() == {
        "detail": {
            "code": "EXPECTED_DEMAND_UNAVAILABLE",
            "message": "Expected demand is not available right now",
        }
    }


@pytest.mark.parametrize("stamp", BAD_STAMPS)
def test_AC132_non_iso_date_gives_503(client, stamp):
    data = steady(60)
    data.sale(D, stamp=stamp)
    response = get_outlook(client, data)
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "EXPECTED_DEMAND_UNAVAILABLE"


def test_AC127_GET_never_imports_the_agent_or_calls_the_AI(client, monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("the AI was called")

    for name in ("get_llm_client", "chat_completion", "chat_model"):
        if hasattr(llm, name):
            monkeypatch.setattr(llm, name, refuse)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delitem(sys.modules, "app.modules.outlook.agent", raising=False)
    response = get_outlook(client, steady(200, 2))
    assert response.status_code == 200
    assert "app.modules.outlook.agent" not in sys.modules


def test_AC134_GET_works_with_no_openai_key(client, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "")
    assert get_outlook(client, steady(200, 2)).status_code == 200


def test_GET_writes_nothing(client, make_db, monkeypatch):
    path = make_db(steady(200, 2))
    before = path.read_bytes()
    monkeypatch.setenv("DATABASE_PATH", str(path))
    assert TestClient(app).get("/api/demand/outlook").status_code == 200
    assert path.read_bytes() == before


def test_OV07_demand_trend_is_unchanged_beside_the_outlook(client):
    test_client = client(steady(200, 2))
    assert test_client.get("/api/demand/trend").status_code == 200
    assert test_client.get("/api/demand/outlook").status_code == 200


# --- POST /api/demand/outlook/agent (T10; spec §6.1, §6.6, §8) ---------------------------

AGENT_URL = "/api/demand/outlook/agent"
_REQUEST = httpx.Request("POST", "https://example.invalid/v1")
TEXT = "Units went from {history.previous_28_total} to {history.last_28_total}."
AGENT_DOWN = {"code": "DEMAND_AGENT_UNAVAILABLE",
              "message": "The demand agent is not available right now"}


def agent_answer(method="recent_average", explanation=TEXT, *, finish="stop", refusal=None,
                 content=None):
    text = content if content is not None else json.dumps(
        {"method": method, "explanation": explanation, "figures": []})
    return completion(ChatCompletionMessage(role="assistant", content=text, refusal=refusal), finish)


def method_tested(method="recent_average"):
    return tools(("test_method", json.dumps({"method": method})))


@pytest.fixture
def fake_ai(monkeypatch):
    """Route the agent's model calls to a scripted fake client; never the real API."""
    from app.modules.outlook import agent

    def install(script: Script) -> Script:
        monkeypatch.setattr(agent, "get_llm_client", lambda: script)
        return script

    return install


@pytest.fixture
def no_key(monkeypatch):
    """No OpenAI key, whatever the environment or .env holds; the shared client is rebuilt."""
    monkeypatch.setattr(llm, "openai_api_key", lambda: None)
    llm.get_llm_client.cache_clear()
    yield
    llm.get_llm_client.cache_clear()


def test_AC122_POST_gives_a_ready_result(client, fake_ai):
    script = fake_ai(Script(method_tested(), agent_answer()))
    response = client(steady(200, 2)).post(AGENT_URL)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["estimate"]["method"] == "recent_average"
    assert body["explanation_text"] == "Units went from 56 to 56."
    assert body["checks"] == ["Recent demand", "Tested: Recent average"]
    assert len(script.calls) == 2


def test_POST_gives_no_better_estimate(client, fake_ai):
    fake_ai(Script(method_tested(), agent_answer("recent_trend")))
    body = client(steady(200, 2)).post(AGENT_URL).json()
    assert body["status"] == "no_better_estimate"
    assert body["estimate"] is None and body["figures"] is None
    assert body["standard"]["method"] == "recent_average"
    assert body["checks"] == ["Recent demand", "Tested: Recent average"]


def test_POST_gives_no_estimate(client, fake_ai):
    fake_ai(Script(method_tested(), agent_answer(explanation="Units rose because of {history.last_28_total}.")))
    body = client(steady(200, 2)).post(AGENT_URL).json()
    assert body == {"status": "no_estimate", "standard": None, "estimate": None,
                    "explanation": None, "explanation_text": None, "figures": None, "checks": []}


def test_TOO_FEW_SALES_POST_answers_422_with_no_AI_call(client, fake_ai):
    script = fake_ai(Script())
    data = Data().daily(D - timedelta(days=18), 19, 1)
    response = client(data).post(AGENT_URL)
    assert response.status_code == 422
    assert response.json()["detail"] == {"code": "TOO_FEW_SALES",
                                         "message": "There are too few sales to estimate demand."}
    assert script.calls == []


def test_AC132_POST_with_unreadable_data_answers_503_expected_demand(client, fake_ai):
    script = fake_ai(Script())
    response = client(Data(), skip=("olist_orders",)).post(AGENT_URL)
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "EXPECTED_DEMAND_UNAVAILABLE"
    assert script.calls == []


def test_AC129_no_key_answers_503_and_GET_still_answers_200(client, no_key):
    test_client = client(steady(200, 2))
    response = test_client.post(AGENT_URL)
    assert response.status_code == 503
    assert response.json()["detail"] == AGENT_DOWN
    assert test_client.get("/api/demand/outlook").status_code == 200


@pytest.mark.parametrize("step", [
    openai.APITimeoutError(_REQUEST),
    openai.RateLimitError("slow down", response=httpx.Response(429, request=_REQUEST), body=None),
    openai.InternalServerError("boom", response=httpx.Response(500, request=_REQUEST), body=None),
    openai.APIConnectionError(request=_REQUEST),
    agent_answer(refusal="I can't help with that.", content=""),
    agent_answer(content="not json"),
    agent_answer(finish="length"),
], ids=["timeout", "rate_limit", "api_error", "connection", "refusal", "invalid_json", "length"])
def test_AC129_each_AI_failure_answers_503_and_GET_still_answers_200(client, fake_ai, step):
    fake_ai(Script(method_tested(), step, step))  # the call and its one retry
    test_client = client(steady(200, 2))
    response = test_client.post(AGENT_URL)
    assert response.status_code == 503
    assert response.json()["detail"] == AGENT_DOWN
    assert test_client.get("/api/demand/outlook").status_code == 200


def test_AC128_POST_writes_nothing(client, make_db, fake_ai, monkeypatch):
    fake_ai(Script(method_tested(), agent_answer()))
    path = make_db(steady(200, 2))
    before = path.read_bytes()
    monkeypatch.setenv("DATABASE_PATH", str(path))
    assert TestClient(app).post(AGENT_URL).json()["status"] == "ready"
    assert path.read_bytes() == before


def test_POST_takes_no_input(client, fake_ai):
    fake_ai(Script(method_tested(), agent_answer()))
    response = client(steady(200, 2)).post(AGENT_URL, json={"as_of": "2018-10-01", "method": "x"})
    assert response.status_code == 200
    assert response.json()["estimate"]["method"] == "recent_average"
