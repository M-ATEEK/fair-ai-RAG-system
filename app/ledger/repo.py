import numpy as np
from sqlalchemy import select, text

from app.ledger.db import SessionLocal
from app.ledger.models import Experiment, ExperimentResult, Label, Run, RunItem, RunQuality


def query_key(query: str) -> str:
    return " ".join(query.lower().split())


def ping() -> str:
    try:
        with SessionLocal() as s:
            s.execute(text("select 1"))
        return "ok"
    except Exception as exc:
        return f"error: {exc.__class__.__name__}"


def save_run(run: Run, items: list[RunItem]) -> None:
    with SessionLocal() as s:
        s.add(run)
        s.add_all(items)
        s.commit()


def get_run(run_id: str):
    with SessionLocal() as s:
        run = s.get(Run, run_id)
        if run is None:
            return None, []
        items = s.scalars(
            select(RunItem).where(RunItem.run_id == run_id).order_by(RunItem.fair_rank)
        ).all()
        return run, items


def rank_ms_p95(limit: int = 200):
    with SessionLocal() as s:
        values = s.scalars(select(Run.rank_ms).order_by(Run.created_at.desc()).limit(limit)).all()
    if not values:
        return None
    return float(np.percentile(values, 95))


def runs_for_query(query: str, config_hash: str | None = None, experiment_id: str | None = None):
    stmt = select(Run).where(Run.query_key == query_key(query))
    if config_hash:
        stmt = stmt.where(Run.config_hash == config_hash)
    if experiment_id:
        stmt = stmt.where(Run.experiment_id == experiment_id)
    with SessionLocal() as s:
        runs = s.scalars(stmt.order_by(Run.created_at)).all()
        out = []
        for run in runs:
            items = s.scalars(select(RunItem).where(RunItem.run_id == run.id)).all()
            out.append({"run": run, "items": [item_dict(i) for i in items]})
    return out


def save_quality(row: RunQuality) -> None:
    with SessionLocal() as s:
        s.merge(row)
        s.commit()


def quality_for(run_id: str) -> RunQuality | None:
    with SessionLocal() as s:
        return s.get(RunQuality, run_id)


def quality_dict(q: RunQuality | None) -> dict | None:
    if q is None:
        return None
    return {
        "completeness": q.completeness,
        "conciseness": q.conciseness,
        "verifiability": q.verifiability,
        "n_sub_questions": q.n_sub_questions,
        "n_claims": q.n_claims,
        "judge_model": q.judge_model,
    }


def item_dict(i: RunItem) -> dict:
    return {
        "candidate_id": i.candidate_id,
        "document_id": i.document_id,
        "chunk_id": i.chunk_id,
        "provider": i.provider,
        "score": i.score,
        "original_rank": i.original_rank,
        "fair_rank": i.fair_rank,
        "in_context": i.in_context,
        "cited": i.cited,
        "entailed": i.entailed,
    }


def queries_seen():
    with SessionLocal() as s:
        rows = s.execute(
            text("select query, count(*) as n from runs group by query_key order by n desc")
        ).all()
    return [{"query": q, "runs": n} for q, n in rows]


def labels_for(query: str, judge_model: str) -> dict[str, Label]:
    with SessionLocal() as s:
        rows = s.scalars(
            select(Label).where(
                Label.query_key == query_key(query), Label.judge_model == judge_model
            )
        ).all()
    return {row.candidate_id: row for row in rows}


def save_labels(rows: list[Label]) -> None:
    with SessionLocal() as s:
        s.add_all(rows)
        s.commit()


def save_experiment(exp: Experiment) -> None:
    with SessionLocal() as s:
        s.merge(exp)
        s.commit()


def get_experiment(experiment_id: str):
    with SessionLocal() as s:
        return s.get(Experiment, experiment_id)


def list_experiments():
    with SessionLocal() as s:
        return s.scalars(select(Experiment).order_by(Experiment.created_at.desc())).all()


def add_results(rows: list[ExperimentResult]) -> None:
    with SessionLocal() as s:
        s.add_all(rows)
        s.commit()


def results_for(experiment_id: str):
    with SessionLocal() as s:
        return s.scalars(
            select(ExperimentResult).where(ExperimentResult.experiment_id == experiment_id)
        ).all()
