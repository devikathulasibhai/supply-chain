"""DR-04 (#56): plain-language reasons (spec tasks/work/OV-04/DR-04/spec.md §§6–8, plan §9).

Unit tests build OrderFacts and History directly with OV-04's helpers; endpoint tests use
OV-04's temporary-database fixtures. OV-04's test files are not changed (plan §3 A4).
"""

from datetime import timedelta
from fractions import Fraction
from pathlib import Path

import pytest

from app.modules.risks import reasons, service
from app.modules.risks.schemas import RuleResult
from app.modules.risks.service import Item, MainSeller, Product, RouteStats
from tests.test_risk_orders import api, fresh_cache, item, make_db, open_db, order  # noqa: F401
from tests.test_risk_rules import D, ROUTE, facts, history

CODES = [f"RK{n}" for n in range(1, 10)]


def results(matched=(), unavailable=()):
    return [
        RuleResult(
            rule=code,
            status="matched" if code in matched else "not_available" if code in unavailable else "not_matched",
            missing="fewer than 30 past deliveries on this route" if code in unavailable else None,
        )
        for code in CODES
    ]


def reason(code, order_facts=None, hist=None):
    [only] = reasons.build_reasons(order_facts or facts(), hist or history(), results([code]))
    return only


def text(code, order_facts=None, hist=None):
    return reason(code, order_facts, hist).text


# --- sentences (spec §7.1) ---------------------------------------------------------------------


def test_ac46_rk2_four_days_past_the_handover_deadline():
    o = facts(items=(Item("s1", 10.0, D - timedelta(days=4), "p1"),))
    r = reason("RK2", o)
    assert r.text == "Seller is 4 days past the handover deadline."
    assert (r.rule, r.severity, r.facts) == ("RK2", "High", {"days_past_deadline": 4})


def test_ac53_rk1_four_point_two_days_needed_and_four_left():
    hist = history(routes={ROUTE: RouteStats(30, 4.2, 0.10)})
    r = reason("RK1", facts(promised_day=D + timedelta(days=4)), hist)
    assert r.text == "Needs about 5 more days, but only 4 are left."
    assert r.facts == {"days_needed": 5, "days_left": 4}


def test_ac53_rk4_zero_days_left_reads_promised_today():
    assert text("RK4", facts(promised_day=D)) == "Promised today."


def test_ac53_rk5_approved_after_three_days():
    o = facts(purchase_day=D - timedelta(days=5), approved_day=D - timedelta(days=2))
    r = reason("RK5", o)
    assert r.text == "Payment took 3 days to be approved."
    assert r.facts == {"approval_days": 3, "waiting": False}


def test_ac53_rk8_heavy_item_without_slow_category():
    hist = history(products={"p1": Product("cat", "Cat", 12_340)})
    r = reason("RK8", hist=hist)
    assert r.text == "An item in this order weighs 12.3 kg."
    assert r.facts == {"slow_category": False, "heaviest_item_kg": 12.3}


def test_br39_rk1_with_one_day_left_and_zero_days_left():
    hist = history(routes={ROUTE: RouteStats(30, 4.2, 0.10)})
    assert text("RK1", facts(promised_day=D + timedelta(days=1)), hist) == (
        "Needs about 5 more days, but only 1 is left."
    )
    assert text("RK1", facts(promised_day=D), hist) == "Needs about 5 more days, but it is due today."


def test_br41_rk1_one_more_day_and_always_rounds_up():
    hist = history(routes={ROUTE: RouteStats(30, 0.5, 0.10)})
    assert text("RK1", facts(promised_day=D), hist) == "Needs about 1 more day, but it is due today."
    hist = history(routes={ROUTE: RouteStats(30, 5.03, 0.10)})
    assert reason("RK1", facts(promised_day=D + timedelta(days=5)), hist).facts["days_needed"] == 6


def test_br39_rk1_counts_days_already_in_transit():
    hist = history(routes={ROUTE: RouteStats(30, 10.0, 0.10)})
    o = facts(carrier_day=D - timedelta(days=3), promised_day=D + timedelta(days=5))
    assert text("RK1", o, hist) == "Needs about 7 more days, but only 5 are left."


def test_br39_rk3_in_transit_and_usual_route_time():
    o = facts(carrier_day=D - timedelta(days=18))
    r = reason("RK3", o)
    assert r.text == "In transit for 18 days. This route usually takes 10."
    assert r.facts == {"days_in_transit": 18, "usual_transit_days": 10}


def test_br39_rk4_promised_in_two_days():
    assert text("RK4", facts(promised_day=D + timedelta(days=2))) == "Promised in 2 days."


