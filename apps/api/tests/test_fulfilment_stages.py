"""OV-02: fulfilment stages (spec tasks/work/OV-02/spec.md §§6–8, plan §9)."""

import sqlite3
from datetime import date

import pytest

from app.db.olist import TABLES
from app.modules.orders import service

TABLE_DEFS = {table.name: table for table in TABLES}
ORDER_COLUMNS = (
    "order_id", "customer_id", "order_status", "order_purchase_timestamp",
    "order_approved_at", "order_delivered_carrier_date", "order_delivered_customer_date",
)
STAGE_ORDER = ["awaiting_approval", "with_seller", "with_carrier", "delivered", "cancelled"]


def order(order_id, purchased, status="delivered", approved=None, carrier=None, delivered=None):
    """One olist_orders row; a date of None (or "") is not recorded."""
    return (order_id, f"c-{order_id}", status, purchased, approved, carrier, delivered)


@pytest.fixture
def make_db(tmp_path):
    """Build a small Olist-shaped database with every order date, and return its path."""

    def build(orders=(), with_orders_table=True):
        path = tmp_path / "olist.db"
        conn = sqlite3.connect(path)
        if with_orders_table:
            table = TABLE_DEFS["olist_orders"]
            cols = ", ".join(f'"{col}" {kind}' for col, kind in table.columns)
            conn.execute(f'CREATE TABLE "olist_orders" ({cols})')
            conn.executemany(
                f"INSERT INTO olist_orders ({', '.join(ORDER_COLUMNS)}) VALUES (?, ?, ?, ?, ?, ?, ?)",
                list(orders),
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


def counts(result) -> dict[str, int]:
    return {entry.stage: entry.orders for entry in result.stages}


AUG1, AUG28 = date(2018, 8, 1), date(2018, 8, 28)

# One order per stage, placed in August 2018, plus orders just outside the period.
ONE_PER_STAGE = [
    order("awaiting", "2018-08-01 00:00:00", "created"),
    order("seller", "2018-08-05 10:00:00", "processing", approved="2018-08-05 11:00:00"),
    order("carrier", "2018-08-10 10:00:00", "shipped", approved="2018-08-10 11:00:00", carrier="2018-08-12 09:00:00"),
    order("delivered", "2018-08-15 10:00:00", "delivered", approved="2018-08-15 11:00:00",
          carrier="2018-08-16 09:00:00", delivered="2018-08-20 15:00:00"),
    order("cancelled", "2018-08-28 23:59:59", "canceled", approved="2018-08-28 23:59:59"),
    order("before", "2018-07-31 23:59:59", "delivered", "2018-08-01 01:00:00", "2018-08-02 01:00:00", "2018-08-05 01:00:00"),
    order("after", "2018-08-29 00:00:00", "created"),
]


# --- service ---------------------------------------------------------------------------


def test_service_br6_stages_in_order(make_db, open_db):
    """BR6: exactly the five stage keys, in display order."""
    db = open_db(make_db(ONE_PER_STAGE))

    result = service.stage_counts(db, AUG1, AUG28)

    assert [entry.stage for entry in result.stages] == STAGE_ORDER
    assert service.STAGES == tuple(STAGE_ORDER)


def test_service_ac9_counts_orders_placed_in_period_by_stage(make_db, open_db):
    """AC-9: counts only the orders placed in the period, each in its stage."""
    db = open_db(make_db(ONE_PER_STAGE))

    result = service.stage_counts(db, AUG1, AUG28)

    assert counts(result) == {stage: 1 for stage in STAGE_ORDER}
    assert result.total == 5
    assert (result.period.start, result.period.end, result.period.days) == (AUG1, AUG28, 28)
    assert result.is_default_period is False


def test_service_intent_case_1(make_db, open_db):
    """Intent §13 case 1: one order in each stage, the cancelled one after approval; total 5."""
    db = open_db(make_db(ONE_PER_STAGE))

    assert sum(counts(service.stage_counts(db, AUG1, AUG28)).values()) == 5


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (None, None),  # the default period
        (AUG1, AUG28),
        (date(2018, 8, 15), date(2018, 8, 15)),  # a single day
        (date(2017, 1, 1), date(2017, 1, 31)),  # no orders at all
        (date(2016, 1, 1), date(2019, 12, 31)),  # all the data
    ],
)
def test_service_ac10_total_equals_order_volume_total(make_db, open_db, start, end):
    """AC-10: total = sum of the stages = the order-volume total, for the same period."""
    db = open_db(make_db(ONE_PER_STAGE))

    stages = service.stage_counts(db, start, end)
    volume = service.order_volume(db, start, end)

    assert stages.total == sum(entry.orders for entry in stages.stages)
    assert stages.total == volume.total
    assert stages.period == volume.period
    assert stages.is_default_period == volume.is_default_period
    assert stages.latest_order_date == volume.latest_order_date


