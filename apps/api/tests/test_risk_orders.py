"""OV-04 (#55): GET /api/risks/orders and its service (spec tasks/work/OV-04/OV-04/spec.md §§6–8, plan §9)."""

import hashlib
import os
import sqlite3
from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.db.olist import TABLES
from app.main import app
from app.modules.risks import service

TABLE_DEFS = {table.name: table for table in TABLES}
NEEDED = (
    "olist_orders", "olist_order_items", "olist_customers", "olist_sellers",
    "olist_products", "olist_product_category_name_translation",
)
D = service.DATA_DATE  # 2018-06-30


def order(order_id, purchased="2018-06-28 10:00:00", status="shipped", approved="same",
          carrier=None, delivered=None, promised="2018-07-20 00:00:00", state="BA"):
    """One order and its customer. approved="same" approves it at the purchase time."""
    return {
        "order_id": order_id, "customer_id": f"c-{order_id}", "order_status": status,
        "order_purchase_timestamp": purchased,
        "order_approved_at": purchased if approved == "same" else approved,
        "order_delivered_carrier_date": carrier, "order_delivered_customer_date": delivered,
        "order_estimated_delivery_date": promised, "customer_state": state,
    }


def item(order_id, n=1, seller="s1", limit="2018-07-05 00:00:00", price=10.0, product="p1"):
    return {"order_id": order_id, "order_item_id": n, "product_id": product, "seller_id": seller,
            "shipping_limit_date": limit, "price": price, "freight_value": 1.0}


def rk2_order(order_id, **kwargs):
    """Matches RK2 only (High, score 3): not handed over, handover deadline the day before D."""
    return order(order_id, **kwargs), [item(order_id, limit="2018-06-29 00:00:00")]


SELLERS = [("s1", "SP"), ("s2", "RJ"), ("s3", "SP")]
PRODUCTS = [("p1", "cat", 500), ("p2", "semcat", 500), ("p3", None, 500)]
TRANSLATIONS = [("cat", "Cat English")]


def _create(conn, name):
    cols = ", ".join(f'"{col}" {kind}' for col, kind in TABLE_DEFS[name].columns)
    conn.execute(f'CREATE TABLE "{name}" ({cols})')


@pytest.fixture
def make_db(tmp_path):
    """Build an Olist-shaped database from (order, items) pairs, and return its path."""

    def build(pairs=(), name="olist.db", skip=(), sellers=SELLERS, products=PRODUCTS):
        path = tmp_path / name
        if path.exists():
            path.unlink()
        conn = sqlite3.connect(path)
        for table in NEEDED:
            if table not in skip:
                _create(conn, table)
        for o, items in pairs:
            if "olist_orders" not in skip:
                conn.execute(
                    "INSERT INTO olist_orders (order_id, customer_id, order_status, order_purchase_timestamp,"
                    " order_approved_at, order_delivered_carrier_date, order_delivered_customer_date,"
                    " order_estimated_delivery_date) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (o["order_id"], o["customer_id"], o["order_status"], o["order_purchase_timestamp"],
                     o["order_approved_at"], o["order_delivered_carrier_date"],
                     o["order_delivered_customer_date"], o["order_estimated_delivery_date"]),
                )
                conn.execute(
                    "INSERT INTO olist_customers (customer_id, customer_state) VALUES (?, ?)",
                    (o["customer_id"], o["customer_state"]),
                )
            for i in items if "olist_order_items" not in skip else ():
                conn.execute(
                    "INSERT INTO olist_order_items VALUES (?, ?, ?, ?, ?, ?, ?)",
                    tuple(i[k] for k in ("order_id", "order_item_id", "product_id", "seller_id",
                                         "shipping_limit_date", "price", "freight_value")),
                )
        if "olist_sellers" not in skip:
            conn.executemany("INSERT INTO olist_sellers (seller_id, seller_state) VALUES (?, ?)", sellers)
        if "olist_products" not in skip:
            conn.executemany(
                "INSERT INTO olist_products (product_id, product_category_name, product_weight_g) VALUES (?, ?, ?)",
                products,
            )
        conn.executemany("INSERT INTO olist_product_category_name_translation VALUES (?, ?)", TRANSLATIONS)
        conn.commit()
        conn.close()
        return path

    return build


@pytest.fixture(autouse=True)
def fresh_cache():
    service.clear_cache()
    yield
    service.clear_cache()


@pytest.fixture
def open_db():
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
def api(make_db, monkeypatch):
    """GET /api/risks/orders over a fresh database holding `pairs`."""

    def get(pairs, params=None, **kwargs):
        monkeypatch.setenv("DATABASE_PATH", str(make_db(pairs, **kwargs)))
        return TestClient(app).get("/api/risks/orders", params=params or {})

    return get


