"""The one-off date shift of the Olist CSVs (app.db.date_shift)."""

import json
from datetime import datetime, timezone

import pytest

from app.db import date_shift as ds

NOW = datetime(2026, 12, 30, 12, 0, 0, tzinfo=timezone.utc)

ORDERS = (
    '"order_id","customer_id","order_status","order_purchase_timestamp","order_approved_at",'
    '"order_delivered_carrier_date","order_delivered_customer_date","order_estimated_delivery_date"\n'
    'o1,"c1",delivered,2017-10-02 10:56:33,2017-10-02 11:07:15,2017-10-04 19:55:00,2017-10-10 21:25:13,2017-10-18 00:00:00\n'
    '"o2",c2,canceled,2018-10-17 17:30:18,,,,"2018-11-12 00:00:00"\n'
)
ITEMS = (
    '"order_id","order_item_id","product_id","seller_id","shipping_limit_date","price","freight_value"\n'
    '"o1",1,p1,"s1",2017-10-06 11:07:15,58.90,13.29\n'
    'o2,1,"p2",s2,2020-02-29 22:35:08,2018.00,2017.50\n'
)
REVIEWS = (
    '"review_id","order_id","review_score","review_comment_title","review_comment_message",'
    '"review_creation_date","review_answer_timestamp"\r\n'
    '"r1","o1",4,,"Chegou em 2017-10-09, ""ótimo""\r\nrecomendo, 2018",2017-10-11 00:00:00,2017-10-12 03:43:48\r\n'
)
INVENTORY = "Date,Store ID,Product ID,Units Sold\n2022-01-01,S001,P0001,2022\n2023-02-28,S001,P0001,7\n2024-01-01,S001,P0001,9\n"
INVENTORY_SHIFTED = "Date,Store ID,Product ID,Units Sold\n2024-01-01,S001,P0001,2022\n2025-02-28,S001,P0001,7\n2026-01-01,S001,P0001,9\n"


@pytest.fixture
def raw(tmp_path):
    folder = tmp_path / "raw"
    folder.mkdir()
    for name, text in [("olist_orders_dataset.csv", ORDERS), ("olist_order_items_dataset.csv", ITEMS),
                       ("olist_order_reviews_dataset.csv", REVIEWS), ("retail_store_inventory.csv", INVENTORY)]:
        (folder / name).write_bytes(text.encode("utf-8"))
    return folder


def read(path):
    return path.read_bytes().decode("utf-8")


@pytest.mark.parametrize(("value", "expected"), [
    ("2016-09-04 21:15:19", "2024-09-04 21:15:19"),
    ("2018-11-12 00:00:00", "2026-11-12 00:00:00"),
    ("2017-12-31", "2025-12-31"),
    ("2016-02-29 10:00:00", "2024-02-29 10:00:00"),  # leap year to leap year
])
def test_shift_value_adds_eight_years_and_keeps_the_rest(value, expected):
    assert ds.shift_value(value, 8) == expected


def test_shift_value_turns_29_february_into_28_february_when_the_target_year_is_not_leap():
    assert ds.shift_value("2024-02-29", 2) == "2026-02-28"


def test_each_dataset_has_one_offset_that_ends_it_in_2026():
    offsets = {d.name: d.offset for d in ds.DATASETS}
    assert offsets == {"olist": 8, "retail_store_inventory": 2}


@pytest.mark.parametrize("value", ["2017-13-01 00:00:00", "2017-02-30", "not a date", "2017-01-01 25:00:00", "20170101"])
def test_shift_value_refuses_what_is_not_a_valid_date(value):
    with pytest.raises((ds.DateShiftError, ValueError)):
        ds.shift_value(value, 8)


def test_records_keeps_quoted_commas_newlines_and_doubled_quotes_in_one_field():
    text = 'a,"b,""c""\r\nd",e\r\n1,,3'
    spans = [[text[s:e] for s, e in record] for record in ds.records(text)]
    assert spans == [["a", '"b,""c""\r\nd"', "e"], ["1", "", "3"]]


def test_shift_changes_only_the_date_columns_and_keeps_every_other_byte(raw, tmp_path):
    result = ds.shift_dates(raw, tmp_path / "backups", now=NOW)

    assert result.status == "shifted"
    assert read(raw / "olist_orders_dataset.csv") == ORDERS.replace("2017-", "2025-").replace("2018-", "2026-")
    # The price 2018.00 and the 2020 outlier: only the date field moves (+8 years, 29 Feb kept).
    assert read(raw / "olist_order_items_dataset.csv") == ITEMS.replace("2017-10-06", "2025-10-06").replace(
        "2020-02-29", "2028-02-29")
    # A date inside a comment is text, not a date column; CRLF and quoting are kept.
    assert read(raw / "olist_order_reviews_dataset.csv") == REVIEWS.replace(
        "2017-10-11 00:00:00,2017-10-12", "2025-10-11 00:00:00,2025-10-12")
    # The inventory set moves by its own +2 years; a 2022 in a number column is not a date.
    assert read(raw / "retail_store_inventory.csv") == INVENTORY_SHIFTED
    assert result.datasets == {"olist": "shifted", "retail_store_inventory": "shifted"}
    assert result.rows == {"olist_orders_dataset.csv": 2, "olist_order_items_dataset.csv": 2,
                           "olist_order_reviews_dataset.csv": 1, "retail_store_inventory.csv": 3}
    approved = result.columns["olist_orders_dataset.csv"]["order_approved_at"]
    assert (approved.shifted, approved.empty) == (1, 1)
    assert not list(raw.glob("*.tmp"))


