from tests.conftest import QUERY


def test_preview_baseline_has_full_disparity(client, pool):
    r = client.post("/rank/preview", json={"message": QUERY, "preset": "baseline", "n_samples": 50})
    assert r.status_code == 200, r.text
    data = r.json()
    assert len(data["ranked"]) == 37
    assert data["metrics"]["ee_d_norm"] == 1.0
    assert data["metrics"]["distinct_providers_exposed"] == 5
    assert data["metrics"]["ee_r"] is None


def test_preview_uniform_spreads_exposure(client, pool):
    r = client.post(
        "/rank/preview", json={"message": QUERY, "preset": "uniform", "n_samples": 1000}
    )
    data = r.json()
    assert data["metrics"]["ee_d_norm"] < 0.1
    assert data["metrics"]["distinct_providers_exposed"] > 30


def test_preview_seed_is_reproducible(client, pool):
    body = {"message": QUERY, "preset": "fair", "config": {"seed": 1}, "n_samples": 20}
    a = client.post("/rank/preview", json=body).json()
    b = client.post("/rank/preview", json=body).json()
    assert a["ranked"] == b["ranked"]
    assert a["metrics"] == b["metrics"]
    c = client.post("/rank/preview", json={"message": QUERY, "preset": "fair"}).json()
    assert c["seed"] is not None