def test_br39_rk5_still_waiting_for_approval():
    o = facts(purchase_day=D - timedelta(days=3), approved_day=None)
    r = reason("RK5", o)
    assert r.text == "Payment has been waiting for approval for 3 days."
    assert r.facts == {"approval_days": 3, "waiting": True}


def test_br39_rk6_seller_late_handover_share():
    r = reason("RK6", hist=history(sellers={"s1": (25, 6)}))
    assert r.text == "This seller handed over 24% of recent orders late."
    assert (r.severity, r.facts) == ("Medium", {"late_handover_percent": 24})


def test_br39_rk7_states():
    r = reason("RK7")
    assert r.text == "Orders from SP to BA are often late."
    assert r.facts == {"seller_state": "SP", "customer_state": "BA"}


def test_br39_rk8_slow_category_only():
    hist = history(categories={"cat": (50, 0.15)})
    r = reason("RK8", hist=hist)
    assert r.text == "This product category is often delivered late."
    assert r.facts == {"slow_category": True}


def test_br39_rk8_slow_category_and_heavy_item_in_different_items():
    hist = history(
        categories={"cat": (50, 0.15), "light": (50, 0.10)},
        products={"p1": Product("cat", "Cat", 500), "p2": Product("light", "Light", 30_000)},
    )
    o = facts(items=(Item("s1", 10.0, D + timedelta(days=2), "p2"), Item("s1", 10.0, D + timedelta(days=2), "p1")))
    assert text("RK8", o, hist) == (
        "This product category is often delivered late, and an item in this order weighs 30.0 kg."
    )


def test_br39_rk9_order_volume_increase():
    purchase = D - timedelta(days=1)
    daily = {purchase - timedelta(days=i): (16 if i < 7 else 10) for i in range(35)}
    r = reason("RK9", facts(purchase_day=purchase), history(daily=daily))
    assert r.text == "Order volume was 60% higher than usual when this order was placed."
    assert (r.severity, r.facts) == ("Low", {"volume_increase_percent": 60})


# --- numbers and plurals (spec §7.2) ---------------------------------------------------------


def test_ac49_a_count_of_one_reads_one_day():
    assert text("RK2", facts(items=(Item("s1", 10.0, D - timedelta(days=1), "p1"),))) == (
        "Seller is 1 day past the handover deadline."
    )
    assert text("RK4", facts(promised_day=D + timedelta(days=1))) == "Promised in 1 day."
    assert text("RK5", facts(purchase_day=D - timedelta(days=1), approved_day=None)) == (
        "Payment has been waiting for approval for 1 day."
    )
    assert text("RK5", facts(purchase_day=D - timedelta(days=2), approved_day=D - timedelta(days=1))) == (
        "Payment took 1 day to be approved."
    )
    hist = history(routes={ROUTE: RouteStats(30, 0.4, 0.10)})
    assert text("RK3", facts(carrier_day=D - timedelta(days=1)), hist) == (
        "In transit for 1 day. This route usually takes 0."
    )


def test_br41_halves_round_up():
    assert reasons.half_up(2.5) == 3
    assert reasons.half_up(Fraction(49, 2)) == 25
    assert reasons.half_up(24.4) == 24
    assert reasons.kilograms(10_050) == 10.1
    assert reasons.kilograms(12_340) == 12.3
    assert reasons.kilograms(10_001) == 10.0
    # 49 of 200 handed over late is 24.5%: half up, not half to even.
    assert reason("RK6", hist=history(sellers={"s1": (200, 49)})).facts == {"late_handover_percent": 25}
    hist = history(products={"p1": Product("cat", "Cat", 10_050)})
    assert text("RK8", hist=hist) == "An item in this order weighs 10.1 kg."


# --- reasons for an order (spec §7 steps 1–3) ---------------------------------------------------


def test_ac47_reasons_sort_by_severity_then_rule_number():
    o = facts(
        carrier_day=D - timedelta(days=18),
        items=(Item("s1", 10.0, D - timedelta(days=4), "p1"),),
    )
    hist = history(products={"p1": Product("cat", "Cat", 12_340)})
    found = reasons.build_reasons(o, hist, results(["RK8", "RK7", "RK3", "RK2"]))
    assert [(r.rule, r.severity) for r in found] == [
        ("RK2", "High"), ("RK3", "High"), ("RK7", "Medium"), ("RK8", "Low"),
    ]


def test_ac48_one_reason_per_matched_rule_and_none_for_others():
    o = facts(
        purchase_day=D - timedelta(days=5), approved_day=None,
        items=(Item("s1", 10.0, D - timedelta(days=4), "p1"),),
        promised_day=D + timedelta(days=2),
    )
    hist = history(sellers={"s1": (25, 6)})
    found = reasons.build_reasons(o, hist, results(["RK2", "RK4", "RK5", "RK6", "RK7"], unavailable=["RK1"]))
    assert [r.rule for r in found] == ["RK2", "RK4", "RK5", "RK6", "RK7"]
    assert reasons.build_reasons(o, hist, results()) == []