def ids(body):
    return [o["order_id"] for o in body["orders"]]


# --- eligibility (T3) --------------------------------------------------------------------


def test_ac32_delivered_cancelled_unavailable_and_overdue_orders_are_never_listed(api):
    body = api([
        rk2_order("open"),
        rk2_order("delivered", delivered="2018-06-29 12:00:00", carrier="2018-06-28 12:00:00"),
        rk2_order("canceled", status="canceled"),
        rk2_order("unavailable", status="unavailable"),
        rk2_order("overdue", promised="2018-06-29 00:00:00"),
    ]).json()

    assert ids(body) == ["open"]
    assert body["eligible_orders"] == 1


def test_ac41_promised_on_d_is_eligible_with_zero_days_left_delivered_on_d_is_not(api):
    near = order("promised-on-d", promised="2018-06-30 00:00:00"), [item("promised-on-d")]
    delivered = rk2_order("delivered-on-d", delivered="2018-06-30 18:00:00")

    body = api([near, delivered]).json()

    assert ids(body) == ["promised-on-d"]
    assert body["orders"][0]["days_left"] == 0
    rules = {r["rule"]: r["status"] for r in body["orders"][0]["rules"]}
    assert rules["RK4"] == "matched"


def test_ac35_events_after_d_change_no_eligibility(api):
    body = api([
        rk2_order("delivered-later", delivered="2018-07-02 12:00:00", carrier="2018-07-01 09:00:00"),
        rk2_order("bought-after-d", purchased="2018-07-01 09:00:00"),
    ]).json()

    assert ids(body) == ["delivered-later"]
    rules = {r["rule"]: r["status"] for r in body["orders"][0]["rules"]}
    assert rules["RK2"] == "matched"  # the handover on 1 July is not recorded on D


def test_ac44_main_seller_by_items_then_value_then_id(api):
    by_count = order("by-count"), [
        item("by-count", 1, "s2", "2018-06-29 00:00:00", 1.0),
        item("by-count", 2, "s2", "2018-06-29 00:00:00", 1.0),
        item("by-count", 3, "s1", "2018-06-29 00:00:00", 99.0),
    ]
    by_value = order("by-value"), [
        item("by-value", 1, "s1", "2018-06-29 00:00:00", 5.0),
        item("by-value", 2, "s2", "2018-06-29 00:00:00", 9.0),
    ]
    by_id = order("by-id"), [
        item("by-id", 1, "s3", "2018-06-29 00:00:00", 5.0),
        item("by-id", 2, "s1", "2018-06-29 00:00:00", 5.0),
    ]

    orders = {o["order_id"]: o for o in api([by_count, by_value, by_id]).json()["orders"]}

    assert orders["by-count"]["seller"] == {"seller_id": "s2", "state": "RJ"}
    assert orders["by-count"]["other_sellers"] == 1
    assert orders["by-value"]["seller"]["seller_id"] == "s2"
    assert orders["by-id"]["seller"]["seller_id"] == "s1"


# --- history (T4) ------------------------------------------------------------------------


def past_route_deliveries(prefix, n, delivered, promised="2018-06-10 00:00:00"):
    """`n` past orders on route SP → BA, handed over on 1 June."""
    return [
        (order(f"{prefix}{k}", purchased="2018-05-30 10:00:00", status="delivered",
               carrier="2018-06-01 10:00:00", delivered=delivered, promised=promised),
         [item(f"{prefix}{k}", limit="2018-06-01 00:00:00")])
        for k in range(n)
    ]


def test_ac35_deliveries_handovers_and_approvals_after_d_change_nothing(make_db, open_db):
    """The same orders, with and without facts recorded after D: identical results."""
    history = past_route_deliveries("h", 30, delivered="2018-06-05 10:00:00")  # on time, 4 days
    current = [
        rk2_order("watch"),
        (order("approved-late", purchased="2018-06-25 10:00:00", approved="2018-07-03 10:00:00"),
         [item("approved-late")]),
    ]
    later = [
        # Bought before D, promised before D (overdue on D), delivered late after D on the same route.
        (order(f"late{k}", purchased="2018-05-30 10:00:00", status="delivered", carrier="2018-07-01 10:00:00",
               delivered="2018-07-20 10:00:00", promised="2018-06-20 00:00:00"),
         [item(f"late{k}", limit="2018-06-01 00:00:00")])
        for k in range(40)
    ] + [rk2_order("bought-after", purchased="2018-07-02 10:00:00")]

    without = service.compute_scoring(open_db(make_db(history + current, name="a.db")), D)
    with_later = service.compute_scoring(open_db(make_db(history + current + later, name="b.db")), D)

    assert [s.order for s in without.at_risk] == [s.order for s in with_later.at_risk]
    assert without.eligible_orders == with_later.eligible_orders == 2