def test_shift_backs_up_every_csv_and_records_the_offset_first(raw, tmp_path):
    result = ds.shift_dates(raw, tmp_path / "backups", now=NOW)

    backup = tmp_path / "backups" / "raw-20261230T120000Z"
    assert result.backup_dir == backup
    assert read(backup / "olist_orders_dataset.csv") == ORDERS
    assert read(backup / "retail_store_inventory.csv") == INVENTORY
    manifest = json.loads((backup / "manifest.json").read_text(encoding="utf-8"))
    olist, inventory = manifest["datasets"]["olist"], manifest["datasets"]["retail_store_inventory"]
    assert (olist["year_offset"], olist["source_max_date"], olist["year_mapping"]["2018"]) == (
        8, "2018-11-12 00:00:00", 2026)
    assert (inventory["year_offset"], inventory["source_max_date"], inventory["year_mapping"]["2024"]) == (
        2, "2024-01-01", 2026)
    assert len(manifest["files_backed_up"]) == 4


def test_a_second_run_changes_nothing(raw, tmp_path):
    ds.shift_dates(raw, tmp_path / "backups", now=NOW)
    shifted = read(raw / "olist_orders_dataset.csv")

    assert ds.shift_dates(raw, tmp_path / "other", now=NOW).status == "already_shifted"
    assert read(raw / "olist_orders_dataset.csv") == shifted
    assert not (tmp_path / "other").exists()


def test_only_the_dataset_not_yet_on_2026_is_shifted(raw, tmp_path):
    shifted_orders = ORDERS.replace("2017-", "2025-").replace("2018-", "2026-")
    (raw / "olist_orders_dataset.csv").write_bytes(shifted_orders.encode())

    result = ds.shift_dates(raw, tmp_path / "backups", now=NOW)

    assert result.datasets == {"olist": "already_shifted", "retail_store_inventory": "shifted"}
    assert read(raw / "olist_orders_dataset.csv") == shifted_orders
    assert read(raw / "olist_order_items_dataset.csv") == ITEMS
    assert read(raw / "retail_store_inventory.csv") == INVENTORY_SHIFTED
    manifest = json.loads((result.backup_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["datasets"]["olist"] == {"status": "already_shifted", "year_offset": 8,
                                             "files": list(ds.DATASETS[0].columns)}


def test_a_missing_inventory_file_is_skipped(raw, tmp_path):
    (raw / "retail_store_inventory.csv").unlink()

    result = ds.shift_dates(raw, tmp_path / "backups", now=NOW)

    assert result.datasets == {"olist": "shifted", "retail_store_inventory": "missing"}
    assert not (raw / "retail_store_inventory.csv").exists()


def test_a_bad_date_stops_the_run_and_leaves_the_files_as_they_were(raw, tmp_path):
    (raw / "olist_order_reviews_dataset.csv").write_bytes(REVIEWS.replace("2017-10-11 00:00:00", "soon").encode())

    with pytest.raises(ds.DateShiftError, match="review_creation_date"):
        ds.shift_dates(raw, tmp_path / "backups", now=NOW)
    assert read(raw / "olist_orders_dataset.csv") == ORDERS
    assert read(raw / "retail_store_inventory.csv") == INVENTORY
    assert not list(raw.glob("*.tmp"))


def test_an_unknown_timeline_is_refused(raw, tmp_path):
    (raw / "olist_orders_dataset.csv").write_bytes(ORDERS.replace("2018-10-17", "2019-10-17").encode())
    with pytest.raises(ds.DateShiftError, match="2019"):
        ds.shift_dates(raw, tmp_path / "backups", now=NOW)
    assert read(raw / "retail_store_inventory.csv") == INVENTORY  # checked before anything changes


def test_main_reports_an_error_without_changing_anything(raw, tmp_path, capsys):
    (raw / "olist_order_items_dataset.csv").unlink()
    assert ds.main(["--raw-dir", str(raw), "--backup-dir", str(tmp_path / "b")]) == 1
    assert "nothing was changed" in capsys.readouterr().err
    assert read(raw / "olist_orders_dataset.csv") == ORDERS
