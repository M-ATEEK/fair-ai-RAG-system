import os

from app.settings import settings
from tests.conftest import install_snapshot

GRID = [
    {"label": "baseline", "strategy": "deterministic"},
    {"label": "alpha_0", "strategy": "plackett_luce", "alpha": 0},
]


def test_experiment_end_to_end(client):
    queries = ["exp query one", "exp query two", "exp query three"]
    for q in queries:
        install_snapshot(q)
    r = client.post(
        "/experiments",
        json={
            "name": "t",
            "queries": queries,
            "grid": GRID,
            "n_rank_samples": 200,
            "generate": True,
            "n_gen": 2,
        },
    )
    assert r.status_code == 202, r.text
    exp_id = r.json()["id"]

    status = client.get(f"/experiments/{exp_id}").json()
    assert status["status"] == "done", status
    assert status["done_queries"] == 3

    summary = client.get(f"/experiments/{exp_id}/summary").json()
    assert summary["configs"]["baseline"]["means"]["ee_d_norm"] == 1.0
    assert summary["configs"]["alpha_0"]["means"]["ee_d_norm"] < 0.3
    assert "eu" in summary["configs"]["alpha_0"]["means"]
    assert summary["gates"]["alpha_0"]["ee_d_lower"] is not None
    assert summary["recommended_alpha"] in (0, None)

    rows = client.get(f"/experiments/{exp_id}/results").json()
    assert {r["metric"] for r in rows} >= {"ee_d_norm", "ee_r_norm", "eu", "ear", "eae_d_norm"}
    assert {r["metric"] for r in rows} >= {"completeness", "conciseness", "verifiability"}
    assert any(e["id"] == exp_id for e in client.get("/experiments").json())


def test_grid_needs_a_baseline(client):
    r = client.post("/experiments", json={"name": "x", "queries": ["q"], "grid": [GRID[1]]})
    assert r.status_code == 422


def test_admin_token(client, monkeypatch):
    monkeypatch.setattr(settings, "admin_token", "secret")
    body = {"name": "x", "queries": ["q"], "grid": GRID}
    assert client.post("/experiments", json=body).status_code == 401
    install_snapshot("q")
    ok = client.post("/experiments", json=body, headers={"X-Admin-Token": "secret"})
    assert ok.status_code == 202


def test_sweep_cli_runs(monkeypatch, tmp_path):
    install_snapshot("cli query")
    (tmp_path / "q.yaml").write_text("queries: [cli query]\n")
    import yaml

    (tmp_path / "g.yaml").write_text(yaml.safe_dump({"grid": GRID}))
    monkeypatch.setattr(
        "sys.argv",
        [
            "sweep",
            "--config",
            str(tmp_path / "g.yaml"),
            "--queries",
            str(tmp_path / "q.yaml"),
            "--n-rank-samples",
            "50",
        ],
    )
    from app.eval import sweep

    sweep.main()
    exp = sweep.experiments.repo.list_experiments()[0]
    assert exp.status == "done"

    monkeypatch.setattr(
        "sys.argv", ["report", "--experiment", exp.id, "--out", str(tmp_path / "out")]
    )
    from app.eval import report

    report.main()
    assert (tmp_path / "out" / "summary.md").exists()
    assert os.path.getsize(tmp_path / "out" / "results.csv") > 0
