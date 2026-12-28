"""OV-01: order volumes (spec tasks/work/OV-01/spec.md §§6–8, plan §9)."""

import sqlite3
from datetime import date

import pytest

from app.db.olist import TABLES
from app.modules.orders import service

TABLE_DEFS = {table.name: table for table in TABLES}


def _create(conn: sqlite3.Connection, name: str) -> None:
    table = TABLE_DEFS[name]
    cols = ", ".join(f'"{col}" {kind}' for col, kind in table.columns)
    conn.execute(f'CREATE TABLE "{name}" ({cols})')


@pytest.fixture
def make_db(tmp_path):
    """Build a small Olist-shaped database and return its path.

    ``orders`` are (order_id, purchase timestamp, status); ``items`` are (order_id, item number).
    """

    def build(orders=(), items=(), with_orders_table=True):
        path = tmp_path / "olist.db"
        conn = sqlite3.connect(path)
        if with_orders_table:
            _create(conn, "olist_orders")
            conn.executemany(
                "INSERT INTO olist_orders (order_id, customer_id, order_status, order_purchase_timestamp)"
                " VALUES (?, ?, ?, ?)",
                [(oid, f"c-{oid}", status, ts) for oid, ts, status in orders],
            )
        _create(conn, "olist_order_items")
        conn.executemany(
            "INSERT INTO olist_order_items (order_id, order_item_id, product_id, seller_id)"
            " VALUES (?, ?, 'p1', 's1')",
            list(items),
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


# --- Period rules (spec §7 steps 1–3) ---------------------------------------------------


def test_s1_default_period_ends_on_latest_order(make_db, open_db):
    """S1: no period → the 28 days ending on the latest order date (intent Q1, Q4, Q5)."""
    db = open_db(make_db([("o1", "2018-10-17 17:30:18", "delivered"), ("o2", "2018-08-01 09:00:00", "delivered")]))

    latest = service.latest_order_date(db)
    periods = service.resolve_periods(None, None, latest)

    assert latest == date(2018, 10, 17)
    assert (periods.start, periods.end, periods.days) == (date(2018, 9, 20), date(2018, 10, 17), 28)
    assert periods.is_default is True


def test_previous_period_has_equal_length_and_ends_the_day_before():
    """AC-2 (period part): the previous period has as many days and ends the day before the start."""
    periods = service.resolve_periods(date(2018, 8, 1), date(2018, 8, 28), date(2018, 10, 17))

    assert (periods.start, periods.end, periods.days, periods.is_default) == (
        date(2018, 8, 1), date(2018, 8, 28), 28, False,
    )
    assert (periods.previous_start, periods.previous_end) == (date(2018, 7, 4), date(2018, 7, 31))


def test_period_of_a_single_day_is_allowed():
    """Intent Q12: any period of at least one whole day, start on or before end."""
    periods = service.resolve_periods(date(2017, 11, 24), date(2017, 11, 24), date(2018, 10, 17))

    assert periods.days == 1
    assert (periods.previous_start, periods.previous_end) == (date(2017, 11, 23), date(2017, 11, 23))


def test_period_outside_the_data_is_allowed():
    """Intent Q12: dates before or after the data are valid (they give zeros)."""
    periods = service.resolve_periods(date(2030, 1, 1), date(2030, 1, 7), date(2018, 10, 17))

    assert periods.days == 7


@pytest.mark.parametrize(("start", "end"), [(date(2018, 8, 1), None), (None, date(2018, 8, 28))])
def test_period_incomplete_is_rejected(start, end):
    """Spec §8 PERIOD_INCOMPLETE: start and end must be given together."""
    with pytest.raises(service.PeriodIncomplete) as exc:
        service.validate_period(start, end)
    assert exc.value.code == "PERIOD_INCOMPLETE"


def test_period_start_after_end_is_rejected_by_service():
    """BR2 (service part): a start after the end → PERIOD_START_AFTER_END with the intent §11 message."""
    with pytest.raises(service.PeriodStartAfterEnd) as exc:
        service.validate_period(date(2018, 8, 28), date(2018, 8, 1))
    assert exc.value.code == "PERIOD_START_AFTER_END"
    assert exc.value.message == "The start date must be on or before the end date."


def test_period_validation_accepts_both_or_neither():
    service.validate_period(None, None)
    service.validate_period(date(2018, 8, 1), date(2018, 8, 1))


def test_unavailable_when_table_missing(make_db, open_db):
    """Spec §8 ORDER_DATA_UNAVAILABLE: the orders table is not loaded."""
    db = open_db(make_db(with_orders_table=False))

    with pytest.raises(service.OrderDataUnavailable) as exc:
        service.latest_order_date(db)
    assert exc.value.code == "ORDER_DATA_UNAVAILABLE"
    assert exc.value.message == "Order volumes are not available right now."


def test_unavailable_when_no_orders(make_db, open_db):
    """Spec §8 ORDER_DATA_UNAVAILABLE: the orders table holds no orders."""
    db = open_db(make_db(orders=[]))

    with pytest.raises(service.OrderDataUnavailable):
        service.latest_order_date(db)