def test_ac35_history_is_bounded_by_d(make_db, open_db):
    history = past_route_deliveries("h", 30, delivered="2018-06-05 10:00:00")
    after = past_route_deliveries("x", 30, delivered="2018-07-05 10:00:00", promised="2018-06-20 00:00:00")
    _, hist = service.load_facts(open_db(make_db(history + after)), D)

    stats = hist.routes[("SP", "BA")]
    assert stats.deliveries == 30
    assert stats.avg_transit_days == 4
    assert stats.late_share == 0
    assert max(hist.daily) <= D


# --- scoring, ranking, filters, paging (T6) -----------------------------------------------


def test_ac31_an_at_risk_order_returns_the_fields_the_list_shows(api):
    body = api([rk2_order("o1", state="BA")]).json()

    o = body["orders"][0]
    assert (o["order_id"], o["level"], o["score"]) == ("o1", "High", 3)
    assert (o["promised_date"], o["days_left"]) == ("2018-07-20", 20)
    assert o["seller"] == {"seller_id": "s1", "state": "SP"}
    assert (o["other_sellers"], o["customer_state"], o["categories"]) == (0, "BA", ["Cat English"])
    assert [r["rule"] for r in o["rules"]] == [f"RK{n}" for n in range(1, 10)]
    assert body["data_date"] == "2018-06-30"
    assert "customer_id" not in o


def test_ac34_one_high_and_two_medium_rules_give_high_seven(api):
    o, items = order("o", purchased="2018-06-25 10:00:00", approved=None, promised="2018-07-02 00:00:00"), [
        item("o", limit="2018-06-29 00:00:00")]

    result = api([(o, items)]).json()["orders"][0]

    matched = sorted(r["rule"] for r in result["rules"] if r["status"] == "matched")
    assert matched == ["RK2", "RK4", "RK5"]
    assert (result["level"], result["score"]) == ("High", 7)


def test_br24_an_eligible_order_matching_no_rule_is_not_listed(api):
    body = api([(order("quiet"), [item("quiet")])]).json()

    assert body["eligible_orders"] == 1
    assert body["at_risk_orders"] == 0
    assert body["orders"] == []


def test_ac33_orders_sort_by_level_score_days_left_then_order_id(api):
    pairs = [
        rk2_order("b"),  # High 3, 20 days left
        rk2_order("a"),  # High 3, 20 days left
        rk2_order("x", promised="2018-07-10 00:00:00"),  # High 3, 10 days left
        (order("c", promised="2018-07-02 00:00:00"), [item("c", limit="2018-06-29 00:00:00")]),  # High 5
        (order("m", promised="2018-07-02 00:00:00"), [item("m")]),  # Medium 2 (RK4)
    ]

    assert ids(api(pairs).json()) == ["c", "x", "a", "b", "m"]


def test_ac37_no_eligible_order_when_every_order_is_past_its_promise(make_db, open_db):
    db = open_db(make_db([rk2_order("o1"), rk2_order("o2", promised="2018-09-01 00:00:00")]))

    scoring = service.compute_scoring(db, date(2018, 10, 17))

    assert scoring.eligible_orders == 0
    assert scoring.at_risk == ()


def test_br21_the_data_date_cannot_be_changed_by_a_request(api):
    body = api([rk2_order("o1")], params={"as_of": "2018-10-17", "D": "2018-10-17"}).json()

    assert body["data_date"] == "2018-06-30"
    assert ids(body) == ["o1"]


def filter_fixture():
    return [
        rk2_order("high-ba", state="BA"),
        rk2_order("high-rj", state="RJ"),
        (order("med-ba", promised="2018-07-02 00:00:00", state="BA"), [item("med-ba", seller="s2", product="p2")]),
        (order("med-sp", promised="2018-07-02 00:00:00", state="SP"), [item("med-sp", seller="s3")]),
    ]


