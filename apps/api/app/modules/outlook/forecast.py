"""Expected demand arithmetic (spec OV-08 §7.2–§7.4).

Pure functions on a daily series ``{day: units}`` (a missing day is 0 units). Nothing
here reads the database, calls the AI or knows about HTTP, so DM-02 to DM-04 can reuse
it on any series (intent S8). Every method estimates the 28 days after an origin day
using only the 56 days ending on that origin.
"""

import math
import statistics
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

HISTORY_DAYS = 56  # the 8 weeks each method looks at
HORIZON_DAYS = 28  # the days each method estimates
TEST_STEP_DAYS = 7  # test dates are weekly (spec §7.3)

# Spec §7.2 step 1 (spec §13 OQ-05).
UNUSUAL_SHARE = 0.5  # more than 50% away from the usual level ...
UNUSUAL_MIN_UNITS = 10  # ... and at least 10 units away

MIN_TESTS = 4  # fewer test dates: no accuracy, low = high = total (spec §7.3)
UNCERTAIN_PERCENT = 20  # intent OQ-06
LOW_PERCENTILE = 10
HIGH_PERCENTILE = 90

STANDARD_METHOD = "recent_average"
# The four allowed methods, in a fixed order (intent BR121).
METHOD_LABELS: dict[str, str] = {
    "recent_average": "Recent average",
    "recent_average_no_spikes": "Recent average, ignoring unusual days",
    "recent_trend": "Recent trend",
    "repeat_last_28_days": "Repeat the last 28 days",
}
METHODS: tuple[str, ...] = tuple(METHOD_LABELS)

Series = Mapping[date, int]


def round_half_up(value: float, places: int = 0) -> float:
    """Round with halves away from zero, on the decimal value Python prints."""
    step = Decimal(1).scaleb(-places)
    return float(Decimal(repr(value)).quantize(step, rounding=ROUND_HALF_UP))


def history(origin: date) -> list[date]:
    """The 56 days ending on ``origin``, oldest first."""
    return [origin - timedelta(days=HISTORY_DAYS - 1 - k) for k in range(HISTORY_DAYS)]


def horizon(origin: date) -> list[date]:
    """The 28 days after ``origin``."""
    return [origin + timedelta(days=1 + k) for k in range(HORIZON_DAYS)]


def units_in(series: Series, days: Sequence[date]) -> int:
    return sum(series.get(day, 0) for day in days)


def weekday_factors(values: Mapping[date, float]) -> list[float]:
    """``factor(w)``: 7 × the share of the units that fell on weekday ``w`` (Monday = 0).

    All 1 when the days hold no units (spec §7.2).
    """
    total = sum(values.values())
    if total == 0:
        return [1.0] * 7
    by_weekday = [0.0] * 7
    for day, units in values.items():
        by_weekday[day.weekday()] += units
    return [7 * share / total for share in by_weekday]


@dataclass(frozen=True)
class UnusualDay:
    date: date
    units: int
    usual: float  # the median of the same weekday in the 56 days


def usual_levels(series: Series, origin: date) -> dict[date, float]:
    """Each day's usual level: the median of the 8 same weekdays in the 56 days."""
    days = history(origin)
    medians = {
        weekday: statistics.median(series.get(d, 0) for d in days if d.weekday() == weekday)
        for weekday in range(7)
    }
    return {day: medians[day.weekday()] for day in days}


def is_unusual(units: int, usual: float) -> bool:
    """Spec §7.2 step 1: more than 50% of the usual level and at least 10 units away."""
    gap = abs(units - usual)
    return gap > UNUSUAL_SHARE * usual and gap >= UNUSUAL_MIN_UNITS


def unusual_days(series: Series, origin: date) -> list[UnusualDay]:
    """The unusual days of the 56 days ending on ``origin``, in date order."""
    levels = usual_levels(series, origin)
    return [
        UnusualDay(date=day, units=series.get(day, 0), usual=usual)
        for day, usual in levels.items()
        if is_unusual(series.get(day, 0), usual)
    ]


