from pathlib import Path

import yaml
from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Query

from app.ledger import repo
from app.schemas.experiments import ExperimentCreate, ExperimentStatus, ResultRow
from app.services import experiments
from app.settings import settings

router = APIRouter(prefix="/experiments", tags=["experiments"])
EVAL_DIR = Path(__file__).resolve().parent.parent / "eval"


def require_admin(x_admin_token: str | None = Header(None)):
    if settings.admin_token and x_admin_token != settings.admin_token:
        raise HTTPException(401, "admin token required")


def load_queries() -> list[str]:
    return yaml.safe_load((EVAL_DIR / "queries.yaml").read_text())["queries"]


def load_grid(name: str) -> list[dict]:
    path = EVAL_DIR / "configs" / f"{name}.yaml"
    if not path.exists():
        raise HTTPException(422, f"unknown config file {name}")
    return yaml.safe_load(path.read_text())["grid"]


def status_of(exp) -> ExperimentStatus:
    return ExperimentStatus(
        id=exp.id,
        name=exp.name,
        status=exp.status,
        created_at=exp.created_at,
        finished_at=exp.finished_at,
        done_queries=exp.done_queries,
        total_queries=len(exp.queries_json),
        n_rank_samples=exp.n_rank_samples,
        n_gen=exp.n_gen,
        generate=exp.generate,
        git_commit=exp.git_commit,
        error=exp.error,
    )


@router.post(
    "",
    summary="Start a repeated-query experiment",
    status_code=202,
    response_model=ExperimentStatus,
    responses={401: {"description": "admin token missing"}, 422: {"description": "bad grid"}},
)
def start(
    req: ExperimentCreate,
    background: BackgroundTasks,
    x_admin_token: str | None = Header(None),
):
    require_admin(x_admin_token)
    grid = req.grid or load_grid(req.config_file)
    queries = req.queries or load_queries()
    try:
        exp = experiments.create(
            req.name, queries, grid, req.n_rank_samples, req.n_gen, req.generate
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    background.add_task(experiments.run_experiment, exp.id)
    return status_of(exp)


@router.get("", summary="List experiments", response_model=list[ExperimentStatus])
def list_all():
    return [status_of(e) for e in repo.list_experiments()]


@router.post(
    "/{experiment_id}/resume",
    summary="Continue a partial or failed experiment",
    description="Runs only the queries that have no results yet, with the same grid and settings.",
    status_code=202,
    response_model=ExperimentStatus,
    responses={401: {"description": "admin token missing"}, 409: {"description": "still running"}},
)
def resume(
    experiment_id: str, background: BackgroundTasks, x_admin_token: str | None = Header(None)
):
    require_admin(x_admin_token)
    exp = repo.get_experiment(experiment_id)
    if exp is None:
        raise HTTPException(404, "experiment not found")
    if exp.status in ("pending", "running"):
        raise HTTPException(409, "experiment is still running")
    background.add_task(experiments.run_experiment, exp.id)
    return status_of(exp)


@router.get("/{experiment_id}", summary="Experiment status", response_model=ExperimentStatus)
def get_one(experiment_id: str):
    exp = repo.get_experiment(experiment_id)
    if exp is None:
        raise HTTPException(404, "experiment not found")
    return status_of(exp)


@router.get("/{experiment_id}/results", summary="Raw metric rows", response_model=list[ResultRow])
def results(experiment_id: str):
    if repo.get_experiment(experiment_id) is None:
        raise HTTPException(404, "experiment not found")
    return [
        ResultRow(
            query=r.query,
            config_label=r.config_label,
            config_hash=r.config_hash,
            metric=r.metric,
            value=r.value,
        )
        for r in repo.results_for(experiment_id)
    ]


@router.get(
    "/{experiment_id}/summary",
    summary="Means, paired tests and the recommended alpha",
    description="Per config: mean of every metric over queries. Per non-baseline config: paired "
    "Wilcoxon p (Holm-corrected for EE-D and EAE-D), bootstrap CI of the mean difference, and the "
    "four validation gates. recommended_alpha is the smallest alpha passing every applicable gate.",
)
def summary(
    experiment_id: str,
    margin: float = Query(
        0.3, ge=0, le=4, description="Non-inferiority margin on the 1-5 EU scale."
    ),
):
    if repo.get_experiment(experiment_id) is None:
        raise HTTPException(404, "experiment not found")
    return experiments.summarise(experiment_id, margin)