@pytest.mark.parametrize("params, expected", [
    ({"level": "High"}, ["high-ba", "high-rj"]),
    ({"level": "High", "customer_state": "BA"}, ["high-ba"]),
    ({"risk": "RK4"}, ["med-ba", "med-sp"]),
    ({"risk": "RK4", "seller_state": "SP"}, ["med-sp"]),
    ({"category": "semcat"}, ["med-ba"]),
    ({"category": "Cat English", "level": "Medium"}, ["med-sp"]),
    ({"seller": "s2"}, ["med-ba"]),
    ({"seller": "s2", "level": "High"}, []),
    ({"seller": "nobody"}, []),
    ({"category": "Unknown"}, []),
    ({"customer_state": "ZZ"}, []),
])
def test_ac38_filters_combine_and_unknown_values_match_nothing(api, params, expected):
    body = api(filter_fixture(), params=params).json()

    assert ids(body) == expected
    assert body["matching_orders"] == len(expected)
    assert body["at_risk_orders"] == 4


def test_ac38_filter_options_list_values_among_all_at_risk_orders(api):
    filters = api(filter_fixture(), params={"level": "High"}).json()["filters"]

    assert filters["levels"] == [
        {"value": "High", "orders": 2}, {"value": "Medium", "orders": 2}, {"value": "Low", "orders": 0}]
    assert [r["value"] for r in filters["risks"]][:2] == ["RK2", "RK4"]
    assert len(filters["risks"]) == 9
    assert {r["value"]: r["name"] for r in filters["risks"]}["RK7"] == "Long distance"
    assert filters["categories"] == [{"value": "Cat English", "orders": 3}, {"value": "semcat", "orders": 1}]
    assert filters["seller_states"] == [{"value": "SP", "orders": 3}, {"value": "RJ", "orders": 1}]
    assert filters["customer_states"][0] == {"value": "BA", "orders": 2}


def test_paging_fifty_a_page_and_past_the_last_page(api):
    pairs = [rk2_order(f"o{n:03d}") for n in range(51)]

    first = api(pairs).json()
    second = api(pairs, params={"page": 2}).json()
    past = api(pairs, params={"page": 9}).json()

    assert (first["pages"], first["page_size"], len(first["orders"])) == (2, 50, 50)
    assert ids(second) == ["o050"]
    assert past["orders"] == [] and past["matching_orders"] == 51


# --- errors and invalid input (T2) -------------------------------------------------------


@pytest.mark.parametrize("params", [{"level": "Critical"}, {"risk": "RK10"}, {"page": 0}, {"page": "x"}])
def test_invalid_level_risk_and_page_answer_422(api, params):
    assert api([rk2_order("o1")], params=params).status_code == 422


def test_ac40_missing_database_file_answers_503(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "missing.db"))

    assert TestClient(app).get("/api/risks/orders").status_code == 503


@pytest.mark.parametrize("skip", [("olist_order_items",), ("olist_sellers",), ("olist_orders",)])
def test_ac40_missing_table_answers_503_risk_data_unavailable(api, skip):
    response = api([rk2_order("o1")], skip=skip)

    assert response.status_code == 503
    assert response.json() == {"detail": {
        "code": "RISK_DATA_UNAVAILABLE", "message": "At-risk orders are not available right now."}}


def test_ac40_a_malformed_date_answers_503_not_500(api):
    # Review finding (T12): a value the importer would never write must not become a raw 500.
    response = api([rk2_order("o1"), rk2_order("bad", purchased="2018-06-2x 10:00:00")])

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "RISK_DATA_UNAVAILABLE"


def test_ac40_empty_orders_answers_503(api):
    response = api([])

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "RISK_DATA_UNAVAILABLE"


# --- cache and read-only ------------------------------------------------------------------


def test_cache_a_second_request_reuses_the_scoring_and_a_replaced_file_is_rescored(make_db, monkeypatch):
    calls = []
    real = service.load_facts
    monkeypatch.setattr(service, "load_facts", lambda db, as_of: calls.append(as_of) or real(db, as_of))
    path = make_db([rk2_order("o1")])
    monkeypatch.setenv("DATABASE_PATH", str(path))
    client = TestClient(app)

    assert ids(client.get("/api/risks/orders").json()) == ["o1"]
    assert ids(client.get("/api/risks/orders").json()) == ["o1"]
    assert len(calls) == 1

    make_db([rk2_order("o1"), rk2_order("o2")])  # replaces the file, as the import does
    stat = os.stat(path)
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000_000))

    assert ids(client.get("/api/risks/orders").json()) == ["o1", "o2"]
    assert len(calls) == 2


def test_read_only_the_database_file_is_unchanged_after_requests(make_db, monkeypatch):
    path = make_db(filter_fixture())
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    monkeypatch.setenv("DATABASE_PATH", str(path))
    client = TestClient(app)

    for params in ({}, {"level": "High"}, {"page": 2}):
        assert client.get("/api/risks/orders", params=params).status_code == 200

    assert hashlib.sha256(path.read_bytes()).hexdigest() == before
