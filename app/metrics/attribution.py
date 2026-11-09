import numpy as np

from app.metrics.exposure import ee_d, ee_d_norm


def attributed(item: dict, mode: str) -> bool:
    if not item["in_context"] or not item["cited"]:
        return False
    if mode == "nli":
        return bool(item.get("entailed"))
    return True


def ear(runs: list[dict], k: int, mode: str = "citations") -> float:
    if not runs:
        return 0.0
    rates = [sum(attributed(i, mode) for i in run["items"]) / k for run in runs]
    return float(np.mean(rates))


def eae_d(runs: list[dict], n: int, k: int, mode: str = "citations"):
    if not runs:
        return 0.0, 0.0
    counts: dict[str, int] = {}
    for run in runs:
        for item in run["items"]:
            if attributed(item, mode):
                counts[item["candidate_id"]] = counts.get(item["candidate_id"], 0) + 1
    vector = np.array(list(counts.values()), dtype=float) / len(runs)
    value = ee_d(vector)
    return value, ee_d_norm(value, n, k)
