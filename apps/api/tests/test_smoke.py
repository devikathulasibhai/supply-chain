def test_ac8_health_unchanged(client):
    """AC-8: GET /api/health still returns {"status": "ok"}."""
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ac8_dataset_route_unchanged(client, tmp_path, monkeypatch):
    """AC-8: GET /api/dataset still reports the loaded tables."""
    from app.db.importer import import_olist

    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "olist_sellers_dataset.csv").write_text(
        "seller_id,seller_zip_code_prefix,seller_city,seller_state\ns1,01409,franca,SP\n",
        encoding="utf-8",
    )
    db_path = tmp_path / "olist.db"
    import_olist(raw, db_path)
    monkeypatch.setenv("DATABASE_PATH", str(db_path))

    response = client.get("/api/dataset")

    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "kaggle:olistbr/brazilian-ecommerce"
    tables = {t["name"]: t for t in body["tables"]}
    assert tables["olist_sellers"] == {
        "name": "olist_sellers", "source_file": "olist_sellers_dataset.csv", "loaded": True, "rows": 1,
    }
    assert tables["olist_orders"]["loaded"] is False