def _recent_values(series: Series, origin: date, no_spikes: bool) -> dict[date, float]:
    values: dict[date, float] = {day: series.get(day, 0) for day in history(origin)}
    if no_spikes:
        for day in unusual_days(series, origin):
            values[day.date] = day.usual
    return values


def _average_with_pattern(values: Mapping[date, float], origin: date) -> list[float]:
    average = sum(values.values()) / HISTORY_DAYS
    factors = weekday_factors(values)
    return [average * factors[day.weekday()] for day in horizon(origin)]


def _trend(values: Mapping[date, float], origin: date) -> list[float]:
    """A least-squares line through the 8 weekly totals, extended to weeks 9–12."""
    days = history(origin)
    weeks = [sum(values[d] for d in days[7 * i : 7 * i + 7]) for i in range(8)]
    mean_x = 3.5
    mean_y = sum(weeks) / 8
    slope = sum((x - mean_x) * (y - mean_y) for x, y in enumerate(weeks)) / sum(
        (x - mean_x) ** 2 for x in range(8)
    )
    intercept = mean_y - slope * mean_x
    future = [max(0.0, intercept + slope * (8 + i)) for i in range(4)]
    factors = weekday_factors(values)
    return [future[k // 7] / 7 * factors[day.weekday()] for k, day in enumerate(horizon(origin))]


def daily_estimate(method: str, series: Series, origin: date) -> list[float]:
    """The 28 unrounded daily estimates after ``origin`` (spec §7.2)."""
    if method == "recent_average":
        return _average_with_pattern(_recent_values(series, origin, no_spikes=False), origin)
    if method == "recent_average_no_spikes":
        return _average_with_pattern(_recent_values(series, origin, no_spikes=True), origin)
    if method == "recent_trend":
        return _trend(_recent_values(series, origin, no_spikes=False), origin)
    if method == "repeat_last_28_days":
        return [float(series.get(day - timedelta(days=HORIZON_DAYS), 0)) for day in horizon(origin)]
    raise ValueError(f"unknown method {method!r}")


def total_of(daily: Sequence[float]) -> int:
    """Spec §7.2 step 2: the sum of the daily estimates, rounded half up."""
    return int(round_half_up(sum(daily)))


def round_to_total(values: Sequence[float], total: int) -> list[int]:
    """Spec §7.2 step 4: whole units summing exactly to ``total``, by largest remainder.

    Each value is rounded down, then the units still missing go one each to the values
    with the largest remainders; equal remainders go to the earlier day.
    """
    floors = [math.floor(v) for v in values]
    missing = total - sum(floors)
    if missing < 0 or missing > len(values):
        raise ValueError("total does not fit the values")
    order = sorted(range(len(values)), key=lambda i: (-(values[i] - floors[i]), i))
    for i in order[:missing]:
        floors[i] += 1
    return floors


# --- Test dates and accuracy (spec §7.3, §7.4) -------------------------------------------


def test_dates(series: Series, as_of: date) -> list[date]:
    """Weekly from ``as_of − 28`` back, while each of the 56 days ending on the date has
    at least 1 unit; oldest first (spec §7.3).

    A date whose following 28 days hold no units is left out, since it has no actual
    total to compare with (plan §21 OQ-05).
    """
    dates: list[date] = []
    origin = as_of - timedelta(days=HORIZON_DAYS)
    while all(series.get(day, 0) > 0 for day in history(origin)):
        if units_in(series, horizon(origin)) > 0:
            dates.append(origin)
        origin -= timedelta(days=TEST_STEP_DAYS)
    dates.reverse()
    return dates


def split_dates(dates: Sequence[date]) -> tuple[list[date], list[date]]:
    """The choosing half (the oldest ``floor(n / 2)``) and the reporting half (the rest)."""
    half = len(dates) // 2
    return list(dates[:half]), list(dates[half:])


@dataclass(frozen=True)
class TestPair:
    estimated: int  # e: the estimated 28-day total
    actual: int  # a: the actual 28-day total


def test_pairs(method: str, series: Series, dates: Sequence[date]) -> list[TestPair]:
    return [
        TestPair(
            estimated=total_of(daily_estimate(method, series, origin)),
            actual=units_in(series, horizon(origin)),
        )
        for origin in dates
    ]


def average_error_percent(pairs: Sequence[TestPair]) -> float:
    """The mean of |e − a| / a × 100, to one decimal (spec §7.4)."""
    errors = [abs(p.estimated - p.actual) / p.actual * 100 for p in pairs]
    return round_half_up(sum(errors) / len(errors), 1)


def nearest_rank(sorted_values: Sequence[float], percentile: int) -> float:
    """The nearest-rank percentile of an ascending, non-empty list."""
    rank = max(1, math.ceil(percentile * len(sorted_values) / 100))
    return sorted_values[rank - 1]


def range_ratios(pairs: Sequence[TestPair]) -> tuple[float, float] | None:
    """``r10`` and ``r90``: percentiles of a / e, leaving out e = 0 (spec §7.4)."""
    ratios = sorted(p.actual / p.estimated for p in pairs if p.estimated > 0)
    if not ratios:
        return None
    return nearest_rank(ratios, LOW_PERCENTILE), nearest_rank(ratios, HIGH_PERCENTILE)


def range_of(total: int, ratios: tuple[float, float] | None) -> tuple[int, int]:
    """Spec §7.2 step 3: ``floor(total × r10)`` to ``ceil(total × r90)``.

    Held so that ``low ≤ total ≤ high`` (spec §6.1) even when every past actual was
    above, or every one below, its estimate (plan §18 #2).
    """
    if ratios is None:
        return total, total
    r10, r90 = ratios
    return min(math.floor(total * r10), total), max(math.ceil(total * r90), total)


@dataclass(frozen=True)
class TestSummary:
    average_error_percent: float
    ranges_held: int
    tests: int
    ratios: tuple[float, float] | None


def summarise(method: str, series: Series, dates: Sequence[date]) -> TestSummary | None:
    """Error, range ratios and ranges held for a method on one set of test dates.

    The ratios are calibrated on the same dates they are counted on (spec §7.4, §13 OQ-06).
    None when there are no dates.
    """
    if not dates:
        return None
    pairs = test_pairs(method, series, dates)
    ratios = range_ratios(pairs)
    held = 0
    for pair in pairs:
        low, high = range_of(pair.estimated, ratios)
        held += low <= pair.actual <= high
    return TestSummary(
        average_error_percent=average_error_percent(pairs),
        ranges_held=held,
        tests=len(pairs),
        ratios=ratios,
    )


def is_uncertain(accuracy: TestSummary | None) -> bool:
    """Intent OQ-06: an average error of 20% or more. False with no accuracy."""
    return accuracy is not None and accuracy.average_error_percent >= UNCERTAIN_PERCENT


def choosing_summary(method: str, series: Series, as_of: date) -> TestSummary | None:
    """The method's results on the choosing half, as ``test_method`` reports them (§6.5)."""
    choosing, _ = split_dates(test_dates(series, as_of))
    return summarise(method, series, choosing)


@dataclass(frozen=True)
class Forecast:
    method: str
    total: int
    low: int
    high: int
    accuracy: TestSummary | None  # on the reporting half; None with fewer than 4 test dates
    uncertain: bool
    daily: list[int]  # whole units for D+1 … D+28, summing to total


def forecast(method: str, series: Series, as_of: date) -> Forecast:
    """The estimate for the 28 days after ``as_of``, with its range and accuracy."""
    if method not in METHOD_LABELS:
        raise ValueError(f"unknown method {method!r}")
    daily = daily_estimate(method, series, as_of)
    total = total_of(daily)
    dates = test_dates(series, as_of)
    accuracy = None
    if len(dates) >= MIN_TESTS:
        _, reporting = split_dates(dates)
        accuracy = summarise(method, series, reporting)
    low, high = range_of(total, accuracy.ratios if accuracy else None)
    return Forecast(
        method=method,
        total=total,
        low=low,
        high=high,
        accuracy=accuracy,
        uncertain=is_uncertain(accuracy),
        daily=round_to_total(daily, total),
    )
