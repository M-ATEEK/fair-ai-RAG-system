from app.config import RunConfig
from app.ledger import repo
from app.metrics.exposure import exposure_vector, summary
from app.ranking.rank import draw, rank
from app.retrieval import snapshots
from app.retrieval.candidates import build
from app.services.ask import client
from app.settings import settings


def rank_preview(question: str, config: RunConfig, n_samples: int) -> dict:
    chunks, papers, from_snapshot = snapshots.get_pool(question, config.pool_size, client)
    candidates = build(chunks, papers, config)
    items, seed, rank_ms = rank(candidates, config)

    samples = draw(candidates, config, n_samples, seed)
    inclusion = exposure_vector(samples, config.top_k, len(candidates))

    labels = repo.labels_for(question, settings.judge_model)
    useful = [labels[c.id].useful for c in candidates] if len(labels) == len(candidates) else None
    metrics = summary(samples, config.top_k, [c.provider for c in candidates], useful)

    ranked = []
    for item in items:
        c = item.candidate
        ranked.append(
            {
                "id": c.id,
                "document_id": c.document_id,
                "title": c.paper.title,
                "provider": c.provider,
                "score": c.score,
                "original_rank": c.original_rank,
                "fair_rank": item.fair_rank,
                "in_context": item.in_context,
                "inclusion_rate": float(inclusion[candidates.index(c)]),
            }
        )
    return {
        "query": question,
        "config": config.model_dump(mode="json"),
        "config_hash": config.hash(),
        "seed": seed,
        "rank_ms": round(rank_ms, 2),
        "from_snapshot": from_snapshot,
        "ranked": ranked,
        "metrics": metrics,
    }
