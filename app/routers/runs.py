from fastapi import APIRouter, HTTPException

from app.ledger import repo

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
    }
