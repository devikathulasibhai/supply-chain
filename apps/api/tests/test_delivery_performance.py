"""OV-03: delivery performance (spec tasks/work/OV-03/spec.md §§6–8, plan §9)."""

import sqlite3
from datetime import date, timedelta

import pytest

from app.db.olist import TABLES
from app.modules.orders import service

TABLE_DEFS = {table.name: table for table in TABLES}
ORDER_COLUMNS = (
    "order_id", "customer_id", "order_status", "order_purchase_timestamp",
    "order_delivered_customer_date", "order_estimated_delivery_date",
)

# The latest purchase date in every fixture below, so the reference day (intent BR15).
REF = date(2018, 10, 17)
ANCHOR = ("anchor", "c-anchor", "canceled", "2018-10-17 10:00:00", None, "2018-10-30 00:00:00")
AUG1, AUG28 = date(2018, 8, 1), date(2018, 8, 28)


def promised(day: date) -> str:
    return f"{day.isoformat()} 00:00:00"


def days_before_ref(days: int) -> str:
    """A promised date `days` calendar days before the reference day."""
    return promised(REF - timedelta(days=days))


def order(order_id, purchased, status="delivered", delivered=None, promise="2018-08-20 00:00:00"):
    """One olist_orders row; a date of None (or "") is not recorded."""
    return (order_id, f"c-{order_id}", status, purchased, delivered, promise)


def open_order(order_id, days_past, purchased="2018-08-05 09:00:00", status="shipped"):
    """An open order whose promised day is `days_past` days before the reference day."""
    return order(order_id, purchased, status, None, days_before_ref(days_past))


@pytest.fixture
def make_db(tmp_path):
    """Build a small Olist-shaped database with the delivery dates, and return its path."""

    def build(orders=(), with_orders_table=True, anchor=True):
        path = tmp_path / "olist.db"
        conn = sqlite3.connect(path)
        if with_orders_table:
            table = TABLE_DEFS["olist_orders"]
            cols = ", ".join(f'"{col}" {kind}' for col, kind in table.columns)
            conn.execute(f'CREATE TABLE "olist_orders" ({cols})')
            rows = list(orders) + ([ANCHOR] if anchor else [])
            conn.executemany(
                f"INSERT INTO olist_orders ({', '.join(ORDER_COLUMNS)}) VALUES (?, ?, ?, ?, ?, ?)",
                rows,
            )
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
def perf(make_db, open_db):
    """delivery_performance over a fresh database holding `orders` (plus the anchor)."""

    def run(orders, start=AUG1, end=AUG28, **kwargs):
        return service.delivery_performance(open_db(make_db(orders, **kwargs)), start, end)

    return run


# --- service ----------------------------------------------------------------------------


def test_service_case1_on_time_late_and_rate(perf):
    """Intent case 1 / AC-21, AC-22, AC-23: day before and same day are on time, day after late."""
    result = perf([
        order("before", "2018-08-02 10:00:00", delivered="2018-08-19 12:00:00"),
        order("same", "2018-08-03 10:00:00", delivered="2018-08-20 08:00:00"),
        order("after", "2018-08-04 10:00:00", delivered="2018-08-21 08:00:00"),
    ])

    assert (result.delivered.on_time, result.delivered.late) == (2, 1)
    assert result.delivered.on_time_rate == pytest.approx(200 / 3)


def test_service_ac21_returns_on_time_late_and_overdue(perf):
    """AC-21: the on-time, late and overdue figures for a period."""
    result = perf([
        order("on", "2018-08-02 10:00:00", delivered="2018-08-10 12:00:00"),
        order("late", "2018-08-03 10:00:00", delivered="2018-08-25 12:00:00"),
        open_order("overdue", 10),
    ])

    assert (result.delivered.on_time, result.delivered.late) == (1, 1)
    assert (result.open.overdue, result.open.no_outcome) == (1, 0)


