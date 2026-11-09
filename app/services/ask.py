import time
import uuid
from dataclasses import dataclass

from app.config import RunConfig
from app.generation.citations import parse_citations, split_sentences
from app.generation.prompt import build_messages
from app.ledger import repo
from app.ledger.models import Run, RunItem
from app.ranking.rank import rank
from app.retrieval import snapshots
from app.retrieval.candidates import build
from app.retrieval.upstream import UpstreamClient
from app.schemas.common import RankedItem
from app.settings import settings

client = UpstreamClient(settings.upstream_base_url, settings.upstream_timeout_s)


@dataclass
class Prepared:
    run_id: str
    question: str
    config: RunConfig
    items: list[RankedItem]
    messages: list[dict]
    seed: int | None
    from_snapshot: bool
    retrieve_ms: float
    rank_ms: float
    started: float


def prepare(question: str, config: RunConfig, use_rag: bool = True) -> Prepared:
    started = time.perf_counter()
    items, seed, rank_ms, from_snapshot = [], None, 0.0, False
    if use_rag:
        chunks, papers, from_snapshot = snapshots.get_pool(question, config.pool_size, client)
        candidates = build(chunks, papers, config)
        retrieve_ms = (time.perf_counter() - started) * 1000
        items, seed, rank_ms = rank(candidates, config)
    else:
        retrieve_ms = 0.0
    context = [i.candidate for i in items if i.in_context]
    return Prepared(
        run_id=str(uuid.uuid4()),
        question=question,
        config=config,
        items=items,
        messages=build_messages(question, context, config.prompt_variant),
        seed=seed,
        from_snapshot=from_snapshot,
        retrieve_ms=retrieve_ms,
        rank_ms=rank_ms,
        started=started,
    )


def source_list(items: list[RankedItem], cited: set[int], entailed: dict[int, bool]) -> list[dict]:
    out = []
    position = 0
    for item in items:
        c = item.candidate
        status = "cut"
        flag = None
        if item.in_context:
            position += 1
            status = "cited" if position in cited else "in_context"
            flag = entailed.get(position)
        out.append(
            {
                "id": c.id,
                "document_id": c.document_id,
                "title": c.paper.title,
                "authors": c.paper.authors[:5],
                "year": c.paper.year,
                "venue": c.paper.venue,
                "provider": c.provider,
                "score": c.score,
                "original_rank": c.original_rank,
                "fair_rank": item.fair_rank,
                "context_index": position if item.in_context else None,
                "status": status,
                "entailed": flag,
                "text": c.text if item.in_context else None,
                "snippet": c.text[:200],
            }
        )
    return out


def finish(
    prep: Prepared,
    answer: str,
    checker=None,
    session_id: str | None = None,
    preset: str | None = None,
    source: str = "api",
    experiment_id: str | None = None,
    config_label: str | None = None,
) -> dict:
    context = [i.candidate for i in prep.items if i.in_context]
    k = len(context)
    cited = parse_citations(answer, k)
    sentences = split_sentences(answer, k)

    entailed: dict[int, bool] = {}
    attribute_start = time.perf_counter()
    if checker is not None and prep.config.attribution == "nli":
        for n, passage in enumerate(context, start=1):
            supporting = [s["text"] for s in sentences if n in s["citations"]]
            entailed[n] = checker.entailed(passage.text, supporting)
    attribute_ms = (time.perf_counter() - attribute_start) * 1000

    sources = source_list(prep.items, cited, entailed)
    total_ms = (time.perf_counter() - prep.started) * 1000
    config_hash = prep.config.hash()

    run = Run(
        id=prep.run_id,
        query=prep.question,
        query_key=repo.query_key(prep.question),
        session_id=session_id,
        config_json=prep.config.model_dump(mode="json"),
        config_hash=config_hash,
        preset=preset,
        seed=prep.seed,
        answer=answer,
        model=prep.config.model,
        rank_ms=prep.rank_ms,
        total_ms=total_ms,
        from_snapshot=prep.from_snapshot,
        source=source,
        experiment_id=experiment_id,
        config_label=config_label,
    )
    rows = [
        RunItem(
            run_id=prep.run_id,
            candidate_id=s["id"],
            document_id=s["document_id"],
            chunk_id=item.candidate.chunk_id,
            provider=s["provider"],
            score=s["score"],
            original_rank=s["original_rank"],
            fair_rank=s["fair_rank"],
            in_context=s["status"] != "cut",
            cited=s["status"] == "cited",
            entailed=s["entailed"],
        )
        for item, s in zip(prep.items, sources)
    ]
    repo.save_run(run, rows)

    return {
        "run_id": prep.run_id,
        "answer": answer,
        "citations": sorted(cited),
        "sentences": sentences,
        "sources": sources,
        "context_ids": [c.id for c in context],
        "config": prep.config.model_dump(mode="json"),
        "config_hash": config_hash,
        "seed": prep.seed,
        "from_snapshot": prep.from_snapshot,
        "timings": {
            "retrieve_ms": round(prep.retrieve_ms, 1),
            "rank_ms": round(prep.rank_ms, 2),
            "attribute_ms": round(attribute_ms, 1),
            "total_ms": round(total_ms, 1),
        },
    }


def ask(question: str, config: RunConfig, llm, use_rag: bool = True, checker=None, **extra) -> dict:
    prep = prepare(question, config, use_rag)
    answer = llm.complete(
        prep.messages,
        temperature=config.temperature,
        max_tokens=config.max_tokens,
        model=config.model,
    )
    return finish(prep, answer, checker=checker, **extra)
