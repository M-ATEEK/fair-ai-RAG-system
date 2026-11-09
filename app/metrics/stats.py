import numpy as np
from scipy import stats


def paired_wilcoxon(a, b):
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    if diff.size < 2 or np.all(diff == 0):
        return 0.0, 1.0
    result = stats.wilcoxon(diff, zero_method="wilcox")
    return float(result.statistic), float(result.pvalue)


def bootstrap_ci(diffs, n_boot: int = 2000, seed: int = 0):
    d = np.asarray(diffs, dtype=float)
    if d.size == 0:
        return 0.0, 0.0
    rng = np.random.default_rng(seed)
    means = rng.choice(d, size=(n_boot, d.size), replace=True).mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def non_inferior(diffs, margin: float) -> bool:
    lo, _ = bootstrap_ci(diffs)
    return lo > -margin


def holm(pvalues: list[float]) -> list[float]:
    m = len(pvalues)
    order = sorted(range(m), key=lambda i: pvalues[i])
    adjusted = [0.0] * m
    running = 0.0
    for position, i in enumerate(order):
        running = max(running, (m - position) * pvalues[i])
        adjusted[i] = min(1.0, running)
    return adjusted


def cohen_kappa(a: list, b: list) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    labels = sorted(set(a) | set(b))
    n = len(a)
    agree = sum(1 for x, y in zip(a, b) if x == y) / n
    expected = sum((a.count(x) / n) * (b.count(x) / n) for x in labels)
    if expected == 1:
        return 1.0
    return (agree - expected) / (1 - expected)
