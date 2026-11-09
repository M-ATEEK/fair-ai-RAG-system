"""Completeness, conciseness and verifiability of an answer (Q-CARE, arXiv 2608.11238)."""

import json

from app.config import RunConfig
from app.ledger import repo
from app.ledger.models import RunQuality
from app.retrieval import snapshots
from app.retrieval.candidates import build
from app.schemas.common import Candidate
from app.services.ask import client
from app.settings import settings

SPLIT_PROMPT = (
    "Split the question into the sub-questions a complete answer has to cover. Keep a simple "
    "question as one sub-question. Then split the answer into short, self-contained claims, "
    "using only what the answer says. "
    'Reply with JSON only: {"sub_questions": ["..."], "claims": ["..."]}.'
)

CHECK_PROMPT = (
    "You get numbered sub-questions, claims taken from an answer, and the passages the answer "
    "was written from. For every claim list the sub-questions it helps to answer and the "
    "passages that support it. Then list the sub-questions the claims answer fully. "
    'Reply with JSON only: {"claims": [{"id": 1, "answers": [1], "supported_by": [2]}], '
    '"covered": [1]}.'
)


def numbered(items: list[str]) -> list[dict]:
    return [{"id": i, "text": t} for i, t in enumerate(items, start=1)]


def ids(values, limit: int) -> set[int]:
    out = set()
    for v in values or []:
        if isinstance(v, int) and 1 <= v <= limit:
            out.add(v)
    return out


def evaluate(question: str, answer: str, passages: list[Candidate], llm, model: str) -> dict:
    split = llm.json(
        [
            {"role": "system", "content": SPLIT_PROMPT},
            {"role": "user", "content": json.dumps({"question": question, "answer": answer})},
        ],
        model=model,
    )
    subs = [s for s in split.get("sub_questions", []) if isinstance(s, str)] or [question]
    claims = [c for c in split.get("claims", []) if isinstance(c, str)]
    if not claims:
        return {
            "completeness": 0.0,
            "conciseness": 0.0,
            "verifiability": 0.0,
            "n_sub_questions": len(subs),
            "n_claims": 0,
        }

    payload = {
        "sub_questions": numbered(subs),
        "claims": numbered(claims),
        "passages": [{"id": i, "text": p.text[:1500]} for i, p in enumerate(passages, start=1)],
    }
    check = llm.json(
        [
            {"role": "system", "content": CHECK_PROMPT},
            {"role": "user", "content": json.dumps(payload, indent=1)},
        ],
        model=model,
    )
    covered = ids(check.get("covered"), len(subs))
    useful = supported = 0
    for row in check.get("claims", []):
        if not isinstance(row, dict):
            continue
        if ids(row.get("answers"), len(subs)) & covered:
            useful += 1
        if ids(row.get("supported_by"), len(passages)):
            supported += 1

    return {
        "completeness": len(covered) / len(subs),
        "conciseness": min(useful, len(claims)) / len(claims),
        "verifiability": min(supported, len(claims)) / len(claims),
        "n_sub_questions": len(subs),
        "n_claims": len(claims),
    }


def context_of(run, items) -> list[Candidate]:
    config = run.config_json
    chunks, papers, _ = snapshots.get_pool(run.query, config.get("pool_size", 100), client)
    by_id = {c.id: c for c in build(chunks, papers, RunConfig(**config))}
    used = sorted((i for i in items if i.in_context), key=lambda i: i.fair_rank)
    return [by_id[i.candidate_id] for i in used if i.candidate_id in by_id]


def save(run_id: str, scores: dict, model: str) -> RunQuality:
    row = RunQuality(run_id=run_id, judge_model=model, **scores)
    repo.save_quality(row)
    return row


def for_run(run_id: str, llm) -> RunQuality | None:
    run, items = repo.get_run(run_id)
    if run is None:
        return None
    cached = repo.quality_for(run_id)
    if cached is not None:
        return cached
    scores = evaluate(run.query, run.answer, context_of(run, items), llm, settings.judge_model)
    return save(run_id, scores, settings.judge_model)
