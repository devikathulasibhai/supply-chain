"""OV-07: demand trends (spec tasks/work/OV-07/spec.md §§6–8, plan §9)."""

import sqlite3
from datetime import date, timedelta
from itertools import count
from math import comb

import pytest
from fastapi.testclient import TestClient

from app.db.olist import TABLES
from app.main import app
from app.modules.demand import service
from app.modules.risks.service import DATA_DATE

TABLE_DEFS = {table.name: table for table in TABLES}
D = date(2026, 6, 30)


def _create(conn: sqlite3.Connection, name: str) -> None:
    table = TABLE_DEFS[name]
    cols = ", ".join(f'"{col}" {kind}' for col, kind in table.columns)
    conn.execute(f'CREATE TABLE "{name}" ({cols})')


class Data:
    """Rows for a small Olist-shaped database.

    ``sale(day, product, units)`` adds one order placed on ``day`` holding ``units`` items.
    """

    def __init__(self) -> None:
        self.orders: list[tuple[str, str, str]] = []
        self.items: list[tuple[str, int, str]] = []
        self.products: list[tuple[str, str | None]] = []
        self.translations: list[tuple[str, str]] = []
        self._ids = count(1)

    def product(self, product_id: str, category: str | None, english: str | None = None) -> "Data":
        self.products.append((product_id, category))
        if category is not None and english is not None:
            self.translations.append((category, english))
        return self

    def sale(self, day: date, product: str = "p1", units: int = 1, status: str = "delivered",
             time: str = "12:00:00") -> str:
        order_id = f"o{next(self._ids)}"
        self.orders.append((order_id, f"{day.isoformat()} {time}", status))
        self.items.extend((order_id, n, product) for n in range(1, units + 1))
        return order_id

    def spread(self, product: str, units: int, start: date, days: int) -> None:
        """``units`` one-unit orders, one per day in turn over ``days`` days from ``start``."""
        for n in range(units):
            self.sale(start + timedelta(days=n % days), product)


