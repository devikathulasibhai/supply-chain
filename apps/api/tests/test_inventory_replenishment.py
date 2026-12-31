"""The stock rules for one position: every status, the quantity, the action and the dates."""

import os
from datetime import date, timedelta

import pytest

from app.core.config import InventoryLimits, inventory_limits
from app.modules.inventory import replenishment as rp
from app.modules.inventory.replenishment import Action, Incoming, Inputs, Status, assess

D = date(2026, 6, 30)
LIMITS = InventoryLimits()


def steady(per_day: int, days: int = 28) -> list[int]:
    return [per_day] * days


def inputs(on_hand, expected_28=84, sales=None, lead=9, incoming=(), reserved=None):
    """Default: 3 units a day (84 in 28 days), no spread, a 9-day lead time."""
    return Inputs(on_hand=on_hand, expected_28=expected_28,
                  recent_sales=steady(3) if sales is None else sales, lead_time=lead,
                  incoming=list(incoming), reserved=reserved)


def arriving(days_after: int, units: int) -> Incoming:
    return Incoming(D - timedelta(days=1), D + timedelta(days=days_after), units)


# --- the figures --------------------------------------------------------------------------------

def test_the_worked_example_low_stock_order_now():
    """12 units, 3 a day, no spread, 9-day lead time, nothing on the way."""
    a = assess(inputs(12), D, LIMITS)
    assert a.available == 12 and a.daily_demand == 3.0
    assert a.days_left == 4.0
    assert a.lead_demand == 27.0 and a.safety_stock == 0.0 and a.reorder_point == 27.0
    assert a.cover_demand == 117.0  # 3 x (9 + 30)
    assert a.quantity_before_rounding == 105.0 and a.quantity == 105
    assert a.status is Status.LOW_STOCK and a.action is Action.ORDER_NOW and a.order_by == D


def test_safety_stock_is_the_factor_times_the_spread_times_the_root_of_the_lead_time():
    sales = [0, 6] * 14  # mean 3, spread 3
    a = assess(inputs(200, sales=sales, lead=4), D, LIMITS)
    assert a.spread == pytest.approx(3.0)
    assert a.safety_stock == rp.one_decimal(1.65 * 3.0 * 2)  # 9.9
    assert a.reorder_point == pytest.approx(21.9)


