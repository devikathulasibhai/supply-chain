"""OV-04 (#55): rules RK1–RK9 (spec tasks/work/OV-04/OV-04/spec.md §7.1, plan §9).

Each rule is a pure function of one order's facts and the history as of D, so these tests
build both directly: matched, not matched, the threshold edge and every "Not available" case.
"""

from datetime import date, timedelta

import pytest

from app.modules.risks import service
from app.modules.risks.service import History, Item, MainSeller, OrderFacts, Product, RouteStats

D = date(2018, 6, 30)
ROUTE = ("SP", "BA")


def history(**overrides) -> History:
    values = dict(
        as_of=D,
        routes={ROUTE: RouteStats(deliveries=30, avg_transit_days=10.0, late_share=0.10)},
        overall_late_share=0.10,
        categories={"cat": (50, 0.10)},
        sellers={"s1": (20, 0)},
        daily={},
        products={"p1": Product("cat", "Cat", 500)},
    )
    values.update(overrides)
    return History(**values)


def facts(**overrides) -> OrderFacts:
    values = dict(
        order_id="o1",
        purchase_day=D - timedelta(days=1),
        approved_day=D - timedelta(days=1),
        carrier_day=None,
        promised_day=D + timedelta(days=20),
        customer_state="BA",
        items=(Item("s1", 10.0, D + timedelta(days=2), "p1"),),
        main_seller=MainSeller("s1", "SP", 0),
    )
    values.update(overrides)
    return OrderFacts(**values)


def status(rule, order, hist=None):
    return rule(order, hist or history())


# --- RK1 not enough travel time ----------------------------------------------------------


def test_br25_rk1_matched_when_average_transit_exceeds_days_left():
    assert status(service.rk1, facts(promised_day=D + timedelta(days=9))) == ("matched", None)


def test_br25_rk1_edge_equal_is_not_matched():
    # 10.0 average − 0 days in transit is not more than 10 days left.
    assert status(service.rk1, facts(promised_day=D + timedelta(days=10))) == ("not_matched", None)


def test_br25_rk1_counts_days_already_in_transit():
    order = facts(carrier_day=D - timedelta(days=4), promised_day=D + timedelta(days=7))
    assert status(service.rk1, order) == ("not_matched", None)  # 10 − 4 = 6, not > 7
    order = facts(carrier_day=D - timedelta(days=2), promised_day=D + timedelta(days=7))
    assert status(service.rk1, order) == ("matched", None)  # 10 − 2 = 8 > 7


def test_ac36_rk1_not_available_with_fewer_than_30_route_deliveries():
    hist = history(routes={ROUTE: RouteStats(29, 10.0, 0.1)})
    assert status(service.rk1, facts(), hist) == ("not_available", service.FEW_ROUTE_DELIVERIES)


def test_ac36_rk1_not_available_without_items_or_destination():
    assert status(service.rk1, facts(items=(), main_seller=None)) == ("not_available", service.NO_ITEMS)
    assert status(service.rk1, facts(customer_state=None)) == ("not_available", service.NO_DESTINATION)


# --- RK2 handover deadline missed --------------------------------------------------------


def test_br25_rk2_matched_when_not_handed_over_and_deadline_before_d():
    order = facts(items=(Item("s1", 1.0, D - timedelta(days=1), "p1"), Item("s1", 1.0, D + timedelta(days=5), "p1")))
    assert status(service.rk2, order) == ("matched", None)


def test_br25_rk2_edge_deadline_on_d_is_not_matched():
    assert status(service.rk2, facts(items=(Item("s1", 1.0, D, "p1"),))) == ("not_matched", None)


def test_br25_rk2_handed_over_is_not_matched():
    order = facts(carrier_day=D, items=(Item("s1", 1.0, D - timedelta(days=3), "p1"),))
    assert status(service.rk2, order) == ("not_matched", None)


def test_ac36_rk2_not_available_without_items():
    assert status(service.rk2, facts(items=(), main_seller=None)) == ("not_available", service.NO_ITEMS)


# --- RK3 stuck in transit ----------------------------------------------------------------


def test_br25_rk3_matched_over_one_and_a_half_times_the_route_average():
    assert status(service.rk3, facts(carrier_day=D - timedelta(days=16))) == ("matched", None)