def test_service_ac11_every_stage_returned_with_zero(make_db, open_db):
    """AC-11: all five stages are returned, with 0 where there are none."""
    db = open_db(make_db([order("d", "2018-08-02 10:00:00", "delivered", delivered="2018-08-09 10:00:00")]))

    result = service.stage_counts(db, AUG1, AUG28)

    assert counts(result) == {"awaiting_approval": 0, "with_seller": 0, "with_carrier": 0, "delivered": 1, "cancelled": 0}


def test_service_ac11_period_without_orders_is_all_zero(make_db, open_db):
    """AC-11: a period with no orders gives 0 in every stage, not an error."""
    db = open_db(make_db(ONE_PER_STAGE))

    result = service.stage_counts(db, date(2017, 1, 1), date(2017, 1, 31))

    assert counts(result) == {stage: 0 for stage in STAGE_ORDER}
    assert result.total == 0


def test_service_ac14_missing_later_date_stays_in_last_known_stage(make_db, open_db):
    """AC-14 (intent case 4): 'delivered' with a carrier date and no delivery date → with_carrier."""
    db = open_db(make_db([
        order("no-delivery-date", "2018-08-02 10:00:00", "delivered", approved="2018-08-02 11:00:00", carrier="2018-08-03 10:00:00"),
        order("approved-only", "2018-08-02 12:00:00", "delivered", approved="2018-08-02 13:00:00"),
    ]))

    result = counts(service.stage_counts(db, AUG1, AUG28))

    assert result["with_carrier"] == 1
    assert result["with_seller"] == 1
    assert result["delivered"] == 0


def test_service_ac18_canceled_and_unavailable_are_cancelled_whatever_dates(make_db, open_db):
    """AC-18: canceled or unavailable → cancelled, whatever dates are recorded."""
    db = open_db(make_db([
        order("canceled-delivered", "2018-08-02 10:00:00", "canceled",
              approved="2018-08-02 11:00:00", carrier="2018-08-03 10:00:00", delivered="2018-08-06 10:00:00"),
        order("canceled-no-dates", "2018-08-02 11:00:00", "canceled"),
        order("canceled-with-carrier", "2018-08-02 12:00:00", "canceled", approved="2018-08-02 13:00:00", carrier="2018-08-04 10:00:00"),
        order("unavailable-approved", "2018-08-02 13:00:00", "unavailable", approved="2018-08-02 14:00:00"),
    ]))

    result = counts(service.stage_counts(db, AUG1, AUG28))

    assert result == {"awaiting_approval": 0, "with_seller": 0, "with_carrier": 0, "delivered": 0, "cancelled": 4}


def test_service_intent_case_7(make_db, open_db):
    """Intent §13 case 7: canceled with a delivery date, unavailable with an approval date,
    delivered with a carrier date earlier than its approval date → Cancelled 2, Delivered 1."""
    db = open_db(make_db([
        order("c", "2018-08-02 10:00:00", "canceled", delivered="2018-08-09 10:00:00"),
        order("u", "2018-08-02 11:00:00", "unavailable", approved="2018-08-02 12:00:00"),
        order("d", "2018-08-02 12:00:00", "delivered",
              approved="2018-08-05 10:00:00", carrier="2018-08-03 10:00:00", delivered="2018-08-08 10:00:00"),
    ]))

    result = counts(service.stage_counts(db, AUG1, AUG28))

    assert result == {"awaiting_approval": 0, "with_seller": 0, "with_carrier": 0, "delivered": 1, "cancelled": 2}


