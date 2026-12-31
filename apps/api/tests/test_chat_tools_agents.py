"""The delivery-risk, demand and inventory tools: checked inputs, and the same numbers as the
existing services (on the real imported data, when it is there)."""

from datetime import date, timedelta

import pytest

from app.core.config import database_path
from app.db.session import connect_readonly
from app.modules.chat.figures import check_text
from app.modules.chat.tools import ToolDataError, ToolInputError
from app.modules.chat.tools_demand import DEMAND_TOOLS
from app.modules.chat.tools_inventory import INVENTORY_TOOLS
from app.modules.chat.tools_risk import RISK_TOOLS
from app.modules.demand import service as demand
from app.modules.inventory import service as inventory
from app.modules.outlook import service as outlook
from app.modules.risks import service as risks
from tests.chat_helpers import build_db
from tests.test_inventory_service import rows

ALL = {t.name: t for t in (*RISK_TOOLS, *DEMAND_TOOLS, *INVENTORY_TOOLS)}
real_data = pytest.mark.skipif(not database_path().is_file(), reason="data/olist.db is not built")


def values(found):
    return {f.key: f.value for f in found}


@pytest.fixture
def db(tmp_path):
    conn = connect_readonly(build_db(tmp_path / "olist.db", inventory=rows()))
    yield conn
    conn.close()


@pytest.fixture(scope="module")
def real():
    conn = connect_readonly(database_path())
    yield conn
    conn.close()


def test_every_tool_schema_is_strict_with_all_inputs_required():
    for tool in ALL.values():
        params = tool.schema()["function"]["parameters"]
        assert tool.schema()["function"]["strict"] is True
        assert params["additionalProperties"] is False
        assert params["required"] == list(params["properties"])


def test_estimates_and_the_sample_carry_their_notice_and_trends_do_not():
    for name in ("get_risk_summary", "list_at_risk_orders", "explain_order", "get_expected_demand",
                 "get_inventory_overview", "get_stock_level", "get_store_inventory"):
        assert ALL[name].notice
    for name in ("get_demand_trend", "get_category_demand", "get_demand_change"):
        assert ALL[name].notice == ""
    assert "forecast" in ALL["get_expected_demand"].notice


# --- input checks ----------------------------------------------------------------------------

LIST_DEFAULT = {"level": None, "risk": None, "customer_state": None, "seller_state": None, "category": None}


@pytest.mark.parametrize("name, args", [
    ("get_risk_summary", {"level": "High"}),
    ("list_at_risk_orders", {**LIST_DEFAULT, "level": "Urgent"}),
    ("list_at_risk_orders", {**LIST_DEFAULT, "risk": "RK99"}),
    ("list_at_risk_orders", {**LIST_DEFAULT, "customer_state": "Sao Paulo"}),
    ("list_at_risk_orders", {"level": None}),
    ("explain_order", {"order_id": "abc"}),
    ("explain_order", {"order_id": "' OR 1=1 --"}),
    ("get_category_demand", {"category": ""}),
    ("get_demand_change", {"by": "seller"}),
    ("get_stock_level", {"product_id": "toy", "store_id": None}),
    ("get_stock_level", {"product_id": "P0001", "store_id": None}),  # the old sample's form
    ("get_stock_level", {"product_id": "a1b2c3d4e5f60718293a4b5c6d7e8f90", "store_id": "store 1"}),
    ("get_store_inventory", {"store_id": "S01"}),
])
def test_bad_inputs_are_refused_before_any_data_is_read(db, name, args):
    with pytest.raises(ToolInputError):
        ALL[name].run(db, args)


def test_an_unknown_category_is_refused(db):
    with pytest.raises(ToolInputError):
        ALL["get_category_demand"].run(db, {"category": "spaceships"})


def test_an_unknown_product_or_seller_is_refused(db):
    with pytest.raises(ToolInputError):
        ALL["get_stock_level"].run(db, {"product_id": "ffffffffffffffffffffffffffff0000", "store_id": None})
    with pytest.raises(ToolInputError):
        ALL["get_store_inventory"].run(db, {"store_id": "eeeeeeeeeeeeeeeeeeeeeeeeeeee0000"})