def test_br25_rk3_edge_exactly_one_and_a_half_times_is_not_matched():
    assert status(service.rk3, facts(carrier_day=D - timedelta(days=15))) == ("not_matched", None)


def test_br25_rk3_not_handed_over_is_not_matched_even_without_route():
    hist = history(routes={})
    assert status(service.rk3, facts(), hist) == ("not_matched", None)


def test_ac36_rk3_not_available_when_handed_over_on_a_thin_route():
    hist = history(routes={ROUTE: RouteStats(5, 10.0, 0.1)})
    order = facts(carrier_day=D - timedelta(days=30))
    assert status(service.rk3, order, hist) == ("not_available", service.FEW_ROUTE_DELIVERIES)


# --- RK4 promised date near --------------------------------------------------------------


@pytest.mark.parametrize("left, expected", [(0, "matched"), (3, "matched"), (4, "not_matched")])
def test_br25_rk4_zero_to_three_days_left(left, expected):
    assert status(service.rk4, facts(promised_day=D + timedelta(days=left)))[0] == expected


# --- RK5 payment approved late -----------------------------------------------------------


def test_br25_rk5_approval_took_more_than_two_days():
    order = facts(purchase_day=D - timedelta(days=5), approved_day=D - timedelta(days=2))
    assert status(service.rk5, order) == ("matched", None)  # 3 days


def test_br25_rk5_edge_two_days_is_not_matched():
    order = facts(purchase_day=D - timedelta(days=5), approved_day=D - timedelta(days=3))
    assert status(service.rk5, order) == ("not_matched", None)


def test_br25_rk5_pending_approval_counts_to_d():
    assert status(service.rk5, facts(purchase_day=D - timedelta(days=3), approved_day=None)) == ("matched", None)
    assert status(service.rk5, facts(purchase_day=D - timedelta(days=2), approved_day=None)) == ("not_matched", None)


def test_br25_rk5_handed_over_is_not_matched():
    order = facts(purchase_day=D - timedelta(days=9), approved_day=None, carrier_day=D)
    assert status(service.rk5, order) == ("not_matched", None)


# --- RK6 seller often ships late ---------------------------------------------------------


@pytest.mark.parametrize("late, expected", [(4, "matched"), (3, "not_matched")])
def test_br25_rk6_twenty_percent_edge(late, expected):
    # 4 of 20 = 20% (matched); 3 of 20 = 15%.
    assert status(service.rk6, facts(), history(sellers={"s1": (20, late)}))[0] == expected


def test_br25_rk6_just_under_twenty_percent_is_not_matched():
    # 199 of 1,000 = 19.9%.
    assert status(service.rk6, facts(), history(sellers={"s1": (1000, 199)}))[0] == "not_matched"


def test_ac36_rk6_not_available_with_fewer_than_20_orders():
    hist = history(sellers={"s1": (19, 19)})
    assert status(service.rk6, facts(), hist) == ("not_available", service.FEW_SELLER_ORDERS)


def test_ac36_rk6_not_available_without_items():
    assert status(service.rk6, facts(items=(), main_seller=None)) == ("not_available", service.NO_ITEMS)


def test_ac44_rk6_uses_the_main_seller_only():
    hist = history(sellers={"s1": (20, 0), "s2": (20, 20)})
    order = facts(main_seller=MainSeller("s1", "SP", 1))
    assert status(service.rk6, order, hist) == ("not_matched", None)


# --- RK7 long distance -------------------------------------------------------------------


def test_br25_rk7_matched_at_one_and_a_half_times_the_overall_late_share():
    hist = history(routes={ROUTE: RouteStats(30, 10.0, 0.15)})
    assert status(service.rk7, facts(), hist) == ("matched", None)


def test_br25_rk7_below_the_factor_is_not_matched():
    hist = history(routes={ROUTE: RouteStats(30, 10.0, 0.149)})
    assert status(service.rk7, facts(), hist) == ("not_matched", None)


def test_br25_rk7_same_state_is_not_matched():
    order = facts(customer_state="SP")
    hist = history(routes={("SP", "SP"): RouteStats(30, 2.0, 0.9)})
    assert status(service.rk7, order, hist) == ("not_matched", None)


