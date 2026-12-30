"""Unit tests of the expected-demand arithmetic (spec OV-08 §7.2–§7.4; plan T2).

The module is imported whole, so pytest does not collect its ``test_dates`` function
or its ``Test…`` classes as tests.
"""

from datetime import date, timedelta

import pytest

from app.modules.outlook import forecast as fc

ORIGIN = date(2018, 6, 30)  # a Saturday


def days_back(origin: date, count: int) -> list[date]:
    return [origin - timedelta(days=count - 1 - k) for k in range(count)]


def steady(origin: date, count: int, units: int) -> dict[date, int]:
    return {day: units for day in days_back(origin, count)}


# --- Methods (BR121, BR112) --------------------------------------------------------------


def test_weekday_factors_follow_the_weekday_share():
    series = {d: (14 if d.weekday() == 0 else 7) for d in fc.history(ORIGIN)}
    factors = fc.weekday_factors(series)
    assert factors[0] == pytest.approx(1.75)
    assert all(f == pytest.approx(0.875) for f in factors[1:])
    assert sum(factors) == pytest.approx(7)


def test_weekday_factors_are_all_one_with_no_units():
    assert fc.weekday_factors({d: 0 for d in fc.history(ORIGIN)}) == [1.0] * 7


def test_BR121_recent_average_is_the_mean_with_the_weekday_pattern():
    series = {d: (14 if d.weekday() == 0 else 7) for d in fc.history(ORIGIN)}
    daily = fc.daily_estimate("recent_average", series, ORIGIN)
    assert len(daily) == 28
    for day, value in zip(fc.horizon(ORIGIN), daily):
        assert value == pytest.approx(14 if day.weekday() == 0 else 7)
    assert fc.total_of(daily) == 4 * 14 + 24 * 7


def test_recent_average_on_no_units_is_zero():
    daily = fc.daily_estimate("recent_average", {}, ORIGIN)
    assert daily == [0.0] * 28


def test_recent_average_uses_only_the_56_days_ending_on_the_origin():
    series = steady(ORIGIN, 56, 10)
    series[ORIGIN - timedelta(days=56)] = 1000  # the 57th day back
    series[ORIGIN + timedelta(days=1)] = 1000  # after the origin (AC-121)
    assert fc.total_of(fc.daily_estimate("recent_average", series, ORIGIN)) == 280


def with_spike(base: int, spike: int) -> tuple[dict[date, int], date]:
    series = steady(ORIGIN, 56, base)
    day = ORIGIN - timedelta(days=10)
    series[day] = spike
    return series, day


@pytest.mark.parametrize(
    ("base", "spike", "unusual"),
    [
        (20, 32, True),  # +60% and +12 units
        (20, 28, False),  # +40%
        (10, 18, False),  # +80% but only +8 units
        (20, 30, False),  # exactly 50%: not more than 50%
        (16, 26, True),  # exactly 10 units, +62.5%
        (20, 8, True),  # −60% and −12 units: a drop counts too
    ],
)
def test_unusual_day_boundaries(base, spike, unusual):
    series, day = with_spike(base, spike)
    found = fc.unusual_days(series, ORIGIN)
    if unusual:
        assert found == [fc.UnusualDay(date=day, units=spike, usual=base)]
    else:
        assert found == []


def test_usual_level_is_the_median_of_the_same_weekday():
    series = {d: d.weekday() * 10 + 5 for d in fc.history(ORIGIN)}
    levels = fc.usual_levels(series, ORIGIN)
    assert all(levels[d] == d.weekday() * 10 + 5 for d in fc.history(ORIGIN))


def test_BR121_no_spikes_equals_recent_average_without_unusual_days():
    series = {d: (14 if d.weekday() == 0 else 7) for d in fc.history(ORIGIN)}
    assert fc.daily_estimate("recent_average_no_spikes", series, ORIGIN) == fc.daily_estimate(
        "recent_average", series, ORIGIN
    )


def test_BR121_no_spikes_replaces_an_unusual_day_by_its_usual_level():
    series, _ = with_spike(20, 300)
    assert fc.total_of(fc.daily_estimate("recent_average_no_spikes", series, ORIGIN)) == 560
    assert fc.total_of(fc.daily_estimate("recent_average", series, ORIGIN)) == 700