def test_ids_are_accepted_in_upper_case(db):
    found = values(ALL["get_stock_level"].run(db, {"product_id": "A1B2C3D4E5F60718293A4B5C6D7E8F90", "store_id": "C3D4E5F60718293A4B5C6D7E8F90A1B2"}))
    assert found["product"] == "a1b2c3d4e5f60718293a4b5c6d7e8f90" and found["store_1_store"] == "c3d4e5f60718293a4b5c6d7e8f90a1b2"


# --- inventory tools (small sample) ----------------------------------------------------------

def test_stock_level_for_every_store_adds_up_and_cites_the_last_recorded_day(db):
    found = values(ALL["get_stock_level"].run(db, {"product_id": "a1b2c3d4e5f60718293a4b5c6d7e8f90", "store_id": None}))
    assert found["last_recorded"] == "2026-01-01"
    assert (found["store_1_store"], found["store_1_stock"]) == ("c3d4e5f60718293a4b5c6d7e8f90a1b2", 200)
    assert (found["store_2_store"], found["store_2_stock"]) == ("d4e5f60718293a4b5c6d7e8f90a1b2c3", 300)
    assert found["stock"] == 500
    assert found["store_1_days_of_cover"] == 20.0 and found["store_2_days_of_cover"] is None


def test_store_inventory_lists_the_fewest_days_of_cover_first(db):
    found = values(ALL["get_store_inventory"].run(db, {"store_id": "c3d4e5f60718293a4b5c6d7e8f90a1b2"}))
    assert found["stock"] == 250 and found["products"] == 2
    assert found["product_1_product"] == "b2c3d4e5f60718293a4b5c6d7e8f90a1"  # 50 units at 25 a day: 2 days
    assert found["product_2_product"] == "a1b2c3d4e5f60718293a4b5c6d7e8f90"


def test_the_overview_counts_sellers_and_products(db):
    found = {f.key: f for f in ALL["get_inventory_overview"].run(db, {})}
    assert (found["stores"].value, found["products"].value, found["stock"].value) == (2, 2, 550)
    assert "store_ids" not in found  # far too many sellers to list
    assert "simulated" in ALL["get_inventory_overview"].notice


def test_ids_a_tool_gave_may_be_written_as_they_are(db):
    by_key = {f.key: f for f in ALL["get_stock_level"].run(db, {"product_id": "a1b2c3d4e5f60718293a4b5c6d7e8f90", "store_id": None})}
    # IDs a tool gave may be written as they are; other digits may not.
    assert check_text("Seller c3d4e5f60718293a4b5c6d7e8f90a1b2 holds {stock} units.", by_key) is None
    assert check_text("Seller 9999aaaa9999aaaa9999aaaa9999aaaa holds {stock} units.", by_key) == "digit"


def test_an_empty_sample_is_a_data_error(tmp_path):
    conn = connect_readonly(build_db(tmp_path / "olist.db"))
    with pytest.raises(ToolDataError):
        ALL["get_inventory_overview"].run(conn, {})
    conn.close()


# --- the same numbers as the services, on the real data --------------------------------------

@real_data
def test_risk_summary_matches_the_service(real):
    found = values(ALL["get_risk_summary"].run(real, {}))
    summary = risks.risk_summary(real)
    assert found["at_risk"] == summary.at_risk_orders
    for row in summary.levels:
        assert found[f"level_{row.level}"] == row.orders
    for row in summary.risks:
        assert found[f"{row.rule}_orders"] == row.orders
    assert found["as_of"] == "2026-06-30"


@real_data
def test_listed_orders_match_the_at_risk_list_with_the_same_filters(real):
    args = {**LIST_DEFAULT, "level": "High", "customer_state": "sp"}
    found = values(ALL["list_at_risk_orders"].run(real, args))
    expected = risks.at_risk_orders(real, risks.Filters(level="High", customer_state="SP"))
    assert found["matching"] == expected.matching_orders
    assert found["order_1_id"] == expected.orders[0].order_id
    assert found["order_1_reason_1"] == expected.orders[0].reasons[0].text
    assert "order_6_id" not in found  # at most five listed


