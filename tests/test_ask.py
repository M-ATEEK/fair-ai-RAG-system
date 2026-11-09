from app.ledger import repo
from tests.conftest import QUERY


def test_course_body_works_unchanged(client, pool):
    body = {"message": QUERY, "use_rag": True, "max_tokens": 1000, "temperature": 0.7}
    r = client.post("/ask", json=body)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["citations"] == [1, 2, 3, 4, 5]
    statuses = [s["status"] for s in data["sources"]]
    assert statuses.count("cited") == 5
    assert statuses.count("cut") == 32
    assert data["config"]["max_tokens"] == 1000
    assert data["from_snapshot"] is True

    run, items = repo.get_run(data["run_id"])
    assert run.answer == data["answer"]
    assert len(items) == 37
    assert sum(i.cited for i in items) == 5


def test_preset_and_override(client, pool):
    r = client.post("/ask", json={"message": QUERY, "preset": "baseline", "config": {"seed": 1}})
    data = r.json()
    assert data["config"]["strategy"] == "deterministic"
    ranks = [s["fair_rank"] for s in data["sources"]]
    scores = [s["score"] for s in sorted(data["sources"], key=lambda s: s["fair_rank"])]
    assert ranks == list(range(1, 38))
    assert scores == sorted(scores, reverse=True)


def test_same_seed_same_context(client, pool):
    body = {"message": QUERY, "preset": "fair", "config": {"seed": 9}}
    a = client.post("/ask", json=body).json()["context_ids"]
    b = client.post("/ask", json=body).json()["context_ids"]
    assert a == b


def test_no_rag_has_no_sources(client):
    r = client.post("/ask", json={"message": "What is ADHD?", "use_rag": False})
    assert r.status_code == 200
    assert r.json()["sources"] == []
    assert "general knowledge" in r.json()["answer"]


def test_bad_config_is_422(client, pool):
    r = client.post("/ask", json={"message": QUERY, "config": {"alpha": 99}})
    assert r.status_code == 422
    assert client.post("/ask", json={"message": QUERY, "preset": "nope"}).status_code == 422


def test_run_lookup(client, pool):
    run_id = client.post("/ask", json={"message": QUERY}).json()["run_id"]
    r = client.get(f"/runs/{run_id}")
    assert r.status_code == 200
    assert len(r.json()["items"]) == 37
    assert client.get("/runs/missing").status_code == 404


def test_quality_scores_are_cached(client, pool):
    run_id = client.post("/ask", json={"message": QUERY}).json()["run_id"]
    assert client.get(f"/runs/{run_id}").json()["quality"] is None

    first = client.post(f"/runs/{run_id}/quality").json()
    assert first["n_sub_questions"] == 2
    assert first["n_claims"] == 5
    assert first["completeness"] == 0.5
    assert first["conciseness"] == 1.0
    assert first["verifiability"] == 1.0
    assert client.get(f"/runs/{run_id}").json()["quality"] == first
    assert client.post("/runs/missing/quality").status_code == 404
