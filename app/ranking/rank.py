import secrets
import time

from app.config import RunConfig
from app.ranking.normalize import normalize
from app.ranking.plackett_luce import deterministic_rankings, sample_rankings
from app.schemas.common import Candidate, RankedItem


def draw(candidates: list[Candidate], config: RunConfig, n_samples: int, seed: int | None):
    scores = [c.score for c in candidates]
    if config.strategy == "deterministic":
        return deterministic_rankings(scores, n_samples)
    return sample_rankings(normalize(scores, config.score_norm), config.alpha, n_samples, seed)


def rank(candidates: list[Candidate], config: RunConfig):
    seed = config.seed if config.seed is not None else secrets.randbits(32)
    start = time.perf_counter()
    order = draw(candidates, config, 1, seed)[0]
    items = [
        RankedItem(candidate=candidates[idx], fair_rank=pos, in_context=pos <= config.top_k)
        for pos, idx in enumerate(order, start=1)
    ]
    rank_ms = (time.perf_counter() - start) * 1000
    return items, seed, rank_ms