@pytest.fixture
def make_db(tmp_path):
    builds = count(1)

    def build(data: Data, skip: tuple[str, ...] = ()) -> object:
        path = tmp_path / f"olist-{next(builds)}.db"  # a test may build more than once
        conn = sqlite3.connect(path)
        for name in ("olist_orders", "olist_order_items", "olist_products",
                     "olist_product_category_name_translation"):
            if name not in skip:
                _create(conn, name)
        if "olist_orders" not in skip:
            conn.executemany(
                "INSERT INTO olist_orders (order_id, customer_id, order_status, order_purchase_timestamp)"
                " VALUES (?, ?, ?, ?)",
                [(oid, f"c-{oid}", status, ts) for oid, ts, status in data.orders],
            )
        if "olist_order_items" not in skip:
            conn.executemany(
                "INSERT INTO olist_order_items (order_id, order_item_id, product_id, seller_id)"
                " VALUES (?, ?, ?, 's1')",
                data.items,
            )
        if "olist_products" not in skip:
            conn.executemany(
                "INSERT INTO olist_products (product_id, product_category_name) VALUES (?, ?)",
                data.products,
            )
        if "olist_product_category_name_translation" not in skip:
            conn.executemany(
                "INSERT INTO olist_product_category_name_translation"
                " (product_category_name, product_category_name_english) VALUES (?, ?)",
                data.translations,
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
def client(make_db, monkeypatch):
    def build(data: Data, **kwargs) -> TestClient:
        monkeypatch.setenv("DATABASE_PATH", str(make_db(data, **kwargs)))
        return TestClient(app)

    return build


def trend(make_db, open_db, data: Data, start_from: date | None = None):
    return service.demand_trend(open_db(make_db(data)), start_from)


def base_data() -> Data:
    return Data().product("p1", "cama_mesa_banho", "bed_bath_table")


# --- T2: periods, daily series, totals (spec §7.1) --------------------------------------


def test_br98_d_is_ov04_data_date():
    assert DATA_DATE == D
    assert service.DATA_DATE is DATA_DATE


def test_ac104_default_chart_is_the_56_days_ending_on_d_zeros_filled(make_db, open_db):
    data = base_data()
    data.sale(D, units=3)
    data.sale(D - timedelta(days=55), units=2)  # first chart day
    data.sale(D - timedelta(days=56), units=9)  # the day before: never shown
    result = trend(make_db, open_db, data)

    assert result.data_date == D
    assert (result.chart.start, result.chart.end, result.chart.days) == (date(2026, 5, 6), D, 56)
    assert len(result.daily) == 56
    assert [d.date for d in result.daily] == [date(2026, 5, 6) + timedelta(days=n) for n in range(56)]
    assert result.daily[0].units == 2 and result.daily[-1].units == 3
    assert sum(d.units for d in result.daily) == 5
    assert sum(1 for d in result.daily if d.units == 0) == 54
    assert result.chart_follows_range is False


def test_ac105_each_item_counts_once_on_its_purchase_day_cancelled_included_itemless_orders_add_nothing(
    make_db, open_db
):
    data = base_data()
    data.sale(D, units=2, status="canceled")  # intent §13 case 3
    data.sale(D, units=1, status="unavailable")
    data.sale(D, units=1, status="delivered")
    data.orders.append(("no-items", f"{D.isoformat()} 09:00:00", "delivered"))  # an order with no items
    result = trend(make_db, open_db, data)

    assert result.daily[-1].units == 4
    assert result.total == 4


def test_ac106_totals_and_change_use_the_fixed_periods(make_db, open_db):
    data = base_data()
    data.sale(date(2026, 6, 3), units=10)  # first day of the last 28 days
    data.sale(D, units=8)
    data.sale(date(2026, 6, 2), units=6)  # last day of the 28 before
    data.sale(date(2026, 5, 6), units=9)  # first day of the 28 before
    result = trend(make_db, open_db, data)

    assert (result.period.start, result.period.end) == (date(2026, 6, 3), D)
    assert (result.previous_period.start, result.previous_period.end) == (date(2026, 5, 6), date(2026, 6, 2))
    assert (result.total, result.previous_total) == (18, 15)
    assert result.change_percent == pytest.approx(20.0)


def test_ac106_change_is_none_when_the_28_days_before_hold_no_units(make_db, open_db):
    data = base_data()
    data.sale(D, units=5)
    result = trend(make_db, open_db, data)
    assert (result.total, result.previous_total, result.change_percent) == (5, 0, None)


def test_ac111_from_before_the_56_days_moves_only_the_chart_start(make_db, open_db):
    data = base_data()
    data.sale(date(2026, 1, 1), units=7)
    data.sale(D, units=4)
    default = trend(make_db, open_db, data)
    early = trend(make_db, open_db, data, date(2026, 1, 1))

    assert (early.chart.start, early.chart.end) == (date(2026, 1, 1), D)
    assert early.chart.days == (D - date(2026, 1, 1)).days + 1 == 181
    assert early.daily[0].units == 7
    assert early.chart_follows_range is True
    for field in ("total", "previous_total", "change_percent", "period", "previous_period",
                  "increasing", "decreasing"):
        assert getattr(early, field) == getattr(default, field)


def test_ac111_from_after_the_56_day_start_leaves_56_days(make_db, open_db):
    data = base_data()
    data.sale(D, units=1)
    for start_from in (date(2026, 9, 20), date(2026, 6, 1), date(2026, 5, 6)):
        result = trend(make_db, open_db, data, start_from)
        assert (result.chart.start, result.chart.days, result.chart_follows_range) == (
            date(2026, 5, 6), 56, False,
        )


# --- The chart never starts before the first recorded order day (intent BR104 v0.4) -----


def test_ac111_from_before_the_first_recorded_order_day_starts_the_chart_on_that_day(make_db, open_db):
    first = date(2026, 1, 1)
    data = base_data()
    data.sale(first, units=7, status="canceled")  # any status counts as a recorded order
    data.sale(D, units=4)
    default = trend(make_db, open_db, data)
    for start_from in (date(2025, 6, 1), date(1, 1, 1)):
        result = trend(make_db, open_db, data, start_from)
        assert (result.chart.start, result.chart.end) == (first, D)
        assert result.chart.days == len(result.daily) == 181
        assert result.daily[0].units == 7
        assert (result.chart_follows_range, result.chart_start_limited) == (True, True)
        for field in ("total", "previous_total", "change_percent", "increasing", "decreasing"):
            assert getattr(result, field) == getattr(default, field)


def test_ac111_from_on_or_after_the_first_recorded_order_day_is_not_limited(make_db, open_db):
    first = date(2026, 1, 1)
    data = base_data()
    data.sale(first, units=1)
    data.sale(D, units=1)
    for start_from in (first, first + timedelta(days=1)):
        result = trend(make_db, open_db, data, start_from)
        assert result.chart.start == start_from
        assert (result.chart_follows_range, result.chart_start_limited) == (True, False)
    assert trend(make_db, open_db, data).chart_start_limited is False


def test_oq11_first_order_inside_the_56_days_keeps_56_days_without_the_limit_flag(make_db, open_db):
    data = base_data()
    data.sale(D, units=3)  # the only order is on D, inside the 56 days (spec §13 OQ-12)
    for start_from in (None, date(2026, 1, 1), date(1, 1, 1)):
        result = trend(make_db, open_db, data, start_from)
        assert (result.chart.start, result.chart.days) == (date(2026, 5, 6), 56)
        assert (result.chart_follows_range, result.chart_start_limited) == (False, False)


def test_oq11_first_order_on_the_56th_day_is_limited_there(make_db, open_db):
    base_start = date(2026, 5, 6)
    data = base_data()
    data.sale(base_start, units=1)
    result = trend(make_db, open_db, data, date(2026, 1, 1))
    assert (result.chart.start, result.chart.days) == (base_start, 56)
    assert (result.chart_follows_range, result.chart_start_limited) == (False, True)


def test_oq11_no_orders_keeps_the_56_days(make_db, open_db):
    result = trend(make_db, open_db, base_data(), date(1, 1, 1))
    assert (result.chart.start, result.chart.days, result.total) == (date(2026, 5, 6), 56, 0)
    assert (result.chart_follows_range, result.chart_start_limited) == (False, False)


def test_oq11_orders_after_d_do_not_move_the_first_recorded_order_day_later(make_db, open_db):
    data = base_data()
    data.sale(date(2025, 3, 1), units=1)
    data.sale(date(2026, 10, 11), units=5)  # like the demo orders
    result = trend(make_db, open_db, data, date(1, 1, 1))
    assert (result.chart.start, result.chart_start_limited) == (date(2025, 3, 1), True)


def test_ac113_sales_after_d_change_nothing(make_db, open_db):
    data = base_data()
    data.sale(D, units=1, time="23:59:59")  # the last second of D still counts
    before = trend(make_db, open_db, data)
    data.sale(D + timedelta(days=1), units=5, time="00:00:00")
    data.sale(date(2026, 10, 11), units=20, status="processing")  # like the demo orders
    after = trend(make_db, open_db, data)

    assert before.total == after.total == 1
    assert before.daily == after.daily
    assert after.chart.end == D


def test_br109_retail_store_data_is_never_read(make_db, open_db):
    # The database has no retail_store_inventory table at all; the answer is still complete.
    data = base_data()
    data.sale(D, units=2)
    assert trend(make_db, open_db, data).total == 2


# --- T3: category labels (spec §7.2) ----------------------------------------------------

LAST = date(2026, 6, 3)
BEFORE = date(2026, 5, 6)


def categories(data: Data, spec: dict[str, tuple[int, int]], english: bool = True) -> Data:
    """Add one product per category with ``(previous units, last units)``."""
    for name, (previous, last) in spec.items():
        product = f"p-{name}"
        data.product(product, name, f"{name}_en" if english else None)
        data.spread(product, previous, BEFORE, 28)
        data.spread(product, last, LAST, 28)
    return data


def p_value(a: int, b: int) -> float:
    n = a + b
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(a, b) + 1)) / 2**n)


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        (20, 7, "increasing"),  # n = 27: p ≈ 0.019 (plan T3 detail)
        (19, 8, None),  # n = 27: p ≈ 0.052
        (7, 20, "decreasing"),
        (15, 4, None),  # n = 19: under 20 units, however large the change
        (15, 5, "increasing"),  # n = 20: p ≈ 0.041
        (20, 0, "increasing"),  # new in this period
        (0, 20, "decreasing"),
        (10, 10, None),
        (9, 3, None),  # intent §13 case 2: +200% on 12 units
    ],
)
def test_ac108_label_needs_20_units_15_percent_and_under_1_in_20_chance(a, b, expected):
    assert service.label_for(a, b) == expected


