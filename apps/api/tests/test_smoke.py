def test_ac8_health_unchanged(client):
    """AC-8: GET /api/health still returns {"status": "ok"}."""
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
