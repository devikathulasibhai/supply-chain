"""OV-13 (#57): GET /api/risks/summary and its service (spec tasks/work/OV-04/OV-13/spec.md §§6–8, plan §9).

Uses OV-04's temporary-database fixtures; OV-04's and DR-04's test files are not changed (plan §3 A3).
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.modules.risks import service
from tests.test_risk_orders import (  # noqa: F401
    PRODUCTS,
    api,
    fresh_cache,
    item,
    make_db,
    open_db,
    order,
    rk2_order,
)

CODES = [f"RK{n}" for n in range(1, 10)]
HEAVY_PRODUCTS = [*PRODUCTS, ("p4", "cat", 20_000)]  # p4 weighs 20 kg: RK8


def mixed_orders():
    """Five at-risk orders: High 2, Medium 2, Low 1; RK2 ×2, RK4 ×2, RK5 ×1, RK8 ×1."""
    return [
        rk2_order("h1"),  # RK2 → High
        (order("h2", promised="2018-07-02 00:00:00"), [item("h2", limit="2018-06-29 00:00:00")]),  # RK2 + RK4 → High
        (order("m1", promised="2018-07-02 00:00:00"), [item("m1")]),  # RK4 → Medium
        (order("m2", purchased="2018-06-25 10:00:00", approved=None), [item("m2")]),  # RK5 → Medium
        (order("l1"), [item("l1", product="p4")]),  # RK8 (heavy item) → Low
        (order("quiet"), [item("quiet")]),  # eligible, no rule matched: not at risk
    ]


def overdue_orders():
    """Orders on either side of the overdue and no-outcome limits on D (2018-06-30)."""
    placed = "2018-05-01 10:00:00"
    return [
        (order("od-1", purchased=placed, promised="2018-06-29 00:00:00"), [item("od-1")]),  # 1 day past
        (order("od-45", purchased=placed, promised="2018-05-16 00:00:00"), [item("od-45")]),  # 45 days past
        (order("no-46", purchased=placed, promised="2018-05-15 00:00:00"), [item("no-46")]),  # 46 days past
        (order("late-after-d", purchased=placed, status="delivered", delivered="2018-07-03 10:00:00",
               promised="2018-06-20 00:00:00"), [item("late-after-d")]),  # delivered after D: still open on D
        (order("due-on-d", purchased=placed, promised="2018-06-30 00:00:00"), [item("due-on-d")]),  # 0 days past
        (order("delivered", purchased=placed, status="delivered", delivered="2018-06-25 10:00:00",
               promised="2018-06-20 00:00:00"), [item("delivered")]),
        (order("cancelled", purchased=placed, status="canceled", promised="2018-06-20 00:00:00"), [item("cancelled")]),
        (order("unavailable", purchased=placed, status="unavailable", promised="2018-06-20 00:00:00"),
         [item("unavailable")]),
        (order("after-d", purchased="2018-07-01 10:00:00", promised="2018-06-29 00:00:00"), [item("after-d")]),
    ]


def summary(make_db, open_db, pairs, **kwargs):
    return service.risk_summary(open_db(make_db(pairs, products=HEAVY_PRODUCTS, **kwargs)))


# --- service (T2) -----------------------------------------------------------------------------


def test_ac61_nine_risks_with_name_severity_and_count_by_count_then_rule_number(make_db, open_db):
    result = summary(make_db, open_db, mixed_orders())

    assert [(r.rule, r.orders) for r in result.risks] == [
        ("RK2", 2), ("RK4", 2), ("RK5", 1), ("RK8", 1),
        ("RK1", 0), ("RK3", 0), ("RK6", 0), ("RK7", 0), ("RK9", 0),
    ]
    assert sorted(r.rule for r in result.risks) == sorted(CODES)
    for r in result.risks:
        assert (r.name, r.severity) == service.RULES[r.rule]


def test_ac62_an_order_with_two_risks_counts_once_in_the_total_and_once_under_each(make_db, open_db):
    pair = (order("two", promised="2018-07-02 00:00:00"), [item("two", limit="2018-06-29 00:00:00")])

    result = summary(make_db, open_db, [pair])

    assert result.at_risk_orders == 1
    counts = {r.rule: r.orders for r in result.risks}
    assert (counts["RK2"], counts["RK4"]) == (1, 1)
    assert sum(counts.values()) == 2


def test_ac63_the_orders_under_all_risks_are_the_totals_orders_and_levels_add_up(make_db, open_db):
    db = open_db(make_db(mixed_orders(), products=HEAVY_PRODUCTS))

    result = service.risk_summary(db)
    scoring = service.score_orders(db)

    assert result.at_risk_orders == len(scoring.at_risk) == 5
    assert [(lc.level, lc.orders) for lc in result.levels] == [("High", 2), ("Medium", 2), ("Low", 1)]
    assert sum(lc.orders for lc in result.levels) == result.at_risk_orders
    under_some_risk = {s.order.order_id for s in scoring.at_risk if s.matched}
    assert under_some_risk == {s.order.order_id for s in scoring.at_risk}
    assert result.data_date == service.DATA_DATE


def test_ac65_no_eligible_order_gives_a_total_of_0_and_nine_zero_risks(make_db, open_db):
    # Every order overdue, delivered, cancelled or placed after D: none is eligible.
    pairs = [pair for pair in overdue_orders() if pair[0]["order_id"] != "due-on-d"]
    result = summary(make_db, open_db, pairs)

    assert result.at_risk_orders == 0
    assert [(lc.level, lc.orders) for lc in result.levels] == [("High", 0), ("Medium", 0), ("Low", 0)]
    assert [r.rule for r in result.risks] == CODES
    assert all(r.orders == 0 for r in result.risks)


def test_ac66_overdue_1_to_45_days_past_on_d_46_or_more_is_no_outcome_neither_in_the_total(make_db, open_db):
    db = open_db(make_db(overdue_orders() + [rk2_order("at-risk")], products=HEAVY_PRODUCTS))

    result = service.risk_summary(db)

    # od-1, od-45 and late-after-d are overdue; no-46 has no outcome. due-on-d is eligible (0 days past),
    # delivered by D, cancelled, unavailable and placed after D are left out.
    assert (result.overdue_orders, result.no_outcome_orders) == (3, 1)
    assert service.overdue_counts(db) == (3, 1)
    at_risk = {s.order.order_id for s in service.score_orders(db).at_risk}
    assert at_risk.isdisjoint({"od-1", "od-45", "no-46", "late-after-d"})
    assert result.at_risk_orders == len(at_risk)


def test_br54_an_sqlite_error_in_the_overdue_query_raises_risk_data_unavailable():
    class Broken:
        def execute(self, *args):
            raise service.sqlite3.OperationalError("no such column")

    with pytest.raises(service.RiskDataUnavailable):
        service.overdue_counts(Broken())


# --- endpoint (T3) ----------------------------------------------------------------------------

UNAVAILABLE = {"detail": {"code": "RISK_DATA_UNAVAILABLE", "message": "At-risk orders are not available right now."}}
SUMMARY_FIELDS = {"data_date", "at_risk_orders", "levels", "risks", "overdue_orders", "no_outcome_orders"}


@pytest.fixture
def client(make_db, monkeypatch):
    """A client whose DATABASE_PATH is a fresh database holding `pairs`."""

    def build(pairs, **kwargs):
        monkeypatch.setenv("DATABASE_PATH", str(make_db(pairs, products=HEAVY_PRODUCTS, **kwargs)))
        return TestClient(app)

    return build


def test_ac68_summary_total_levels_and_risks_equal_the_lists_counts_for_that_filter(client):
    http = client(mixed_orders() + overdue_orders())

    body = http.get("/api/risks/summary").json()
    listed = http.get("/api/risks/orders").json()

    assert body["at_risk_orders"] == listed["at_risk_orders"] == 6  # mixed five + due-on-d (RK4)
    assert body["data_date"] == listed["data_date"] == "2018-06-30"
    for entry in body["levels"]:
        matching = http.get("/api/risks/orders", params={"level": entry["level"]}).json()["matching_orders"]
        assert entry["orders"] == matching, entry
    for entry in body["risks"]:
        matching = http.get("/api/risks/orders", params={"risk": entry["rule"]}).json()["matching_orders"]
        assert entry["orders"] == matching, entry


def test_ac64_each_risks_count_equals_the_lists_matching_orders_for_that_risk(client):
    http = client(mixed_orders())

    risks = {r["rule"]: r["orders"] for r in http.get("/api/risks/summary").json()["risks"]}

    assert risks == {
        code: http.get("/api/risks/orders", params={"risk": code}).json()["matching_orders"] for code in CODES
    }
    assert (risks["RK2"], risks["RK4"], risks["RK9"]) == (2, 2, 0)


@pytest.mark.parametrize("skip", [("olist_order_items",), ("olist_sellers",), ("olist_orders",)])
def test_ac67_a_missing_table_gives_503_risk_data_unavailable_and_caches_nothing(client, skip):
    response = client([rk2_order("o1")], skip=skip).get("/api/risks/summary")

    assert response.status_code == 503
    assert response.json() == UNAVAILABLE
    assert service._cache == {}


def test_ac67_an_empty_orders_table_gives_503_risk_data_unavailable(client):
    response = client([]).get("/api/risks/summary")

    assert response.status_code == 503
    assert response.json() == UNAVAILABLE
    assert service._cache == {}


def test_ac67_a_missing_database_file_gives_503(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "missing.db"))

    response = TestClient(app).get("/api/risks/summary")

    # get_db answers 503 before the summary runs (spec §8), as for the list.
    assert response.status_code == 503
    assert "at_risk_orders" not in response.json()


def test_ac67_a_failing_overdue_query_gives_503_not_500(client, monkeypatch):
    http = client([rk2_order("o1")])
    monkeypatch.setattr(service, "_OVERDUE_SQL", "SELECT * FROM no_such_table")

    response = http.get("/api/risks/summary")

    assert response.status_code == 503
    assert response.json() == UNAVAILABLE


def test_br21_query_parameters_such_as_as_of_do_not_change_d(client):
    http = client(mixed_orders() + overdue_orders())

    plain = http.get("/api/risks/summary").json()
    with_date = http.get("/api/risks/summary", params={"as_of": "2018-10-17"}).json()

    assert with_date == plain
    assert with_date["data_date"] == "2018-06-30"


def test_s9_the_summary_returns_only_the_spec_fields_with_no_order_seller_or_customer_id(client):
    body = client(mixed_orders() + overdue_orders()).get("/api/risks/summary").json()

    assert set(body) == SUMMARY_FIELDS
    assert all(set(entry) == {"level", "orders"} for entry in body["levels"])
    assert all(set(entry) == {"rule", "name", "severity", "orders"} for entry in body["risks"])
    text = str(body)
    for identifier in ("h1", "m1", "l1", "od-1", "c-h1", "s1", "seller", "customer"):
        assert f"'{identifier}'" not in text and identifier + "_id" not in text
