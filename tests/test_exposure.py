import numpy as np

from app.config import RunConfig
from app.metrics.exposure import (
    by_provider,
    ee_d,
    ee_d_norm,
    ee_r,
    ee_r_norm,
    exposure_vector,
    summary,
    target_exposure,
)
from app.ranking.rank import draw
from app.retrieval.candidates import build
from tests.conftest import fixture_pool


def test_always_the_same_two_is_maximal_disparity():
    rankings = np.tile([0, 1, 2, 3, 4], (100, 1))
    e = exposure_vector(rankings, k=2, n=5)
    assert e.tolist() == [1, 1, 0, 0, 0]
    assert ee_d(e) == 2
    assert ee_d_norm(ee_d(e), n=5, k=2) == 1.0


def test_equal_shares_is_zero_disparity():
    e = np.full(5, 0.4)
    assert abs(ee_d(e) - 0.8) < 1e-9
    assert abs(ee_d_norm(ee_d(e), 5, 2)) < 1e-9


def test_ee_r_oracle_and_uniform():
    useful = [True, True, False, False, False]
    target = target_exposure(useful, k=2)
    assert target.tolist() == [1, 1, 0, 0, 0]
    oracle = np.array([1, 1, 0, 0, 0])
    uniform = np.full(5, 0.4)
    assert ee_r_norm(ee_r(oracle, target), target, 2) == 1.0
    assert 0 < ee_r_norm(ee_r(uniform, target), target, 2) < 1


def test_target_with_more_useful_than_k():
    target = target_exposure([True, True, True, False], k=2)
    assert np.allclose(target, [2 / 3, 2 / 3, 2 / 3, 0])


def test_provider_aggregation():
    assert by_provider([0.5, 0.5, 1.0], ["a", "a", "b"]) == {"a": 1.0, "b": 1.0}


def test_disparity_grows_with_alpha():
    chunks, papers = fixture_pool()
    values = []
    for alpha in (0, 1, 2, 4, 8):
        config = RunConfig(alpha=alpha, seed=1)
        candidates = build(chunks, papers, config)
        samples = draw(candidates, config, 2000, 1)
        values.append(summary(samples, 5, [c.provider for c in candidates])["ee_d_norm"])
    assert values == sorted(values)
    assert values[0] < 0.1