def test_ac108_the_chance_test_matches_the_exact_binomial_p_value():
    for n in range(20, 60):
        for a in range(n + 1):
            assert service.is_unlikely_chance(a, n - a) == (a != n - a and p_value(a, n - a) < 0.05)


def test_ac108_a_change_just_under_15_percent_is_never_labelled():
    # 1,000 → 1,149 (+14.9%) is far beyond chance, but too small a change.
    assert service.is_unlikely_chance(1_149, 1_000)
    assert service.label_for(1_149, 1_000) is None
    assert service.label_for(1_150, 1_000) == "increasing"  # exactly +15%
    assert service.label_for(850, 1_000) == "decreasing"  # exactly −15%
    assert service.label_for(851, 1_000) is None


def test_ac108_small_or_chance_categories_are_not_listed(make_db, open_db):
    data = categories(base_data(), {"tiny": (3, 9), "steady": (100, 110), "real": (40, 80)})
    result = trend(make_db, open_db, data)
    assert [t.category.key for t in result.increasing] == ["real"]
    assert result.decreasing == []


def test_ac107_at_most_five_per_direction_sorted_by_change_in_units_then_name(make_db, open_db):
    data = categories(
        base_data(),
        {
            "a_up": (20, 60),  # +40
            "b_up": (20, 70),  # +50
            "c_up": (20, 60),  # +40, after a_up by name
            "d_up": (10, 40),  # +30
            "e_up": (10, 35),  # +25
            "f_up": (10, 30),  # +20: sixth, dropped
            "g_down": (60, 20),  # −40
            "h_down": (90, 20),  # −70
        },
    )
    result = trend(make_db, open_db, data)

    assert [t.category.key for t in result.increasing] == ["b_up", "a_up", "c_up", "d_up", "e_up"]
    assert [t.category.key for t in result.decreasing] == ["h_down", "g_down"]
    first = result.increasing[0]
    assert (first.units, first.previous_units, first.change_units, first.label) == (70, 20, 50, "increasing")
    assert first.change_percent == pytest.approx(250.0)
    assert first.category.name == "b_up_en"
    assert result.label_rule.model_dump() == {"min_units": 20, "min_change_percent": 15, "max_chance": 0.05}


