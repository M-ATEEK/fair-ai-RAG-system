def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_detailed_health_reports_dependencies(client):
    r = client.get("/health/detailed")
    body = r.json()
    assert body["llm"] == "ready"
    assert body["database"] == "ok"
    assert body["upstream"] == "ok"
