import sqlite3

import pytest

from app.db.importer import OlistImportError, import_olist, main


def write_csv(path, text):
    path.write_text(text, encoding="utf-8", newline="")


@pytest.fixture
def raw_dir(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    write_csv(
        raw / "olist_customers_dataset.csv",
        '"customer_id","customer_unique_id","customer_zip_code_prefix","customer_city","customer_state"\n'
        '"c1","u1","01409",franca,SP\n'
        '"c2","u2","09790",sao bernardo do campo,SP\n',
    )
    write_csv(
        raw / "olist_order_items_dataset.csv",
        "order_id,order_item_id,product_id,seller_id,shipping_limit_date,price,freight_value\n"
        "o1,1,p1,s1,2017-09-19 09:45:35,58.90,13.29\n",
    )
    # Translation file ships with a byte-order mark.
    (raw / "product_category_name_translation.csv").write_text(
        "product_category_name,product_category_name_english\nbeleza_saude,health_beauty\n",
        encoding="utf-8-sig",
        newline="",
    )
    write_csv(
        raw / "olist_order_reviews_dataset.csv",
        "review_id,order_id,review_score,review_comment_title,review_comment_message,"
        "review_creation_date,review_answer_timestamp\n"
        'r1,o1,4,,"line one\nline two",2018-01-18 00:00:00,2018-01-18 21:46:59\n'
        "r1,o2,5,,,2018-01-18 00:00:00,2018-01-18 21:46:59\n",
    )
    return raw


def test_imports_present_files_and_reports_missing(raw_dir, tmp_path):
    db_path = tmp_path / "olist.db"

    result = import_olist(raw_dir, db_path)

    assert result.loaded == {
        "olist_customers": 2,
        "olist_order_items": 1,
        "olist_order_reviews": 2,
        "olist_product_category_name_translation": 1,
    }
    assert "olist_orders_dataset.csv" in result.missing
    assert db_path.is_file()
    assert not db_path.with_name("olist.db.tmp").exists()


def test_types_nulls_and_leading_zeros(raw_dir, tmp_path):
    db_path = tmp_path / "olist.db"
    import_olist(raw_dir, db_path)

    with sqlite3.connect(db_path) as conn:
        zip_prefix = conn.execute(
            "SELECT customer_zip_code_prefix FROM olist_customers WHERE customer_id = 'c1'"
        ).fetchone()[0]
        item = conn.execute(
            "SELECT order_item_id, price, typeof(price) FROM olist_order_items"
        ).fetchone()
        title, message = conn.execute(
            "SELECT review_comment_title, review_comment_message FROM olist_order_reviews "
            "WHERE order_id = 'o1'"
        ).fetchone()
        english = conn.execute(
            "SELECT product_category_name_english FROM olist_product_category_name_translation"
        ).fetchone()[0]

    assert zip_prefix == "01409"
    assert item == (1, 58.9, "real")
    assert title is None
    assert message == "line one\nline two"
    assert english == "health_beauty"


def test_rerun_replaces_database(raw_dir, tmp_path):
    db_path = tmp_path / "olist.db"
    import_olist(raw_dir, db_path)
    (raw_dir / "olist_order_items_dataset.csv").unlink()

    result = import_olist(raw_dir, db_path)

    assert "olist_order_items" not in result.loaded
    with sqlite3.connect(db_path) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "olist_order_items" not in tables


def test_bad_header_fails_and_keeps_previous_database(raw_dir, tmp_path):
    db_path = tmp_path / "olist.db"
    import_olist(raw_dir, db_path)
    write_csv(raw_dir / "olist_sellers_dataset.csv", "wrong,header\nx,y\n")

    with pytest.raises(OlistImportError, match="olist_sellers_dataset.csv"):
        import_olist(raw_dir, db_path)

    with sqlite3.connect(db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM olist_customers").fetchone()[0] == 2
    assert not db_path.with_name("olist.db.tmp").exists()


def test_no_files_is_an_error(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()

    assert main(["--raw-dir", str(empty), "--db", str(tmp_path / "olist.db")]) == 1
    assert not (tmp_path / "olist.db").exists()


def test_dataset_endpoint_reports_tables(raw_dir, tmp_path, monkeypatch, client):
    db_path = tmp_path / "olist.db"
    import_olist(raw_dir, db_path)
    monkeypatch.setenv("DATABASE_PATH", str(db_path))

    response = client.get("/api/dataset")

    assert response.status_code == 200
    tables = {t["name"]: t for t in response.json()["tables"]}
    assert len(tables) == 10
    assert tables["olist_customers"] == {
        "name": "olist_customers",
        "source_file": "olist_customers_dataset.csv",
        "loaded": True,
        "rows": 2,
    }
    assert tables["olist_orders"]["loaded"] is False
    assert tables["olist_orders"]["rows"] is None


def test_dataset_endpoint_without_database_is_503(tmp_path, monkeypatch, client):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "missing.db"))

    response = client.get("/api/dataset")

    assert response.status_code == 503
    assert "data:import" in response.json()["detail"]


RETAIL_HEADER = (
    "Date,Store ID,Product ID,Category,Region,Inventory Level,Units Sold,Units Ordered,"
    "Demand Forecast,Price,Discount,Weather Condition,Holiday/Promotion,Competitor Pricing,"
    "Seasonality\n"
)


def test_retail_inventory_loads_with_snake_case_columns(raw_dir, tmp_path):
    write_csv(
        raw_dir / "retail_store_inventory.csv",
        RETAIL_HEADER
        + "2022-01-01,S001,P0001,Groceries,North,231,127,55,135.47,33.5,20,Rainy,0,29.69,Autumn\n"
        + "2022-01-01,S001,P0002,Toys,South,204,150,66,144.04,63.01,20,Sunny,1,66.16,Autumn\n",
    )
    db_path = tmp_path / "olist.db"

    result = import_olist(raw_dir, db_path)

    assert result.loaded["retail_store_inventory"] == 2
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT store_id, inventory_level, typeof(inventory_level), demand_forecast, "
            "holiday_promotion FROM retail_store_inventory WHERE product_id = 'P0002'"
        ).fetchone()
        columns = [r[1] for r in conn.execute("PRAGMA table_info(retail_store_inventory)")]
    assert row == ("S001", 204, "integer", 144.04, 1)
    assert columns[:3] == ["date", "store_id", "product_id"]
    assert "holiday_promotion" in columns


