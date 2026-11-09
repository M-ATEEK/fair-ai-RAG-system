import pytest

from app.metrics.attribution import eae_d, ear


def runs_fixture():
    both = {
        "items": [
            {"candidate_id": "a", "in_context": True, "cited": True, "entailed": True},
            {"candidate_id": "b", "in_context": True, "cited": True, "entailed": False},
            {"candidate_id": "c", "in_context": False, "cited": False, "entailed": None},
        ]
    }
    one = {
        "items": [
            {"candidate_id": "a", "in_context": True, "cited": True, "entailed": True},
            {"candidate_id": "b", "in_context": True, "cited": False, "entailed": None},
            {"candidate_id": "c", "in_context": False, "cited": False, "entailed": None},
        ]
    }
    return [both, one]


def test_ear_counts_attributed_share():
    assert ear(runs_fixture(), k=2) == 0.75
    assert ear(runs_fixture(), k=2, mode="nli") == 0.5


def test_eae_d_matches_ee_d_when_everything_is_attributed():
    runs = [
        {
            "items": [
                {"candidate_id": "a", "in_context": True, "cited": True, "entailed": None},
                {"candidate_id": "b", "in_context": True, "cited": True, "entailed": None},
                {"candidate_id": "c", "in_context": False, "cited": False, "entailed": None},
            ]
        }
    ] * 4
    value, norm = eae_d(runs, n=3, k=2)
    assert value == 2.0 and norm == 1.0


@pytest.mark.slow
def test_nli_model_separates_entailment():
    pytest.importorskip("transformers")
    from app.attribution.nli import NLIChecker

    checker = NLIChecker("cross-encoder/nli-distilroberta-base")
    assert checker.entailed("The cat sleeps on the mat.", ["A cat is sleeping."])
    assert not checker.entailed("The cat sleeps on the mat.", ["The cat is running outside."])
