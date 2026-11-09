from fastapi import APIRouter, Body, HTTPException

from app.config import resolve
from app.schemas.rank import RankPreviewRequest, RankPreviewResponse
from app.services.preview import rank_preview

router = APIRouter(prefix="/rank", tags=["ranking"])

EXAMPLES = {
    "baseline": {
        "summary": "Deterministic top-k",
        "value": {
            "message": "social media and mental health",
            "preset": "baseline",
            "n_samples": 100,
        },
    },
    "fair": {
        "summary": "Plackett-Luce with alpha 2 and a fixed seed",
        "value": {
            "message": "social media and mental health",
            "preset": "fair",
            "n_samples": 200,
            "config": {"alpha": 2.0, "seed": 7},
        },
    },
}


@router.post(
    "/preview",
    summary="Rank only, no LLM call",
    description="Retrieves the pool, applies the configured ranker once, then draws n_samples "
    "rankings to report inclusion rates and expected exposure metrics.",
    response_model=RankPreviewResponse,
    responses={502: {"description": "search api unavailable"}},
)
def preview(req: RankPreviewRequest = Body(openapi_examples=EXAMPLES)):
    try:
        config = resolve(req.preset, req.config)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    return rank_preview(req.message, config, req.n_samples)