def weekly(origin: date, per_day_by_week: list[int]) -> dict[date, int]:
    days = fc.history(origin)
    return {day: per_day_by_week[i // 7] for i, day in enumerate(days)}


def test_BR121_recent_trend_extends_the_weekly_line():
    series = weekly(ORIGIN, [10, 20, 30, 40, 50, 60, 70, 80])  # weeks 70, 140, …, 560
    daily = fc.daily_estimate("recent_trend", series, ORIGIN)
    assert daily[:7] == pytest.approx([90] * 7)  # week 9: 630
    assert daily[21:] == pytest.approx([120] * 7)  # week 12: 840
    assert fc.total_of(daily) == 630 + 700 + 770 + 840


def test_recent_trend_is_floored_at_zero():
    series = weekly(ORIGIN, [80, 70, 60, 50, 40, 30, 20, 10])
    daily = fc.daily_estimate("recent_trend", series, ORIGIN)
    assert daily == [0.0] * 28


def test_BR121_repeat_last_28_days_copies_the_days_28_earlier():
    series = {d: i for i, d in enumerate(fc.history(ORIGIN))}
    daily = fc.daily_estimate("repeat_last_28_days", series, ORIGIN)
    assert daily == [float(i) for i in range(28, 56)]


def test_unknown_method_is_refused():
    with pytest.raises(ValueError):
        fc.daily_estimate("ask_the_model", {}, ORIGIN)
    with pytest.raises(ValueError):
        fc.forecast("ask_the_model", {}, ORIGIN)


def test_the_four_methods_are_fixed_in_order():
    assert fc.METHODS == (
        "recent_average",
        "recent_average_no_spikes",
        "recent_trend",
        "repeat_last_28_days",
    )
    assert fc.STANDARD_METHOD == "recent_average"


# --- Rounding (BR117) --------------------------------------------------------------------


def test_total_is_rounded_half_up():
    assert fc.total_of([0.25, 0.25]) == 1
    assert fc.total_of([0.2, 0.2]) == 0
    assert fc.total_of([1.5, 1.0]) == 3


def test_BR117_daily_estimates_sum_exactly_to_the_total():
    values = [10.4, 10.4, 10.4, 10.3, 9.9]
    total = fc.total_of(values)
    rounded = fc.round_to_total(values, total)
    assert sum(rounded) == total == 51
    # Floors sum to 49; the 2 missing units go to 9.9, then to the earliest 0.4.
    assert rounded == [11, 10, 10, 10, 10]


def test_round_to_total_gives_ties_to_the_earlier_day():
    assert fc.round_to_total([1.5, 1.5, 1.0], 4) == [2, 1, 1]
    assert fc.round_to_total([0.3, 0.3, 0.4], 1) == [0, 0, 1]


def test_round_to_total_refuses_a_total_that_does_not_fit():
    with pytest.raises(ValueError):
        fc.round_to_total([1.0, 1.0], 5)


def test_round_half_up_to_one_decimal():
    assert fc.round_half_up(13.35, 1) == 13.4
    assert fc.round_half_up(13.25, 1) == 13.3
    assert fc.round_half_up(16.04, 1) == 16.0


# --- Test dates (BR115; spec §7.3) -------------------------------------------------------


def test_test_dates_are_weekly_back_from_D_minus_28_while_sales_are_continuous():
    # Continuous sales on the 120 days ending on D: the 56 days ending on a test date
    # fit when it is at least 55 days after the first day.
    series = steady(ORIGIN, 120, 5)
    first = ORIGIN - timedelta(days=119)
    dates = fc.test_dates(series, ORIGIN)
    expected = []
    origin = ORIGIN - timedelta(days=28)
    while origin - timedelta(days=55) >= first:
        expected.append(origin)
        origin -= timedelta(days=7)
    assert dates == sorted(expected)
    assert dates[-1] == ORIGIN - timedelta(days=28)
    assert len(dates) == 6


def test_test_dates_stop_at_the_first_gap():
    series = steady(ORIGIN, 200, 5)
    gap = ORIGIN - timedelta(days=100)
    series[gap] = 0
    dates = fc.test_dates(series, ORIGIN)
    assert dates  # some dates are newer than the gap's reach
    assert all(d - timedelta(days=55) > gap for d in dates)
    # The next date back would include the gap.
    assert dates[0] - timedelta(days=7) - timedelta(days=55) <= gap


def test_test_dates_leave_out_a_date_with_no_actual_units():
    series = steady(ORIGIN - timedelta(days=28), 90, 5)  # nothing in the last 28 days
    dates = fc.test_dates(series, ORIGIN)
    assert ORIGIN - timedelta(days=28) not in dates


def test_test_dates_never_use_days_after_D():
    series = steady(ORIGIN, 120, 5)
    later = dict(series)
    for k in range(1, 100):
        later[ORIGIN + timedelta(days=k)] = 999
    assert fc.test_dates(later, ORIGIN) == fc.test_dates(series, ORIGIN)


@pytest.mark.parametrize(("n", "choosing"), [(0, 0), (1, 0), (3, 1), (4, 2), (5, 2), (66, 33)])
def test_split_dates_choosing_is_the_oldest_floor_half(n, choosing):
    dates = [ORIGIN - timedelta(days=7 * (n - k)) for k in range(n)]
    old, new = fc.split_dates(dates)
    assert old == dates[:choosing]
    assert new == dates[choosing:]


# --- Accuracy and range (BR114, BR115; spec §7.4) ----------------------------------------


def pairs(*values: tuple[int, int]) -> list:
    return [fc.TestPair(estimated=e, actual=a) for e, a in values]


def test_AC119_average_error_is_the_mean_of_absolute_errors_over_actuals():
    assert fc.average_error_percent(pairs((110, 100), (90, 100), (100, 125))) == 13.3


def test_AC119_range_ratios_by_nearest_rank():
    ratios = fc.range_ratios(pairs((110, 100), (90, 100), (100, 125)))
    assert ratios == (pytest.approx(100 / 110), pytest.approx(1.25))
    ten = pairs(*[(100, 91 + k) for k in range(10)])  # a / e = 0.91 … 1.00
    assert fc.range_ratios(ten) == (pytest.approx(0.91), pytest.approx(0.99))


def test_range_ratios_leave_out_a_zero_estimate():
    assert fc.range_ratios(pairs((0, 50), (100, 120))) == (pytest.approx(1.2), pytest.approx(1.2))
    assert fc.range_ratios(pairs((0, 50))) is None


def test_range_is_floor_and_ceil_and_holds_the_total():
    assert fc.range_of(6750, (0.8, 1.5363)) == (5400, 10371)
    assert fc.range_of(100, None) == (100, 100)
    assert fc.range_of(100, (1.2, 1.5)) == (100, 150)  # every actual was above
    assert fc.range_of(100, (0.5, 0.9)) == (50, 100)  # every actual was below


def test_AC119_summary_counts_ranges_held_on_the_same_dates():
    series = steady(ORIGIN, 200, 10)
    dates = fc.test_dates(series, ORIGIN)
    summary = fc.summarise("recent_average", series, dates)
    assert summary == fc.TestSummary(
        average_error_percent=0.0, ranges_held=len(dates), tests=len(dates), ratios=(1.0, 1.0)
    )
    assert fc.summarise("recent_average", series, []) is None


def test_AC119_forecast_reports_on_the_newer_half():
    # Steady sales, then a step up 70 days before D: the newer tests miss, the older ones do not.
    series = steady(ORIGIN, 400, 10)
    for day in days_back(ORIGIN, 70):
        series[day] = 20
    dates = fc.test_dates(series, ORIGIN)
    _, reporting = fc.split_dates(dates)
    result = fc.forecast("recent_average", series, ORIGIN)
    assert result.accuracy == fc.summarise("recent_average", series, reporting)
    assert result.accuracy.tests == len(reporting)
    assert result.accuracy.average_error_percent > 0
    assert result.low <= result.total <= result.high


def test_forecast_on_steady_sales():
    series = steady(ORIGIN, 200, 10)
    result = fc.forecast("recent_average", series, ORIGIN)
    assert result.total == 280
    assert (result.low, result.high) == (280, 280)
    assert result.daily == [10] * 28
    assert result.uncertain is False
    assert result.accuracy.average_error_percent == 0.0


@pytest.mark.parametrize(("count", "has_accuracy"), [(3, False), (4, True)])
def test_fewer_than_four_test_dates_give_no_accuracy_and_no_range(count, has_accuracy):
    # 55 + 28 + 7 × (count − 1) + 1 days of continuous sales give exactly ``count`` dates.
    days = 55 + 28 + 7 * (count - 1) + 1
    series = steady(ORIGIN, days, 10)
    series[ORIGIN] = 40  # so the estimate is not exact
    assert len(fc.test_dates(series, ORIGIN)) == count
    result = fc.forecast("recent_average", series, ORIGIN)
    assert (result.accuracy is not None) is has_accuracy
    if not has_accuracy:
        assert result.low == result.high == result.total
        assert result.uncertain is False


@pytest.mark.parametrize(("error", "uncertain"), [(19.9, False), (20.0, True), (35.0, True)])
def test_uncertain_from_twenty_percent(error, uncertain):
    summary = fc.TestSummary(average_error_percent=error, ranges_held=8, tests=10, ratios=(0.9, 1.1))
    assert fc.is_uncertain(summary) is uncertain
    assert fc.is_uncertain(None) is False


def test_choosing_summary_uses_the_older_half():
    series = steady(ORIGIN, 400, 10)
    for day in days_back(ORIGIN, 70):
        series[day] = 20
    choosing, _ = fc.split_dates(fc.test_dates(series, ORIGIN))
    assert fc.choosing_summary("recent_average", series, ORIGIN) == fc.summarise(
        "recent_average", series, choosing
    )


def test_forecast_ignores_sales_after_D():
    series = steady(ORIGIN, 300, 10)
    series[ORIGIN - timedelta(days=3)] = 50
    later = dict(series)
    for k in range(1, 120):
        later[ORIGIN + timedelta(days=k)] = 500
    assert fc.forecast("recent_average", later, ORIGIN) == fc.forecast("recent_average", series, ORIGIN)
