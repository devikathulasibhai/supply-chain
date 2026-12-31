"""The chatbot's figures and tools: numbers come from the existing services, inputs are checked."""

from datetime import date

import pytest

from app.core.config import database_path
from app.db.session import connect_readonly
from app.modules.chat import figures as fg
from app.modules.chat import tools
from app.modules.orders import service as orders
from app.modules.risks import service as risks
from tests.chat_helpers import build_db

ORDERS = (
    ("o1", "delivered", "2026-06-02", "2026-06-10", "2026-06-15"),  # on time
    ("o2", "delivered", "2026-06-05", "2026-06-25", "2026-06-20"),  # late
    ("o3", "shipped", "2026-06-10", None, "2026-06-20"),  # open, overdue on 30 June
    ("o4", "delivered", "2026-05-03", "2026-05-10", "2026-05-20"),
    ("o5", "canceled", "2026-06-12", None, "2026-06-30"),
    ("o6", "delivered", "2026-07-15", "2026-07-20", "2026-07-30"),  # after the data date
)
JUNE = {"start": "2026-06-01", "end": "2026-06-30"}


@pytest.fixture
def db(tmp_path):
    conn = connect_readonly(build_db(tmp_path / "olist.db", ORDERS))
    yield conn
    conn.close()


def values(found):
    return {f.key: f.value for f in found}


def tool(name):
    return next(t for t in tools.DELIVERY_TOOLS if t.name == name)


# --- figures ---------------------------------------------------------------------------------

def test_check_text_accepts_placeholders_and_rejects_digits_unknown_keys_and_nulls():
    figures = {"a.n": fg.count_figure("a.n", "N", 1200), "a.p": fg.percent_figure("a.p", "P", None)}
    assert fg.check_text("We had {a.n} orders.", figures) is None
    assert fg.check_text("We had {a.n} orders in 2026.", figures) == "digit"
    assert fg.check_text("We had {a.x} orders.", figures) == "unknown_key"
    assert fg.check_text("A share of {a.p}.", figures) == "unknown_key"  # null: never cited
    assert fg.check_text("{a.n}% of orders", figures) == "unit"  # a count is not a percentage


def test_fill_uses_the_display_text_and_drops_a_repeated_percent_sign():
    figures = {"n": fg.count_figure("n", "N", -1200), "p": fg.percent_figure("p", "P", 9.66)}
    assert fg.fill("{n} orders, {p}% and {p}", figures) == "\u22121,200 orders, 9.7% and 9.7%"


def test_compare_is_worked_out_by_the_server():
    first, second = fg.count_figure("a", "May", 6749), fg.count_figure("b", "June", 6096)
    found = {f.key: f for f in fg.compare(first, second)}
    assert found["change"].value == -653 and found["change"].display == "\u2212653"
    assert found["change_percent"].display == "\u22129.7%"
    rates = fg.compare(fg.percent_figure("a", "x", 93.4), fg.percent_figure("b", "y", 98.8))
    assert rates[-1].display == "5.4 percentage points"
    with pytest.raises(ValueError):
        fg.compare(first, fg.percent_figure("b", "y", 98.8))
    with pytest.raises(ValueError):
        fg.compare(fg.date_figure("a", "x", date(2026, 6, 1)), fg.date_figure("b", "y", date(2026, 6, 2)))


def test_compare_from_zero_has_no_percentage():
    found = fg.compare(fg.count_figure("a", "x", 0), fg.count_figure("b", "y", 5))
    assert found[-1].value is None


def test_prefixed_renames_every_placeholder():
    assert fg.prefixed("{a.b} and {c}", "delivery") == "{delivery.a.b} and {delivery.c}"


# --- tools match the services ----------------------------------------------------------------

def test_order_volume_matches_the_service(db):
    found = values(tool("get_order_volume").run(db, JUNE))
    expected = orders.order_volume(db, date(2026, 6, 1), date(2026, 6, 30))
    assert found["orders"] == expected.total == 4
    assert found["previous_orders"] == expected.previous_total == 1
    assert found["period_start"] == "2026-06-01" and found["period_end"] == "2026-06-30"
    assert found["change_percent"] == round(expected.change_percent, 1)


