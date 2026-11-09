from fastapi import APIRouter, Query

from app.ledger import repo
from app.services.exposure import exposure_for

router = APIRouter(prefix="/exposure", tags=["exposure"])


@router.get(
    "",
    summary="Per-provider exposure for a query from the ledger",
    description="Aggregates every stored run of the query: how often each provider reached the "
    "context, how often it was cited, and the EE-D / EAE-D of those runs.",
)
def exposure(
    query: str = Query(..., min_length=1),
    config_hash: str | None = Query(None, description="Only runs with this config hash."),
    experiment_id: str | None = Query(None),
):
    return exposure_for(query, config_hash, experiment_id)


@router.get("/queries", summary="Queries seen so far and their run counts")
def queries():
    return repo.queries_seen()
