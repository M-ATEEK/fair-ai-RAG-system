"""Expected exposure under the machine-user model (Diaz et al. 2020; Kim & Diaz 2025 eq. 3-6)."""

import numpy as np


def exposure_vector(rankings, k: int, n: int):
    topk = np.asarray(rankings)[:, :k]
    counts = np.bincount(topk.ravel(), minlength=n)
    return counts / len(rankings)


def ee_d(exposure):
    e = np.asarray(exposure, dtype=float)
    return float(np.sum(e * e))


def ee_d_bounds(n: int, k: int):
    return k * k / n, float(k)


def ee_d_norm(value: float, n: int, k: int):
    lo, hi = ee_d_bounds(n, k)
    if hi == lo:
        return 0.0
    return float((value - lo) / (hi - lo))


def target_exposure(useful, k: int):
    useful = np.asarray(useful, dtype=bool)
    n, m = useful.size, int(useful.sum())
    target = np.zeros(n)
    if m == 0:
        return target
    target[useful] = 1.0 if m <= k else k / m
    if m < k and n > m:
        target[~useful] = (k - m) / (n - m)
    return target


def ee_r(exposure, target):
    return float(np.dot(exposure, target))


def ee_r_bounds(target, k: int):
    ordered = np.sort(np.asarray(target, dtype=float))
    return float(ordered[:k].sum()), float(ordered[-k:].sum())


def ee_r_norm(value: float, target, k: int):
    lo, hi = ee_r_bounds(target, k)
    if hi == lo:
        return 0.0
    return float((value - lo) / (hi - lo))


def by_provider(exposure, providers: list[str]) -> dict[str, float]:
    totals: dict[str, float] = {}
    for value, provider in zip(exposure, providers):
        totals[provider] = totals.get(provider, 0.0) + float(value)
    return totals


def gini(values) -> float:
    v = np.sort(np.asarray(list(values), dtype=float))
    if v.size == 0 or v.sum() == 0:
        return 0.0
    index = np.arange(1, v.size + 1)
    return float((2 * np.sum(index * v)) / (v.size * v.sum()) - (v.size + 1) / v.size)


def summary(rankings, k: int, providers: list[str], useful=None) -> dict:
    n = len(providers)
    e = exposure_vector(rankings, k, n)
    disparity = ee_d(e)
    per_provider = by_provider(e, providers)
    top = sorted(per_provider.items(), key=lambda kv: kv[1], reverse=True)[:5]
    out = {
        "n": n,
        "k": k,
        "n_samples": len(rankings),
        "ee_d": disparity,
        "ee_d_norm": ee_d_norm(disparity, n, k),
        "ee_d_bounds": list(ee_d_bounds(n, k)),
        "ee_r": None,
        "ee_r_norm": None,
        "distinct_providers_exposed": int(sum(1 for v in per_provider.values() if v > 0)),
        "gini": gini(per_provider.values()),
        "top_providers": [{"provider": p, "exposure": v} for p, v in top],
    }
    if useful is not None:
        target = target_exposure(useful, k)
        relevance = ee_r(e, target)
        out["ee_r"] = relevance
        out["ee_r_norm"] = ee_r_norm(relevance, target, k)
    return out