def test_fulfilment_stages_match_the_service(db):
    found = values(tool("get_fulfilment_stages").run(db, JUNE))
    expected = orders.stage_counts(db, date(2026, 6, 1), date(2026, 6, 30))
    assert found["orders"] == expected.total
    for row in expected.stages:
        assert found[row.stage] == row.orders
    assert found["delivered"] == 2 and found["with_seller"] == 1 and found["cancelled"] == 1
    assert found["status_as_of"] == expected.latest_order_date.isoformat() == "2026-07-15"


def test_delivery_performance_matches_the_service(db):
    found = values(tool("get_delivery_performance").run(db, JUNE))
    expected = orders.delivery_performance(db, date(2026, 6, 1), date(2026, 6, 30)).delivered
    assert (found["on_time"], found["late"]) == (expected.on_time, expected.late) == (1, 1)
    assert found["delivered"] == 2
    assert found["on_time_rate"] == 50.0


def test_overdue_orders_are_measured_on_the_data_date(db):
    found = values(tool("get_overdue_orders").run(db, {}))
    assert (found["overdue"], found["no_outcome"]) == risks.overdue_counts(db, risks.DATA_DATE) == (1, 0)
    assert found["as_of"] == "2026-06-30"


@pytest.mark.parametrize("args", [
    {"start": "2026-06-01"},  # missing end
    {"start": "2026-06-01", "end": "2026-06-30", "seller": "x"},  # an extra input
    {"start": "01/06/2026", "end": "2026-06-30"},  # not ISO
    {"start": "2026-06-01", "end": "2026-07-31"},  # after the data date
    {"start": "2023-12-31", "end": "2026-06-30"},  # before the earliest date
    {"start": "2026-06-30", "end": "2026-06-01"},  # start after end
    ["2026-06-01", "2026-06-30"],  # not an object
])
def test_bad_period_inputs_are_refused(db, args):
    with pytest.raises(tools.ToolInputError):
        tool("get_order_volume").run(db, args)


def test_the_overdue_tool_takes_no_input(db):
    with pytest.raises(tools.ToolInputError):
        tool("get_overdue_orders").run(db, {"start": "2026-06-01"})


def test_a_missing_table_is_a_data_error(tmp_path):
    import sqlite3
    path = tmp_path / "empty.db"
    sqlite3.connect(path).close()
    conn = connect_readonly(path)
    with pytest.raises(tools.ToolDataError):
        tool("get_order_volume").run(conn, JUNE)
    with pytest.raises(tools.ToolDataError):
        tool("get_overdue_orders").run(conn, {})
    conn.close()


def test_every_tool_schema_is_strict_with_all_inputs_required():
    for t in tools.DELIVERY_TOOLS:
        params = t.schema()["function"]["parameters"]
        assert t.schema()["function"]["strict"] is True
        assert params["additionalProperties"] is False
        assert params["required"] == list(params["properties"])


# --- on the real imported data, when it is there ---------------------------------------------

@pytest.mark.skipif(not database_path().is_file(), reason="data/olist.db is not built")
def test_on_the_real_data_the_chatbot_numbers_equal_the_services():
    conn = connect_readonly(database_path())
    try:
        june = (date(2026, 6, 1), date(2026, 6, 30))
        volume = values(tool("get_order_volume").run(conn, JUNE))
        assert volume["orders"] == orders.order_volume(conn, *june).total
        performance = orders.delivery_performance(conn, *june).delivered
        delivered = values(tool("get_delivery_performance").run(conn, JUNE))
        assert delivered["delivered"] == performance.on_time + performance.late
        assert delivered["on_time_rate"] == round(performance.on_time_rate, 1)
        overdue = values(tool("get_overdue_orders").run(conn, {}))
        assert (overdue["overdue"], overdue["no_outcome"]) == risks.overdue_counts(conn)
    finally:
        conn.close()