def test_service_ac22_rate_from_delivered_only(perf):
    """AC-22: open and cancelled orders do not change the rate."""
    result = perf([
        order("on", "2018-08-02 10:00:00", delivered="2018-08-10 12:00:00"),
        order("late", "2018-08-03 10:00:00", delivered="2018-08-25 12:00:00"),
        open_order("open", 10),
        order("cancelled", "2018-08-04 10:00:00", "canceled", delivered="2018-08-10 12:00:00"),
        order("unavailable", "2018-08-05 10:00:00", "unavailable"),
    ])

    assert result.delivered.on_time_rate == pytest.approx(50.0)


def test_service_ac23_delivered_on_promised_day_is_on_time(perf):
    """AC-23: delivered late in the day on the promised day is still on time (time ignored)."""
    result = perf([order("same", "2018-08-02 10:00:00", delivered="2018-08-20 23:59:59")])

    assert (result.delivered.on_time, result.delivered.late) == (1, 0)


def test_service_ac25_open_figures_ignore_period(make_db, open_db):
    """AC-25 / BR18: the same open figures for any period; an order placed outside it counts."""
    db = open_db(make_db([
        open_order("inside", 10, purchased="2018-08-05 09:00:00"),
        open_order("long-before", 20, purchased="2017-01-10 09:00:00"),
        open_order("no-outcome", 60, purchased="2017-02-10 09:00:00"),
    ]))

    periods = [(AUG1, AUG28), (date(2016, 1, 1), date(2016, 1, 1)), (None, None)]
    figures = [service.delivery_performance(db, start, end).open for start, end in periods]

    assert {(f.overdue, f.no_outcome) for f in figures} == {(2, 1)}


def test_service_ac26_rate_none_when_nothing_delivered(perf):
    """AC-26: no delivered order in the selection → 0, 0 and no rate (not 0%)."""
    result = perf([
        open_order("open", 10),
        order("cancelled", "2018-08-04 10:00:00", "canceled", delivered="2018-08-10 12:00:00"),
    ])

    assert (result.delivered.on_time, result.delivered.late) == (0, 0)
    assert result.delivered.on_time_rate is None


def test_service_ac26_empty_period_gives_zeros_not_none(perf):
    """AC-26 / spec §7 step 4: a period with no orders at all gives 0, not null."""
    result = perf([], start=date(2016, 1, 1), end=date(2016, 1, 2))

    assert (result.delivered.on_time, result.delivered.late, result.delivered.on_time_rate) == (0, 0, None)
    assert (result.open.overdue, result.open.no_outcome) == (0, 0)


def test_service_ac27_more_than_45_days_is_no_outcome(perf):
    """AC-27 / BR17: an open order 60 days past its promise has no outcome recorded, not overdue."""
    result = perf([open_order("old", 60)])

    assert (result.open.overdue, result.open.no_outcome) == (0, 1)


@pytest.mark.parametrize(
    ("days_past", "expected"),
    [(-3, (0, 0)), (0, (0, 0)), (1, (1, 0)), (45, (1, 0)), (46, (0, 1))],
)
def test_service_ac28_boundary_45_overdue_46_no_outcome(perf, days_past, expected):
    """AC-28 / BR15, BR17, BR20: 1–45 days → overdue; 46+ → no outcome; due today or later → neither."""
    result = perf([open_order("o", days_past)])

    assert (result.open.overdue, result.open.no_outcome) == expected
    assert result.open.no_outcome_after_days == 45


def test_service_br13_cancelled_and_status_conflicts(perf):
    """BR13: canceled/unavailable in no figure; 'delivered' without a delivery date is open; '' is missing."""
    result = perf([
        order("canceled-delivered", "2018-08-02 10:00:00", "canceled", delivered="2018-08-10 12:00:00"),
        order("canceled-open", "2018-08-02 10:00:00", "canceled", promise=days_before_ref(10)),
        order("unavailable", "2018-08-02 10:00:00", "unavailable", promise=days_before_ref(10)),
        order("delivered-no-date", "2018-08-02 10:00:00", "delivered", promise=days_before_ref(10)),
        order("empty-date", "2018-08-02 10:00:00", "shipped", delivered="", promise=days_before_ref(60)),
    ])

    assert (result.delivered.on_time, result.delivered.late) == (0, 0)
    assert (result.open.overdue, result.open.no_outcome) == (1, 1)


