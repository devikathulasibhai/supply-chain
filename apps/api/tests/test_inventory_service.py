"""The inventory sample service: recorded stock on the last day on or before the data date."""

from datetime import date, timedelta

import pytest

from app.db.session import connect_readonly
from app.modules.inventory import service
from tests.chat_helpers import build_db

LAST = date(2026, 1, 1)


def rows(days=30, after_data_date=False):
    """S001 and S002 with P0001; S001 with P0002 too. P0001 at S001 sells 10 a day."""
    found = []
    for k in range(days):
        day = (LAST - timedelta(days=k)).isoformat()
        found += [
            (day, "S001", "P0001", "Toys", "North", 200 + k, 10, 5, 9.0),
            (day, "S002", "P0001", "Toys", "South", 300, 0, 0, 1.0),  # sells nothing
            (day, "S001", "P0002", "Groceries", "East", 50, 25, 30, 20.0),
        ]
    if after_data_date:
        found.append(("2026-07-05", "S001", "P0001", "Toys", "North", 999, 1, 1, 1.0))
    return found


@pytest.fixture
def db(tmp_path):
    conn = connect_readonly(build_db(tmp_path / "olist.db", inventory=rows()))
    yield conn
    conn.close()


def test_the_sample_reports_its_days_stores_and_products(db):
    found = service.sample(db)
    assert found.first_date == LAST - timedelta(days=29) and found.last_date == LAST
    assert found.stores == ["S001", "S002"] and found.products == ["P0001", "P0002"]


def test_stock_is_read_on_the_last_recorded_day_with_its_recent_average_sales(db):
    found, stock = service.stock_levels(db, product_id="P0001")
    assert [(r.store_id, r.inventory_level) for r in stock] == [("S001", 200), ("S002", 300)]
    s001 = stock[0]
    assert s001.units_sold == 10 and s001.units_ordered == 5
    assert s001.average_daily_sold == 10.0 and s001.recent_days == service.RECENT_DAYS
    assert s001.days_of_cover == 20.0
    assert stock[1].days_of_cover is None  # nothing sold: no cover can be worked out


def test_one_store(db):
    _, stock = service.stock_levels(db, store_id="S001")
    assert [r.product_id for r in stock] == ["P0001", "P0002"]


def test_an_unknown_product_or_store_is_not_found(db):
    with pytest.raises(service.InventoryNotFound):
        service.stock_levels(db, product_id="P9999")
    with pytest.raises(service.InventoryNotFound):
        service.stock_levels(db, store_id="S999")


def test_rows_after_the_data_date_are_never_used(tmp_path):
    conn = connect_readonly(build_db(tmp_path / "olist.db", inventory=rows(after_data_date=True)))
    found, stock = service.stock_levels(conn, product_id="P0001", store_id="S001")
    assert found.last_date == LAST and stock[0].inventory_level == 200
    conn.close()


def test_an_empty_sample_is_unavailable(tmp_path):
    conn = connect_readonly(build_db(tmp_path / "olist.db"))
    with pytest.raises(service.InventoryUnavailable):
        service.sample(conn)
    conn.close()


def test_a_missing_table_is_unavailable(tmp_path):
    import sqlite3
    path = tmp_path / "empty.db"
    sqlite3.connect(path).close()
    conn = connect_readonly(path)
    with pytest.raises(service.InventoryUnavailable):
        service.stock_levels(conn)
    conn.close()
