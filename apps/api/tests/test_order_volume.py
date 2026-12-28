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


# --- Counting (spec §7 steps 4–5) ------------------------------------------------------

# Period used by the counting tests: 2018-08-02 to 2018-08-04 (3 days);
# its previous period is 2018-07-30 to 2018-08-01.
START, END = date(2018, 8, 2), date(2018, 8, 4)


def test_ac1_total_counts_orders_placed_in_period(make_db, open_db):
    """AC-1: the total counts every order placed in the period, whatever its status, and none outside it."""
    db = open_db(make_db([
        ("in-1", "2018-08-02 00:00:00", "delivered"),    # first second of the period
        ("in-2", "2018-08-03 12:00:00", "canceled"),     # cancelled orders count (intent Q3)
        ("in-3", "2018-08-04 08:00:00", "unavailable"),  # so do unavailable ones
        ("in-4", "2018-08-04 23:59:59", "shipped"),      # last second of the period
        ("out-after", "2018-08-05 00:00:00", "delivered"),
        ("out-before", "2018-08-01 23:59:59", "delivered"),
    ]))

    volume = service.order_volume(db, START, END)

    assert volume.total == 4


def test_ac2_change_percent_from_previous_period(make_db, open_db):
    """AC-2: change_percent is (total − previous) ÷ previous × 100, rounded to 2 decimals."""
    db = open_db(make_db([
        ("p1", "2018-07-30 10:00:00", "delivered"),
        ("p2", "2018-08-01 10:00:00", "delivered"),
        ("c1", "2018-08-02 10:00:00", "delivered"),
        ("c2", "2018-08-03 10:00:00", "delivered"),
        ("c3", "2018-08-03 11:00:00", "delivered"),
    ]))

    volume = service.order_volume(db, START, END)

    assert (volume.total, volume.previous_total, volume.change_percent) == (3, 2, 50.0)
    assert (volume.previous_period.start, volume.previous_period.end) == (date(2018, 7, 30), date(2018, 8, 1))


@pytest.mark.parametrize(
    ("total", "previous", "expected"),
    [(8, 527, -98.48), (3, 2, 50.0), (5, 5, 0.0), (0, 4, -100.0), (6493, 5720, 13.51)],
)
def test_ac2_change_percent_rounds_to_two_decimals(total, previous, expected):
    """AC-2: the formula and its rounding, including the default period on today's data (8 vs 527)."""
    assert service.change_percent(total, previous) == expected


def test_ac3_daily_has_one_entry_per_day_with_zeros(make_db, open_db):
    """AC-3: daily has one entry per day, in order, 0 on days without orders."""
    db = open_db(make_db([
        ("a", "2018-08-02 10:00:00", "delivered"),
        ("b", "2018-08-04 10:00:00", "delivered"),
        ("c", "2018-08-04 11:00:00", "delivered"),
    ]))

    volume = service.order_volume(db, START, END)

    assert [(d.date, d.orders) for d in volume.daily] == [
        (date(2018, 8, 2), 1), (date(2018, 8, 3), 0), (date(2018, 8, 4), 2),
    ]
    assert volume.period.days == len(volume.daily) == 3


def test_ac3_period_without_any_orders_is_all_zeros(make_db, open_db):
    """AC-3 / intent §9: a period with no orders is not an error; every day reads 0."""
    db = open_db(make_db([("x", "2018-10-17 10:00:00", "delivered")]))

    volume = service.order_volume(db, date(2030, 1, 1), date(2030, 1, 3))

    assert [d.orders for d in volume.daily] == [0, 0, 0]
    assert volume.total == 0


def test_ac4_daily_values_add_up_to_total(make_db, open_db):
    """AC-4: the daily values add up to the total."""
    db = open_db(make_db([
        ("a", "2018-08-02 10:00:00", "delivered"),
        ("b", "2018-08-04 10:00:00", "canceled"),
        ("c", "2018-08-04 11:00:00", "delivered"),
        ("d", "2018-08-03 09:00:00", "invoiced"),
    ]))

    volume = service.order_volume(db, START, END)

    assert sum(d.orders for d in volume.daily) == volume.total == 4


def test_ac5_order_with_several_items_counts_once(make_db, open_db):
    """AC-5: an order with several items adds 1 to the total and to its day; one with no items still counts."""
    db = open_db(make_db(
        orders=[("many", "2018-08-03 10:00:00", "delivered"), ("none", "2018-08-03 11:00:00", "unavailable")],
        items=[("many", 1), ("many", 2), ("many", 3), ("many", 4)],
    ))

    volume = service.order_volume(db, START, END)

    assert volume.total == 2
    assert [d.orders for d in volume.daily] == [0, 2, 0]


def test_ac6_no_previous_orders_gives_null_change(make_db, open_db):
    """AC-6: change_percent is null when the previous period has no orders."""
    db = open_db(make_db([("first", "2018-08-02 10:00:00", "delivered")]))

    volume = service.order_volume(db, START, END)

    assert (volume.total, volume.previous_total, volume.change_percent) == (1, 0, None)


def test_ac6_no_orders_in_either_period_gives_null_change():
    """AC-6: nothing in the previous period means no percentage, even when the period is empty too."""
    assert service.change_percent(0, 0) is None


@pytest.mark.parametrize(
    ("start", "end"),
    [(date(1, 1, 1), date(1, 1, 3)), (date(9999, 12, 29), date(9999, 12, 31))],
)
def test_period_at_calendar_edges_gives_zeros(make_db, open_db, start, end):
    """Plan §18 row 1: periods at the edge of the calendar give zeros instead of failing."""
    db = open_db(make_db([("x", "2018-10-17 10:00:00", "delivered")]))

    volume = service.order_volume(db, start, end)

    assert (volume.total, volume.previous_total, volume.change_percent) == (0, 0, None)
    assert len(volume.daily) == 3
    assert volume.previous_period.start >= date.min