def test_ac107_category_lists_ignore_the_date_range_and_sales_after_d(make_db, open_db):
    data = categories(base_data(), {"up": (20, 60)})
    data.spread("p-up", 500, D + timedelta(days=1), 10)
    default = trend(make_db, open_db, data)
    early = trend(make_db, open_db, data, date(2025, 1, 1))
    assert [(t.units, t.previous_units) for t in default.increasing] == [(60, 20)]
    assert early.increasing == default.increasing


def test_br105_uncategorised_and_untranslated_names(make_db, open_db):
    data = base_data()
    data.product("p-none", None)
    data.spread("p-none", 40, LAST, 28)
    data.product("p-pc", "pc_gamer")  # no English name
    data.spread("p-pc", 30, LAST, 28)
    result = trend(make_db, open_db, data)

    refs = {t.category.key: t.category.name for t in result.increasing}
    assert refs == {"uncategorised": "Uncategorised", "pc_gamer": "pc_gamer"}
    assert all(t.change_percent is None for t in result.increasing)  # "New in this period"


def test_spec_7_2_an_item_without_a_product_row_counts_in_the_total_but_in_no_category(make_db, open_db):
    data = base_data()
    data.sale(D, product="missing", units=30)
    result = trend(make_db, open_db, data)
    assert result.total == 30
    assert result.increasing == []


# --- T4: category page (spec §7.3) ------------------------------------------------------


def test_ac109_category_endpoint_gives_that_categorys_56_days_totals_and_change(make_db, open_db):
    data = categories(base_data(), {"health_beauty": (20, 30), "toys": (50, 5)})
    data.sale(D, product="p1", units=99)
    result = service.category_demand(open_db(make_db(data)), "health_beauty")

    assert result.category.model_dump() == {"key": "health_beauty", "name": "health_beauty_en"}
    assert (result.chart.start, result.chart.end, result.chart.days) == (BEFORE, D, 56)
    assert len(result.daily) == 56
    assert (result.total, result.previous_total) == (30, 20)
    assert result.change_percent == pytest.approx(50.0)
    assert sum(d.units for d in result.daily) == 50


def test_br105_uncategorised_page_counts_products_with_no_category(make_db, open_db):
    data = base_data()
    data.product("p-none", None)
    data.sale(D, product="p-none", units=3)
    data.sale(D, product="p1", units=7)
    result = service.category_demand(open_db(make_db(data)), "uncategorised")
    assert (result.category.name, result.total) == ("Uncategorised", 3)


def test_ac109_a_category_with_no_recent_units_shows_zeros(make_db, open_db):
    data = base_data()
    result = service.category_demand(open_db(make_db(data)), "cama_mesa_banho")
    assert (result.total, result.previous_total, result.change_percent) == (0, 0, None)
    assert len(result.daily) == 56


@pytest.mark.parametrize("key", ["no_such_category", "uncategorised", "CAMA_MESA_BANHO", "' OR 1=1 --"])
def test_ac111_unknown_category_raises_category_not_found(make_db, open_db, key):
    data = base_data()  # every product has a category, so "uncategorised" is unknown too
    with pytest.raises(service.CategoryNotFound):
        service.category_demand(open_db(make_db(data)), key)