def test_service_br13_delivered_matches_fulfilment_delivered_stage(make_db, open_db):
    """BR13 / spec §12: on_time + late equals OV-02's Delivered stage, for several periods."""
    db = open_db(make_db([
        order("a", "2018-08-02 10:00:00", delivered="2018-08-10 12:00:00"),
        order("b", "2018-08-20 10:00:00", delivered="2018-09-25 12:00:00"),
        order("c", "2018-07-15 10:00:00", delivered="2018-07-20 12:00:00"),
        order("d", "2018-08-05 10:00:00", "canceled", delivered="2018-08-10 12:00:00"),
        open_order("e", 10),
    ]))

    for start, end in [(AUG1, AUG28), (date(2018, 7, 1), date(2018, 8, 31)), (None, None)]:
        figures = service.delivery_performance(db, start, end).delivered
        stages = {s.stage: s.orders for s in service.stage_counts(db, start, end).stages}
        assert figures.on_time + figures.late == stages["delivered"]


def test_service_br16_rate_unrounded(perf):
    """BR16: the rate is returned unrounded; the UI rounds it."""
    result = perf([
        order("1", "2018-08-02 10:00:00", delivered="2018-08-10 12:00:00"),
        order("2", "2018-08-02 10:00:00", delivered="2018-08-10 12:00:00"),
        order("3", "2018-08-02 10:00:00", delivered="2018-08-25 12:00:00"),
    ])

    assert result.delivered.on_time_rate == 2 / 3 * 100


def test_service_br19_delivered_by_purchase_date(perf):
    """BR19: an order placed before the period and delivered in it is not counted; one placed in it is."""
    result = perf([
        order("before", "2018-07-31 23:59:59", delivered="2018-08-05 12:00:00"),
        order("inside", "2018-08-28 23:59:59", delivered="2018-09-30 12:00:00"),
        order("after", "2018-08-29 00:00:00", delivered="2018-08-30 12:00:00"),
    ])

    assert (result.delivered.on_time, result.delivered.late) == (0, 1)


@pytest.mark.parametrize("missing", [None, ""])
def test_service_oqs2_no_promised_date(perf, missing):
    """Spec OQ-S2: an open or delivered order with no recorded promised date is in no figure."""
    result = perf([
        order("delivered", "2018-08-02 10:00:00", delivered="2018-08-10 12:00:00", promise=missing),
        order("open", "2016-10-02 10:00:00", "shipped", promise=missing),
    ])

    assert (result.delivered.on_time, result.delivered.late) == (0, 0)
    assert (result.open.overdue, result.open.no_outcome) == (0, 0)


def test_service_reference_date_is_latest_order_date(make_db, open_db):
    """BR15: "past the promise" is measured on the latest purchase date, not today."""
    db = open_db(make_db([open_order("o", 10)]))

    result = service.delivery_performance(db, None, None)

    assert result.open.reference_date == REF == result.latest_order_date
    assert result.period.end == REF and result.period.days == 28
    assert result.is_default_period is True


def test_service_validation(make_db, open_db):
    """Spec §7 step 1: both dates or neither, and start on or before end."""
    db = open_db(make_db([]))

    with pytest.raises(service.PeriodIncomplete):
        service.delivery_performance(db, AUG1, None)
    with pytest.raises(service.PeriodStartAfterEnd):
        service.delivery_performance(db, AUG28, AUG1)


@pytest.mark.parametrize("kwargs", [{"with_orders_table": False}, {"anchor": False}])
def test_service_unavailable(make_db, open_db, kwargs):
    """AC-29: no orders table, or no orders → OrderDataUnavailable."""
    db = open_db(make_db([], **kwargs))

    with pytest.raises(service.OrderDataUnavailable):
        service.delivery_performance(db, None, None)


