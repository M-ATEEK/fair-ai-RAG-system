import httpx
from fastapi import APIRouter

from app.ledger import repo
from app.settings import settings

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", summary="Liveness check")
def health():
    return {"status": "ok"}


@router.get("/detailed", summary="Upstream, LLM, database and ranking latency")
def detailed():
    try:
        r = httpx.get(f"{settings.upstream_base_url}/health/", timeout=3)
        upstream = "ok" if r.status_code == 200 else f"status {r.status_code}"
    except httpx.HTTPError as exc:
        upstream = f"unreachable: {exc.__class__.__name__}"
    return {
        "status": "ok",
        "version": "0.1.0",
        "git_commit": settings.git_commit,
        "upstream": upstream,
        "llm": "ready" if settings.openai_api_key else "OPENAI_API_KEY not set",
        "generator_model": settings.openai_model,
        "judge_model": settings.judge_model,
        "nli_enabled": settings.nli_enabled,
        "database": repo.ping(),
        "rank_ms_p95": repo.rank_ms_p95(limit=200),
    }
