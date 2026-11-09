def test_exposure_from_ledger(client, pool):
    query = "exposure test query"
    from tests.conftest import install_snapshot

    install_snapshot(query)
    for _ in range(3):
        client.post("/ask", json={"message": query, "preset": "baseline"})
    r = client.get("/exposure", params={"query": query})
    data = r.json()
    assert data["n_runs"] == 3
    assert data["ee_d_norm"] == 1.0
    assert data["providers"][0]["exposure"] == 1.0
    assert data["ear"] == 1.0
    assert data["fairness_gap"] == data["eae_d_norm"] - data["ee_d_norm"]

    for seed in range(5):
        client.post("/ask", json={"message": query, "preset": "uniform", "config": {"seed": seed}})
    spread = client.get("/exposure", params={"query": query}).json()
    assert spread["n_runs"] == 8
    assert spread["ee_d_norm"] < 1.0
    assert len(spread["providers"]) > 5

    seen = client.get("/exposure/queries").json()
    assert any(row["query"] == query for row in seen)


def test_exposure_unknown_query(client):
    assert client.get("/exposure", params={"query": "never asked"}).json()["n_runs"] == 0
