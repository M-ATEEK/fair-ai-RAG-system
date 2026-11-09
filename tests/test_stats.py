from app.metrics.stats import bootstrap_ci, cohen_kappa, holm, non_inferior, paired_wilcoxon


def test_wilcoxon_identical_is_one():
    assert paired_wilcoxon([1, 2, 3], [1, 2, 3])[1] == 1.0
    _, p = paired_wilcoxon([0.9] * 10 + [0.8] * 5, [0.1] * 10 + [0.2] * 5)
    assert p < 0.01


def test_bootstrap_contains_mean():
    diffs = [0.1, 0.2, 0.15, 0.3, 0.05]
    lo, hi = bootstrap_ci(diffs)
    assert lo <= sum(diffs) / len(diffs) <= hi


def test_non_inferiority():
    assert non_inferior([0.0, 0.1, -0.05, 0.02], margin=0.3)
    assert not non_inferior([-1.0, -0.9, -1.1, -0.8], margin=0.3)


def test_holm_adjusts_upwards():
    assert holm([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06]


def test_kappa():
    assert cohen_kappa([True, False, True], [True, False, True]) == 1.0
    assert cohen_kappa([True, False], [False, True]) < 0
