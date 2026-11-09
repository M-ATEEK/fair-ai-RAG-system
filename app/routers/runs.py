from fastapi import APIRouter, HTTPException

from app.generation.llm import get_llm
from app.ledger import repo
from app.services import quality

router = APIRouter(prefix="/runs", tags=["runs"])


@router.get(
    "/{run_id}", summary="Full trace of one answer", responses={404: {"description": "unknown run"}}
)
def get_run(run_id: str):
    run, items = repo.get_run(run_id)
    if run is None:
        raise HTTPException(404, "run not found")
    return {
        "run_id": run.id,
        "created_at": run.created_at,
        "query": run.query,
        "session_id": run.session_id,
        "preset": run.preset,
        "config": run.config_json,
        "config_hash": run.config_hash,
        "seed": run.seed,
        "answer": run.answer,
        "model": run.model,
        "rank_ms": run.rank_ms,
        "total_ms": run.total_ms,
        "from_snapshot": run.from_snapshot,
        "source": run.source,
        "experiment_id": run.experiment_id,
        "items": [repo.item_dict(i) for i in items],
        "quality": repo.quality_dict(repo.quality_for(run.id)),
    }


@router.post(
    "/{run_id}/quality",
    summary="Completeness, conciseness and verifiability of the answer",
    description="Scored once by the judge model and cached. Completeness is the share of "
    "sub-questions the answer covers, conciseness the share of claims that help cover one, "
    "verifiability the share of claims supported by a passage in the context.",
    responses={404: {"description": "unknown run"}, 504: {"description": "judge failed"}},
)
def score_run(run_id: str):
    row = quality.for_run(run_id, get_llm())
    if row is None:
        raise HTTPException(404, "run not found")
    return repo.quality_dict(row)