def test_ac36_rk7_not_available_on_a_thin_route_between_states():
    hist = history(routes={ROUTE: RouteStats(29, 10.0, 0.9)})
    assert status(service.rk7, facts(), hist) == ("not_available", service.FEW_ROUTE_DELIVERIES)


# --- RK8 slow category or heavy item -----------------------------------------------------


@pytest.mark.parametrize("grams, expected", [(10_001, "matched"), (10_000, "not_matched")])
def test_br25_rk8_heavy_item_edge(grams, expected):
    hist = history(products={"p1": Product("cat", "Cat", grams)})
    assert status(service.rk8, facts(), hist)[0] == expected


def test_br25_rk8_slow_category_with_enough_orders():
    hist = history(categories={"cat": (50, 0.15)})
    assert status(service.rk8, facts(), hist) == ("matched", None)
    hist = history(categories={"cat": (50, 0.149)})
    assert status(service.rk8, facts(), hist) == ("not_matched", None)


def test_ac36_rk8_not_available_when_no_category_can_be_assessed():
    for categories in ({"cat": (49, 0.9)}, {}):
        hist = history(categories=categories)
        assert status(service.rk8, facts(), hist) == ("not_available", service.NO_CATEGORY)
    hist = history(products={"p1": Product(None, None, 500)})
    assert status(service.rk8, facts(), hist) == ("not_available", service.NO_CATEGORY)


def test_ac36_rk8_heavy_item_matches_even_without_a_category():
    hist = history(products={"p1": Product(None, None, 20_000)})
    assert status(service.rk8, facts(), hist) == ("matched", None)


# --- RK9 busy period ---------------------------------------------------------------------


def daily(recent: int, prior: int, purchase: date) -> dict[date, int]:
    """`recent` orders a day for the 7 days up to `purchase`, `prior` a day for the 28 before."""
    counts = {purchase - timedelta(days=i): recent for i in range(7)}
    counts.update({purchase - timedelta(days=i): prior for i in range(7, 35)})
    return counts


def test_ac45_rk9_matched_at_one_and_a_half_times_the_prior_average():
    purchase = D - timedelta(days=2)
    order = facts(purchase_day=purchase)
    assert status(service.rk9, order, history(daily=daily(150, 100, purchase))) == ("matched", None)
    assert status(service.rk9, order, history(daily=daily(149, 100, purchase))) == ("not_matched", None)


def test_ac45_rk9_is_judged_on_each_orders_own_purchase_day():
    # 100 orders a day for months, then 150 a day for the last 7 days to D − 1.
    counts = {D - timedelta(days=i): 100 for i in range(8, 120)}
    counts.update({D - timedelta(days=i): 150 for i in range(1, 8)})
    hist = history(daily=counts)
    busy_day, quiet_day = D - timedelta(days=1), D - timedelta(days=40)
    assert status(service.rk9, facts(purchase_day=busy_day), hist) == ("matched", None)
    assert status(service.rk9, facts(purchase_day=quiet_day), hist) == ("not_matched", None)


def test_ac36_rk9_not_available_without_orders_in_the_four_weeks_before():
    purchase = D - timedelta(days=2)
    counts = {purchase - timedelta(days=i): 10 for i in range(7)}
    hist = history(daily=counts)
    assert status(service.rk9, facts(purchase_day=purchase), hist) == ("not_available", service.NO_PRIOR_ORDERS)


# --- all rules together ------------------------------------------------------------------


def test_ac36_one_rules_gap_never_stops_the_others():
    hist = history(routes={}, sellers={}, categories={})
    order = facts(promised_day=D + timedelta(days=2))  # RK4 matches
    results = {result.rule: result for result in service.evaluate_rules(order, hist)}
    assert [r.rule for r in service.evaluate_rules(order, hist)] == [f"RK{n}" for n in range(1, 10)]
    assert results["RK1"].status == "not_available"
    assert results["RK1"].missing == service.FEW_ROUTE_DELIVERIES
    assert results["RK6"].status == "not_available"
    assert results["RK4"].status == "matched"
    assert all(r.missing is None for r in results.values() if r.status != "not_available")
