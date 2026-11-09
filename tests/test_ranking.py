import time

import numpy as np
import pytest
from scipy import stats

from app.config import RunConfig
from app.ranking.normalize import minmax_1_2, zscore
from app.ranking.plackett_luce import deterministic_rankings, sample_rankings
from app.ranking.rank import rank
from app.retrieval.candidates import build
from tests.conftest import fixture_pool


def test_normalisation():
    assert minmax_1_2([1, 2, 3]).tolist() == [1.0, 1.5, 2.0]
    assert minmax_1_2([2, 2]).tolist() == [1.5, 1.5]
    assert abs(zscore([1, 2, 3]).mean()) < 1e-9


def test_alpha_zero_is_uniform():
    samples = sample_rankings([1.0, 1.2, 1.5, 1.8, 2.0], alpha=0, n_samples=20000, seed=1)
    first = np.bincount(samples[:, 0], minlength=5) / 20000
    assert np.all(np.abs(first - 0.2) < 0.03)


def test_large_alpha_is_deterministic():
    scores = [1.0, 1.3, 1.6, 2.0]
    samples = sample_rankings(scores, alpha=16, n_samples=500, seed=3)
    expected = deterministic_rankings(scores, 500)
    assert np.array_equal(samples, expected)


def test_seed_reproduces():
    a = sample_rankings([1, 1.5, 2], 2, 10, seed=5)
    b = sample_rankings([1, 1.5, 2], 2, 10, seed=5)
    c = sample_rankings([1, 1.5, 2], 2, 10, seed=6)
    assert np.array_equal(a, b)
    assert not np.array_equal(a, c)


def test_first_position_matches_plackett_luce():
    scores = np.array([1.0, 1.4, 1.7, 2.0])
    alpha = 2
    probs = np.exp(scores**alpha) / np.exp(scores**alpha).sum()
    samples = sample_rankings(scores, alpha, 20000, seed=11)
    observed = np.bincount(samples[:, 0], minlength=4)
    assert stats.chisquare(observed, probs * 20000).pvalue > 0.01


def test_deterministic_tie_break_is_stable():
    assert deterministic_rankings([0.5, 0.9, 0.9, 0.1], 1)[0].tolist() == [1, 2, 0, 3]


def test_rank_returns_items_and_seed():
    chunks, papers = fixture_pool()
    config = RunConfig(seed=4)
    items, seed, _ = rank(build(chunks, papers, config), config)
    assert seed == 4
    assert [i.fair_rank for i in items] == list(range(1, 38))
    assert sum(i.in_context for i in items) == 5


@pytest.mark.slow
def test_fair_layer_is_fast():
    chunks, papers = fixture_pool()
    config = RunConfig(candidate_unit="chunk", dedup="off")
    candidates = build(chunks, papers, config)
    timings = []
    for _ in range(200):
        start = time.perf_counter()
        rank(candidates, config)
        timings.append((time.perf_counter() - start) * 1000)
    p50, p95 = np.percentile(timings, [50, 95])
    print(f"rank p50 {p50:.2f} ms p95 {p95:.2f} ms")
    assert p95 < 50
