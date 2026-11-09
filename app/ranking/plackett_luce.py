"""Plackett-Luce sampling with a fairness dial, Kim & Diaz (ICTIR 2025) eq. 2."""

import numpy as np


def sample_rankings(scores, alpha: float, n_samples: int, seed: int | None):
    rng = np.random.default_rng(seed)
    s = np.asarray(scores, dtype=float)
    logits = np.power(s, alpha)
    # Gumbel-max trick: perturb and sort gives a Plackett-Luce sample
    u = rng.uniform(1e-12, 1.0, size=(n_samples, s.size))
    gumbel = -np.log(-np.log(u))
    return np.argsort(-(logits + gumbel), axis=1, kind="stable")


def deterministic_rankings(scores, n_samples: int):
    order = np.argsort(-np.asarray(scores, dtype=float), kind="stable")
    return np.tile(order, (n_samples, 1))