def test_the_quantity_is_rounded_up_and_never_negative():
    a = assess(inputs(12, expected_28=85), D, LIMITS)  # 85/28 a day
    assert a.quantity_before_rounding == pytest.approx(rp.one_decimal(a.cover_demand + a.safety_stock - 12))
    assert a.quantity == -(-a.quantity_before_rounding // 1)  # ceil
    rich = assess(inputs(1000), D, LIMITS)
    assert rich.quantity == 0


def test_available_stock_takes_off_reserved_stock_when_recorded():
    assert assess(inputs(50, reserved=20), D, LIMITS).available == 30
    assert assess(inputs(50), D, LIMITS).available == 50  # not recorded: the stock on hand


# --- one status each, in order -----------------------------------------------------------------

def test_out_of_stock_comes_first():
    a = assess(inputs(0), D, LIMITS)
    assert a.status is Status.OUT_OF_STOCK and a.action is Action.ORDER_NOW and a.quantity == 117


def test_out_of_stock_even_without_a_lead_time():
    a = assess(inputs(0, lead=None), D, LIMITS)
    assert a.status is Status.OUT_OF_STOCK
    assert a.action is Action.NOT_ENOUGH_DATA and a.quantity is None and a.missing == (rp.MISSING_LEAD_TIME,)


def test_low_stock_at_the_reorder_point():
    assert assess(inputs(27), D, LIMITS).status is Status.LOW_STOCK  # at it
    assert assess(inputs(28), D, LIMITS).status is not Status.LOW_STOCK


def test_future_risk_when_stock_falls_below_the_reorder_point_within_30_days():
    a = assess(inputs(60), D, LIMITS)  # 60 - 90 < 27
    assert a.status is Status.FUTURE_RISK
    assert a.action is Action.ORDER_SOON and a.quantity == 57
    assert a.order_by == D + timedelta(days=11)  # 60 - 11 x 3 = 27, the reorder point


def test_future_risk_when_stock_on_the_way_arrives_after_the_stock_runs_out():
    """Plenty is on the way, but only after 40 days; 100 units last 33 days."""
    a = assess(inputs(100, incoming=[arriving(40, 500)]), D, LIMITS)
    assert a.status is Status.FUTURE_RISK
    assert a.runs_out_on == D + timedelta(days=34)
    # Ordering more would arrive no sooner than what is already on the way.
    assert a.quantity == 0 and a.action is Action.WAIT_FOR_INCOMING and a.order_by is None


def test_overstocked_with_more_than_90_days_of_stock():
    a = assess(inputs(300), D, LIMITS)  # 100 days
    assert a.status is Status.OVERSTOCKED and a.days_left == 100.0
    assert a.action is Action.REDUCE_OR_PAUSE and a.quantity == 0


def test_overstocked_when_there_is_stock_and_no_demand():
    a = assess(inputs(5, expected_28=0, sales=steady(0)), D, LIMITS)
    assert a.daily_demand == 0 and a.days_left is None  # "N/A", never a division error
    assert a.status is Status.OVERSTOCKED and a.action is Action.REDUCE_OR_PAUSE


def test_no_stock_and_no_demand_needs_no_order():
    a = assess(inputs(0, expected_28=0, sales=steady(0)), D, LIMITS)
    assert a.status is Status.OUT_OF_STOCK and a.days_left is None
    assert a.quantity == 0 and a.action is Action.NO_ACTION


def test_healthy_otherwise():
    a = assess(inputs(200), D, LIMITS)  # 66.7 days
    assert a.status is Status.HEALTHY and a.action is Action.NO_ACTION
    assert a.quantity == 0 and a.order_by is None


# --- missing data ------------------------------------------------------------------------------

@pytest.mark.parametrize(("lead", "expected", "missing"), [
    (None, 84, (rp.MISSING_LEAD_TIME,)),
    (9, None, (rp.MISSING_HISTORY,)),
    (None, None, (rp.MISSING_LEAD_TIME, rp.MISSING_HISTORY)),
])
def test_missing_data_gives_no_invented_number(lead, expected, missing):
    a = assess(inputs(40, expected_28=expected, lead=lead), D, LIMITS)
    assert a.status is Status.NOT_ENOUGH_DATA and a.action is Action.NOT_ENOUGH_DATA
    assert a.missing == missing
    assert a.quantity is None and a.order_by is None and a.reorder_point is None
    if expected is None:
        assert a.days_left is None
    else:
        assert a.days_left == pytest.approx(13.3)  # still shown: it needs no lead time


# --- stock on the way --------------------------------------------------------------------------

def test_stock_on_the_way_is_deducted_and_counted_on_its_arrival_day():
    on_time = assess(inputs(60, incoming=[arriving(5, 40)]), D, LIMITS)
    assert on_time.incoming_units == 40
    assert on_time.quantity == 57 - 40
    # 60 + 40 - 90 = 10 < 27: still at risk, so order the rest soon.
    assert on_time.status is Status.FUTURE_RISK and on_time.action is Action.ORDER_SOON


def test_enough_on_the_way_means_wait_for_incoming_stock():
    a = assess(inputs(20, incoming=[arriving(3, 200)]), D, LIMITS)
    assert a.status is Status.LOW_STOCK and a.quantity == 0
    assert a.action is Action.WAIT_FOR_INCOMING


def test_stock_arriving_after_the_look_ahead_does_not_count_towards_it():
    late = assess(inputs(200, incoming=[arriving(31, 500)]), D, LIMITS)
    assert late.status is Status.HEALTHY  # 200 - 90 = 110 >= 27 without it


# --- ordering and limits -----------------------------------------------------------------------

def test_urgency_sorts_by_status_then_fewest_days_left():
    keys = [rp.urgency_key(Status.HEALTHY, 5.0), rp.urgency_key(Status.LOW_STOCK, 9.0),
            rp.urgency_key(Status.LOW_STOCK, 2.0), rp.urgency_key(Status.OVERSTOCKED, None),
            rp.urgency_key(Status.OUT_OF_STOCK, 0.0)]
    assert sorted(keys) == [keys[4], keys[2], keys[1], keys[3], keys[0]]


def test_the_lead_time_is_the_rounded_up_median_within_the_limits():
    assert rp.lead_time([1.2, 3.4, 8.9], LIMITS) == 4
    assert rp.lead_time([0.1, 0.2], LIMITS) == 2
    assert rp.lead_time([40.0], LIMITS) == 14
    assert rp.lead_time([], LIMITS) is None


def test_the_limits_come_from_settings_and_change_the_result(monkeypatch):
    monkeypatch.setenv("INVENTORY_OVERSTOCK_DAYS", "120")
    monkeypatch.setenv("INVENTORY_SAFETY_FACTOR", "2")
    monkeypatch.setenv("INVENTORY_COVER_DAYS", "not a number")  # ignored
    limits = inventory_limits()
    assert limits.overstock_days == 120 and limits.safety_factor == 2.0 and limits.cover_days == 30
    assert assess(inputs(300), D, limits).status is Status.HEALTHY  # 100 days: no longer over 120


def test_no_environment_override_gives_the_defaults(monkeypatch):
    for name in [n for n in os.environ if n.startswith("INVENTORY_")]:
        monkeypatch.delenv(name)
    assert inventory_limits() == InventoryLimits()