def test_retail_inventory_checks_source_header(raw_dir, tmp_path):
    # The snake_case names are the table's, not the CSV's: a CSV using them is rejected.
    write_csv(raw_dir / "retail_store_inventory.csv", "date,store_id\n2022-01-01,S001\n")

    with pytest.raises(OlistImportError, match="retail_store_inventory.csv"):
        import_olist(raw_dir, tmp_path / "olist.db")


def test_geolocation_is_kept_as_one_row_per_zip_prefix(raw_dir, tmp_path):
    write_csv(
        raw_dir / "olist_geolocation_dataset.csv",
        '"geolocation_zip_code_prefix","geolocation_lat","geolocation_lng","geolocation_city","geolocation_state"\n'
        '"01037",-23.50,-46.60,sao paulo,SP\n'
        '"01037",-23.60,-46.70,sao paulo,SP\n'
        '"01037",-23.70,-46.80,são paulo,SP\n'
        '"99990",-28.00,-52.00,passo fundo,RS\n',
    )
    db_path = tmp_path / "olist.db"

    result = import_olist(raw_dir, db_path)

    assert result.loaded["olist_geolocation"] == 2
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM olist_geolocation ORDER BY 1").fetchall()
        indexes = [r[1] for r in conn.execute("PRAGMA index_list(olist_geolocation)")]
        free = conn.execute("PRAGMA freelist_count").fetchone()[0]
    prefix, lat, lng, city, state = rows[0]
    assert (prefix, city, state) == ("01037", "sao paulo", "SP")  # the zero kept; the most common city
    assert lat == pytest.approx(-23.60) and lng == pytest.approx(-46.70)  # the average point
    assert rows[1] == ("99990", -28.0, -52.0, "passo fundo", "RS")
    assert indexes == ["ix_olist_geolocation_geolocation_zip_code_prefix"]
    assert free == 0  # vacuumed: the full table's pages are not left behind