# --- API --------------------------------------------------------------------------------

URL = "/api/orders/delivery"


@pytest.fixture
def api_db(make_db, monkeypatch):
    """Point the app at a small database built by make_db."""

    def use(*args, **kwargs):
        path = make_db(*args, **kwargs)
        monkeypatch.setenv("DATABASE_PATH", str(path))
        return path

    return use


def test_api_default_period_shape(client, api_db):
    """Spec §6.1: no period → 200 in the §6.1 shape, for the default period."""
    api_db([open_order("overdue", 10), open_order("old", 60)])

    response = client.get(URL)

    assert response.status_code == 200
    body = response.json()
    assert list(body) == ["period", "is_default_period", "latest_order_date", "delivered", "open"]
    assert body["period"] == {"start": "2018-09-20", "end": "2018-10-17", "days": 28}
    assert body["is_default_period"] is True
    assert body["delivered"] == {"on_time": 0, "late": 0, "on_time_rate": None}
    assert body["open"] == {"reference_date": "2018-10-17", "overdue": 1, "no_outcome": 1, "no_outcome_after_days": 45}


def test_api_explicit_period(client, api_db):
    """Spec §6.1: an explicit period gives its delivered figures and the same open figures."""
    api_db([
        order("on", "2018-08-02 10:00:00", delivered="2018-08-10 12:00:00"),
        order("late", "2018-08-03 10:00:00", delivered="2018-08-25 12:00:00"),
        open_order("overdue", 10),
    ])

    body = client.get(URL, params={"start": "2018-08-01", "end": "2018-08-28"}).json()

    assert body["period"] == {"start": "2018-08-01", "end": "2018-08-28", "days": 28}
    assert body["is_default_period"] is False
    assert body["delivered"] == {"on_time": 1, "late": 1, "on_time_rate": 50.0}
    assert body["open"]["overdue"] == 1


def test_api_start_after_end_is_rejected(client, api_db):
    """Spec §8: start after end → 422 PERIOD_START_AFTER_END in the project's error shape."""
    api_db([])

    response = client.get(URL, params={"start": "2018-08-28", "end": "2018-08-01"})

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "PERIOD_START_AFTER_END"


@pytest.mark.parametrize("params", [{"start": "2018-08-01"}, {"end": "2018-08-28"}])
def test_api_period_incomplete_is_rejected(client, api_db, params):
    """Spec §8: only one date → 422 PERIOD_INCOMPLETE."""
    api_db([])

    response = client.get(URL, params=params)

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "PERIOD_INCOMPLETE"


@pytest.mark.parametrize("params", [{"start": "yesterday", "end": "2018-08-28"}, {"start": "2018-02-30", "end": "2018-03-01"}])
def test_api_invalid_date_is_rejected(client, api_db, params):
    """Spec §8 INVALID_DATE: FastAPI's standard 422 validation body."""
    api_db([])

    response = client.get(URL, params=params)

    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)


def test_api_unavailable_when_database_missing(client, tmp_path, monkeypatch):
    """AC-29 / spec §8: no database file → 503 from get_db, its string detail unchanged."""
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "missing.db"))

    response = client.get(URL)

    assert response.status_code == 503
    assert "data:import" in response.json()["detail"]


def test_api_unavailable_when_table_missing(client, api_db):
    """AC-29 / spec §8: the orders table is not loaded → 503 ORDER_DATA_UNAVAILABLE."""
    api_db(with_orders_table=False)

    for params in ({}, {"start": "2018-08-01", "end": "2018-08-28"}):
        response = client.get(URL, params=params)
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "ORDER_DATA_UNAVAILABLE"


def test_api_unavailable_when_no_orders(client, api_db):
    """AC-29 / spec §8: an empty orders table → 503 ORDER_DATA_UNAVAILABLE."""
    api_db([], anchor=False)

    response = client.get(URL)

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "ORDER_DATA_UNAVAILABLE"