@pytest.mark.parametrize("code", CODES)
def test_ac48_each_rule_alone_gives_exactly_its_reason(code):
    purchase = D - timedelta(days=3)
    o = facts(
        purchase_day=purchase, approved_day=None, carrier_day=D - timedelta(days=18),
        items=(Item("s1", 10.0, D - timedelta(days=4), "p1"),), promised_day=D + timedelta(days=2),
    )
    hist = history(
        sellers={"s1": (25, 6)}, products={"p1": Product("cat", "Cat", 12_340)},
        daily={purchase - timedelta(days=i): (16 if i < 7 else 10) for i in range(35)},
    )
    found = reasons.build_reasons(o, hist, results([code]))
    assert [r.rule for r in found] == [code]
    assert found[0].text.endswith(".")


def test_ac50_a_not_available_rule_gives_no_reason():
    found = reasons.build_reasons(facts(carrier_day=D - timedelta(days=18)), history(), results(["RK3"], ["RK1"]))
    assert [r.rule for r in found] == ["RK3"]


def test_error_a_sentence_that_cannot_be_computed_is_risk_data_unavailable():
    # RK1 marked matched for an order whose route has too few deliveries: a programming error.
    hist = history(routes={ROUTE: RouteStats(5, 10.0, 0.10)})
    with pytest.raises(service.RiskDataUnavailable):
        reasons.build_reasons(facts(), hist, results(["RK1"]))


# --- the endpoint (spec §6.1, T4) -------------------------------------------------------------

OV04_ORDER_FIELDS = {
    "order_id", "level", "score", "promised_date", "days_left", "seller", "other_sellers",
    "customer_state", "categories", "rules",
}


def matched(o):
    return [r["rule"] for r in o["rules"] if r["status"] == "matched"]


def test_ac46_the_endpoint_returns_the_handover_reason(api):
    o = order("o1"), [item("o1", limit="2018-06-26 00:00:00")]
    [listed] = api([o]).json()["orders"]
    assert listed["reasons"] == [{
        "rule": "RK2", "severity": "High",
        "text": "Seller is 4 days past the handover deadline.",
        "facts": {"days_past_deadline": 4},
    }]


def test_ac48_every_listed_order_has_one_reason_per_matched_rule(api):
    three = order("three", purchased="2018-06-25 10:00:00", approved=None, promised="2018-07-02 00:00:00"), [
        item("three", limit="2018-06-29 00:00:00")]
    near = order("near", promised="2018-07-01 00:00:00"), [item("near")]
    late = order("late"), [item("late", limit="2018-06-20 00:00:00")]

    body = api([three, near, late]).json()

    assert len(body["orders"]) == 3
    for listed in body["orders"]:
        assert listed["reasons"], listed["order_id"]
        assert sorted(r["rule"] for r in listed["reasons"]) == sorted(matched(listed))
    by_id = {o["order_id"]: o for o in body["orders"]}
    assert [r["text"] for r in by_id["three"]["reasons"]] == [
        "Seller is 1 day past the handover deadline.",
        "Promised in 2 days.",
        "Payment has been waiting for approval for 5 days.",
    ]
    assert [r["text"] for r in by_id["near"]["reasons"]] == ["Promised in 1 day."]


def test_ac51_reasons_show_without_an_ai_key_and_risks_never_imports_llm(api, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    body = api([(order("o1"), [item("o1", limit="2018-06-26 00:00:00")])]).json()
    assert body["orders"]
    assert all(o["reasons"] for o in body["orders"])
    module_dir = Path(service.__file__).parent
    for source in module_dir.glob("*.py"):
        code = source.read_text(encoding="utf-8").lower()
        assert "llm" not in code and "openai" not in code, source.name


def test_ac56_the_response_keeps_every_ov04_field_and_only_adds_reasons(api):
    body = api([(order("o1"), [item("o1", limit="2018-06-26 00:00:00")])]).json()
    assert set(body["orders"][0]) == OV04_ORDER_FIELDS | {"reasons"}


def test_error_a_failing_sentence_answers_503_and_caches_nothing(api, monkeypatch):
    def broken(order_facts, hist):
        raise ValueError("boom")

    monkeypatch.setitem(reasons.SENTENCES, "RK2", broken)
    response = api([(order("o1"), [item("o1", limit="2018-06-26 00:00:00")])])
    assert response.status_code == 503
    assert response.json() == {"detail": {
        "code": "RISK_DATA_UNAVAILABLE", "message": "At-risk orders are not available right now.",
    }}
    assert service._cache == {}