@real_data
def test_explain_order_gives_the_orders_reasons_as_written(real):
    first = risks.score_orders(real).at_risk[0].order
    found = values(ALL["explain_order"].run(real, {"order_id": first.order_id.upper()}))
    assert found["status"] == "at risk" and found["order_level"] == first.level
    assert [found[f"order_reason_{k}"] for k in range(1, len(first.reasons[:5]) + 1)] == \
           [r.text for r in first.reasons[:5]]
    missing = values(ALL["explain_order"].run(real, {"order_id": "0" * 32}))
    assert missing["status"] == "not an open order on the data date"


@real_data
def test_demand_trend_matches_the_service(real):
    found = values(ALL["get_demand_trend"].run(real, {}))
    trend = demand.demand_trend(real)
    assert (found["units"], found["previous_units"]) == (trend.total, trend.previous_total)
    assert found["increasing_count"] == len(trend.increasing)
    if trend.increasing:
        assert found["increasing_1_name"] == trend.increasing[0].category.name


@real_data
def test_category_demand_accepts_the_english_name_and_matches_the_service(real):
    found = values(ALL["get_category_demand"].run(real, {"category": "Bed Bath Table"}))
    expected = demand.category_demand(real, "bed_bath_table")
    assert found["category"] == "bed_bath_table"
    assert (found["units"], found["previous_units"]) == (expected.total, expected.previous_total)


@real_data
def test_the_forecast_gives_the_overview_section_numbers(real):
    """The same numbers as the overview's Expected demand section and its demand agent."""
    found = values(ALL["get_expected_demand"].run(real, {"category": "", "customer_state": ""}))
    section = outlook.category_forecast(real)
    assert found["units"] == section.expected == sum(r.expected for r in section.categories)
    assert found["last_28_units"] == section.units_ordered
    assert found["period_start"] == "2026-07-01" and found["period_end"] == "2026-07-28"
    first = section.categories[0]
    assert (found["category_1_name"], found["category_1_expected"], found["category_1_percent"],
            found["category_1_confidence"]) == (first.name, first.expected, first.percent, first.confidence)


@real_data
def test_the_forecast_takes_the_section_filters(real):
    found = values(ALL["get_expected_demand"].run(real, {"category": "Bed Bath Table", "customer_state": "rj"}))
    section = outlook.category_forecast(real, outlook.Scope(customer_state="RJ", category="bed_bath_table"))
    assert found["units"] == section.expected and found["customer_state"] == "RJ"
    assert found["category_1_name"] == "bed_bath_table"


def test_the_forecast_refuses_a_bad_state_or_category(db):
    with pytest.raises(ToolInputError):
        ALL["get_expected_demand"].run(db, {"category": "", "customer_state": "Sao Paulo"})
    with pytest.raises(ToolInputError):
        ALL["get_expected_demand"].run(db, {"category": "no such thing", "customer_state": ""})
    with pytest.raises(ToolInputError):
        ALL["get_expected_demand"].run(db, {})


@real_data
def test_demand_change_matches_the_breakdown(real):
    found = values(ALL["get_demand_change"].run(real, {"by": "customer_state"}))
    breakdown = outlook.change_breakdown(real, "customer_state")
    assert found["rise_1_name"] == breakdown.rises[0].name
    assert found["rise_1_change_units"] == breakdown.rises[0].change_units


@real_data
def test_stock_level_matches_the_inventory_service(real):
    product = inventory.sample(real).products[0]
    found = values(ALL["get_stock_level"].run(real, {"product_id": product, "store_id": None}))
    sample, stock = inventory.stock_levels(real, product_id=product)
    # The generated inventory runs past the data date; the last day used is the data date.
    assert found["last_recorded"] == sample.last_date.isoformat() == "2026-06-30"
    assert found["stock"] == sum(r.inventory_level for r in stock)
    assert found["store_1_stock"] == stock[0].inventory_level


@real_data
def test_resolve_category_key(real):
    # The stored names are English since the data was translated (CLAUDE.md, Data).
    assert demand.resolve_category_key(real, "bed_bath_table") == "bed_bath_table"
    assert demand.resolve_category_key(real, "BED_BATH_TABLE") == "bed_bath_table"
    assert demand.resolve_category_key(real, "Bed Bath Table") == "bed_bath_table"
    assert demand.resolve_category_key(real, "uncategorised") == demand.UNCATEGORISED_KEY
    with pytest.raises(demand.CategoryNotFound):
        demand.resolve_category_key(real, "spaceships")
