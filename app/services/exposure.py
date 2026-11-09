from app.ledger import repo
from app.metrics.attribution import eae_d, ear
from app.metrics.exposure import ee_d, ee_d_norm


def exposure_for(
    query: str, config_hash: str | None = None, experiment_id: str | None = None
) -> dict:
    runs = repo.runs_for_query(query, config_hash, experiment_id)
    if not runs:
        return {"query": query, "n_runs": 0, "providers": []}

    n_runs = len(runs)
    k = runs[0]["run"].config_json.get("top_k", 5)
    attribution = runs[0]["run"].config_json.get("attribution", "citations")
    candidate_ids = set()
    providers: dict[str, dict] = {}
    in_context: dict[str, int] = {}
    for run in runs:
        for item in run["items"]:
            candidate_ids.add(item["candidate_id"])
            p = providers.setdefault(
                item["provider"],
                {"provider": item["provider"], "runs_in_context": 0, "runs_cited": 0},
            )
            if item["in_context"]:
                p["runs_in_context"] += 1
                in_context[item["candidate_id"]] = in_context.get(item["candidate_id"], 0) + 1
            if item["cited"]:
                p["runs_cited"] += 1

    n = len(candidate_ids)
    exposure = [count / n_runs for count in in_context.values()]
    disparity = ee_d(exposure)
    attributed, attributed_norm = eae_d(runs, n, k, attribution)
    for p in providers.values():
        p["exposure"] = p["runs_in_context"] / n_runs
        p["attributed_exposure"] = p["runs_cited"] / n_runs

    ordered = sorted(providers.values(), key=lambda p: p["exposure"], reverse=True)
    return {
        "query": query,
        "n_runs": n_runs,
        "n": n,
        "k": k,
        "ee_d": disparity,
        "ee_d_norm": ee_d_norm(disparity, n, k),
        "ear": ear(runs, k, attribution),
        "eae_d": attributed,
        "eae_d_norm": attributed_norm,
        "fairness_gap": attributed_norm - ee_d_norm(disparity, n, k),
        "providers": ordered,
    }
