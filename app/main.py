from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.errors import install_handlers
from app.ledger.db import init_db
from app.routers import ask, config, experiments, exposure, health, rank, runs

TAGS = [
    {"name": "chat", "description": "Ask questions, get grounded answers with sources."},
    {"name": "ranking", "description": "Rank without generating; inspect sampled rankings."},
    {"name": "exposure", "description": "Exposure aggregated from the run ledger."},
    {"name": "runs", "description": "Audit trace of single answers."},
    {"name": "experiments", "description": "Repeated-query experiments and statistics."},
    {"name": "config", "description": "Parameter reference and presets."},
    {"name": "health", "description": "Liveness and dependency status."},
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Fair-RAG API",
        version="0.1.0",
        openapi_tags=TAGS,
        lifespan=lifespan,
    )
    install_handlers(app)
    for r in (health, config, rank, ask, runs, exposure, experiments):
        app.include_router(r.router)
    return app


app = create_app()