@pytest.mark.parametrize(
    ("approved", "carrier", "delivered", "expected"),
    [
        (None, None, None, "awaiting_approval"),
        ("2018-08-02 11:00:00", None, None, "with_seller"),
        ("2018-08-02 11:00:00", "2018-08-03 10:00:00", None, "with_carrier"),
        ("2018-08-02 11:00:00", "2018-08-03 10:00:00", "2018-08-06 10:00:00", "delivered"),
        # Furthest stage recorded, whatever is missing before it or the order of the dates in time.
        (None, "2018-08-03 10:00:00", None, "with_carrier"),
        (None, None, "2018-08-06 10:00:00", "delivered"),
        ("2018-08-05 10:00:00", "2018-08-03 10:00:00", None, "with_carrier"),  # carrier before approval
        ("2018-08-02 11:00:00", "2018-08-07 10:00:00", "2018-08-06 10:00:00", "delivered"),  # delivered before carrier
        # An empty string is not a recorded date.
        ("", "", "", "awaiting_approval"),
        ("2018-08-02 11:00:00", "", "", "with_seller"),
    ],
)
def test_service_ac19_furthest_recorded_stage_decides(make_db, open_db, approved, carrier, delivered, expected):
    """AC-19: the furthest stage whose date is recorded decides (BR9)."""
    db = open_db(make_db([order("o", "2018-08-02 10:00:00", "delivered", approved, carrier, delivered)]))

    result = counts(service.stage_counts(db, AUG1, AUG28))

    assert result[expected] == 1
    assert sum(result.values()) == 1


@pytest.mark.parametrize(
    ("status", "delivered", "expected"),
    [
        ("shipped", None, "with_seller"),  # status says shipped, but only an approval date is recorded
        ("created", "2018-08-09 10:00:00", "delivered"),  # status says created, but it was delivered
        ("invoiced", None, "with_seller"),
        ("approved", None, "with_seller"),
    ],
)
def test_service_ac19_status_does_not_decide(make_db, open_db, status, delivered, expected):
    """AC-19: apart from canceled and unavailable, the status is ignored; the dates decide."""
    db = open_db(make_db([order("o", "2018-08-02 10:00:00", status, approved="2018-08-02 11:00:00", delivered=delivered)]))

    assert counts(service.stage_counts(db, AUG1, AUG28))[expected] == 1


def test_service_br10_stage_at_end_of_data(make_db, open_db):
    """BR10: an order placed in the period and delivered after its end counts as delivered."""
    db = open_db(make_db([
        order("late", "2018-08-27 10:00:00", "delivered",
              approved="2018-08-27 11:00:00", carrier="2018-09-03 10:00:00", delivered="2018-09-20 10:00:00"),
    ]))

    assert counts(service.stage_counts(db, AUG1, AUG28))["delivered"] == 1


def test_service_default_period_ends_on_latest_order(make_db, open_db):
    """Spec §7 step 2: no period → the 28 days ending on the latest order date."""
    db = open_db(make_db([order("last", "2018-10-17 17:30:18", "canceled"), order("old", "2018-08-01 10:00:00", "created")]))

    result = service.stage_counts(db, None, None)

    assert (result.period.start, result.period.end, result.period.days) == (date(2018, 9, 20), date(2018, 10, 17), 28)
    assert result.is_default_period is True
    assert result.latest_order_date == date(2018, 10, 17)
    assert counts(result) == {"awaiting_approval": 0, "with_seller": 0, "with_carrier": 0, "delivered": 0, "cancelled": 1}


@pytest.mark.parametrize(
    ("start", "end", "error"),
    [
        (AUG1, None, service.PeriodIncomplete),
        (None, AUG28, service.PeriodIncomplete),
        (AUG28, AUG1, service.PeriodStartAfterEnd),
    ],
)
def test_service_period_is_validated(make_db, open_db, start, end, error):
    """Spec §7 step 1: the OV-01 period rules apply unchanged."""
    db = open_db(make_db(ONE_PER_STAGE))

    with pytest.raises(error):
        service.stage_counts(db, start, end)


def test_service_unavailable_when_table_missing(make_db, open_db):
    """Spec §8 ORDER_DATA_UNAVAILABLE: the orders table is not loaded."""
    db = open_db(make_db(with_orders_table=False))

    with pytest.raises(service.OrderDataUnavailable):
        service.stage_counts(db, None, None)
    with pytest.raises(service.OrderDataUnavailable):
        service.stage_counts(db, AUG1, AUG28)


def test_service_unavailable_when_no_orders(make_db, open_db):
    """Spec §8 ORDER_DATA_UNAVAILABLE: the table holds no orders, so there is no default period."""
    db = open_db(make_db([]))

    with pytest.raises(service.OrderDataUnavailable):
        service.stage_counts(db, None, None)


# --- API -------------------------------------------------------------------------------

URL = "/api/orders/stages"


@pytest.fixture
def api_db(make_db, monkeypatch):
    """Point the app at a small database built by make_db."""

    def use(*args, **kwargs):
        path = make_db(*args, **kwargs)
        monkeypatch.setenv("DATABASE_PATH", str(path))
        return path

    return use