# --- T5: HTTP contract (spec §6.1, §8) --------------------------------------------------


def test_ac104_get_trend_returns_the_spec_fields(client):
    data = base_data()
    data.sale(D, units=2)
    response = client(data).get("/api/demand/trend")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {
        "data_date", "period", "previous_period", "chart", "chart_follows_range", "chart_start_limited", "total",
        "previous_total", "change_percent", "daily", "increasing", "decreasing", "label_rule",
    }
    assert body["data_date"] == "2026-06-30"
    assert body["chart"] == {"start": "2026-05-06", "end": "2026-06-30", "days": 56}
    assert body["daily"][-1] == {"date": "2026-06-30", "units": 2}


def test_ac111_from_query_parameter_moves_the_chart(client):
    data = base_data()
    data.sale(date(2026, 1, 1), units=1)  # the first recorded order (plan §18 #4)
    data.sale(D, units=2)
    body = client(data).get("/api/demand/trend", params={"from": "2026-01-01"}).json()
    assert body["chart"]["start"] == "2026-01-01"
    assert body["chart_follows_range"] is True
    assert body["total"] == 2


def test_ac111_get_very_early_from_answers_with_the_first_recorded_order_day(client):
    data = base_data()
    data.sale(date(2024, 9, 4), units=1)
    data.sale(D, units=2)
    response = client(data).get("/api/demand/trend", params={"from": "0001-01-01"})
    assert response.status_code == 200
    body = response.json()
    assert body["chart"] == {"start": "2024-09-04", "end": "2026-06-30", "days": 665}
    assert len(body["daily"]) == 665
    assert (body["chart_follows_range"], body["chart_start_limited"]) == (True, True)
    assert body["total"] == 2


@pytest.mark.parametrize("timestamp", ["09/04/2024 21:15:19", " 2024-09-04 21:15:19", "2026-06-3x 10:00:00"])
def test_ac112_malformed_purchase_timestamp_answers_503_not_500(client, timestamp):
    data = base_data()
    data.sale(D, units=2)
    data.orders.append(("bad", timestamp, "delivered"))
    data.items.append(("bad", 1, "p1"))
    api = client(data)
    trend_response = api.get("/api/demand/trend")
    assert trend_response.status_code == 503
    assert trend_response.json() == {"detail": {"code": "DEMAND_DATA_UNAVAILABLE",
                                                "message": "Demand trends are not available right now."}}


def test_ac111_get_unknown_category_answers_422_category_not_found(client):
    response = client(base_data()).get("/api/demand/categories/no_such_category")
    assert response.status_code == 422
    assert response.json() == {
        "detail": {"code": "CATEGORY_NOT_FOUND", "message": "This category was not found."}
    }


def test_ac109_get_category_page(client):
    data = base_data()
    data.sale(D, units=4)
    response = client(data).get("/api/demand/categories/cama_mesa_banho")
    assert response.status_code == 200
    body = response.json()
    assert body["category"] == {"key": "cama_mesa_banho", "name": "bed_bath_table"}
    assert body["total"] == 4
    assert "increasing" not in body


@pytest.mark.parametrize(
    ("path", "message"),
    [
        ("/api/demand/trend", "Demand trends are not available right now."),
        ("/api/demand/categories/cama_mesa_banho", "Demand for this category is not available right now."),
    ],
)
@pytest.mark.parametrize("skip", [("olist_order_items",), ("olist_orders",), ("olist_products",)])
def test_ac112_missing_tables_answer_503_demand_data_unavailable(client, path, message, skip):
    response = client(base_data(), skip=skip).get(path)
    assert response.status_code == 503
    assert response.json() == {"detail": {"code": "DEMAND_DATA_UNAVAILABLE", "message": message}}


def test_ac112_a_missing_database_file_answers_503(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "absent.db"))
    assert TestClient(app).get("/api/demand/trend").status_code == 503


def test_spec_9_the_trend_returns_aggregates_only(client):
    data = categories(base_data(), {"up": (20, 60)})
    response = client(data).get("/api/demand/trend")
    body = response.json()
    assert set(body["increasing"][0]) == {
        "category", "units", "previous_units", "change_units", "change_percent", "label",
    }
    # No order, product, seller or customer ID appears anywhere in the answer.
    for identifier in ('"o1"', "p-up", "s1", "c-o1"):
        assert identifier not in response.text