def test_api_default_period_matches_volume(client, api_db):
    """Spec §6.1: no period → 200 in the §6.1 shape, for the same period and total as /volume."""
    api_db(ONE_PER_STAGE + [order("last", "2018-10-17 17:30:18", "canceled")])

    response = client.get(URL)
    volume = client.get("/api/orders/volume").json()

    assert response.status_code == 200
    body = response.json()
    assert list(body) == ["period", "is_default_period", "latest_order_date", "total", "stages"]
    assert body["period"] == {"start": "2018-09-20", "end": "2018-10-17", "days": 28}
    assert body["is_default_period"] is True
    assert body["latest_order_date"] == "2018-10-17"
    assert body["stages"] == [
        {"stage": "awaiting_approval", "orders": 0},
        {"stage": "with_seller", "orders": 0},
        {"stage": "with_carrier", "orders": 0},
        {"stage": "delivered", "orders": 0},
        {"stage": "cancelled", "orders": 1},
    ]
    assert body["total"] == volume["total"] == 1
    assert body["period"] == volume["period"]


def test_api_explicit_period(client, api_db):
    """Spec §6.1: an explicit period → its counts, and the same total as /volume."""
    api_db(ONE_PER_STAGE)
    params = {"start": "2018-08-01", "end": "2018-08-28"}

    body = client.get(URL, params=params).json()

    assert body["period"] == {"start": "2018-08-01", "end": "2018-08-28", "days": 28}
    assert body["is_default_period"] is False
    assert [entry["orders"] for entry in body["stages"]] == [1, 1, 1, 1, 1]
    assert body["total"] == client.get("/api/orders/volume", params=params).json()["total"] == 5


def test_api_br4_unknown_query_parameters_do_not_filter(client, api_db):
    """BR4: there is no status filter in OV-02; a status parameter is ignored."""
    api_db(ONE_PER_STAGE)

    body = client.get(URL, params={"start": "2018-08-01", "end": "2018-08-28", "status": "delivered"}).json()

    assert [entry["stage"] for entry in body["stages"]] == STAGE_ORDER
    assert body["total"] == 5


def test_api_start_after_end_is_rejected(client, api_db):
    """Spec §8: start after end → 422 PERIOD_START_AFTER_END, as for /volume."""
    api_db(ONE_PER_STAGE)

    response = client.get(URL, params={"start": "2018-08-28", "end": "2018-08-01"})

    assert response.status_code == 422
    assert response.json() == {"detail": {
        "code": "PERIOD_START_AFTER_END",
        "message": "The start date must be on or before the end date.",
    }}


@pytest.mark.parametrize("params", [{"start": "2018-08-01"}, {"end": "2018-08-28"}])
def test_api_period_incomplete_is_rejected(client, api_db, params):
    """Spec §8: only one of start and end → 422 PERIOD_INCOMPLETE."""
    api_db(ONE_PER_STAGE)

    response = client.get(URL, params=params)

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "PERIOD_INCOMPLETE"


@pytest.mark.parametrize("params", [{"start": "2018-02-30", "end": "2018-03-01"}, {"start": "yesterday", "end": "2018-03-01"}])
def test_api_invalid_date_is_rejected(client, api_db, params):
    """Spec §8 INVALID_DATE: a badly formed date → FastAPI's standard 422 validation body."""
    api_db(ONE_PER_STAGE)

    response = client.get(URL, params=params)

    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)


def test_api_unavailable_when_database_missing(client, tmp_path, monkeypatch):
    """AC-16 / spec §8: no database file → 503 from get_db, its string detail unchanged."""
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "missing.db"))

    response = client.get(URL)

    assert response.status_code == 503
    assert "data:import" in response.json()["detail"]


def test_api_unavailable_when_table_missing(client, api_db):
    """AC-16 / spec §8: the orders table is not loaded → 503 ORDER_DATA_UNAVAILABLE."""
    api_db(with_orders_table=False)

    for params in ({}, {"start": "2018-08-01", "end": "2018-08-28"}):
        response = client.get(URL, params=params)
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "ORDER_DATA_UNAVAILABLE"


def test_api_unavailable_when_no_orders(client, api_db):
    """AC-16 / spec §8: the table holds no orders → 503 ORDER_DATA_UNAVAILABLE."""
    api_db([])

    response = client.get(URL)

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "ORDER_DATA_UNAVAILABLE"
