from datetime import UTC, datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.ledger.db import Base


def now():
    return datetime.now(UTC)


class Run(Base):
    __tablename__ = "runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    query: Mapped[str] = mapped_column(Text)
    query_key: Mapped[str] = mapped_column(String(500), index=True)
    session_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    config_json: Mapped[dict] = mapped_column(JSON)
    config_hash: Mapped[str] = mapped_column(String(12), index=True)
    preset: Mapped[str | None] = mapped_column(String(50), nullable=True)
    seed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    answer: Mapped[str] = mapped_column(Text)
    model: Mapped[str] = mapped_column(String(100))
    rank_ms: Mapped[float] = mapped_column(Float, default=0)
    total_ms: Mapped[float] = mapped_column(Float, default=0)
    from_snapshot: Mapped[bool] = mapped_column(Boolean, default=False)
    source: Mapped[str] = mapped_column(String(20), default="api")
    experiment_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    config_label: Mapped[str | None] = mapped_column(String(100), nullable=True)


class RunItem(Base):
    __tablename__ = "run_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), index=True)
    candidate_id: Mapped[str] = mapped_column(String(50))
    document_id: Mapped[int] = mapped_column(Integer)
    chunk_id: Mapped[str] = mapped_column(String(50))
    provider: Mapped[str] = mapped_column(String(300))
    score: Mapped[float] = mapped_column(Float)
    original_rank: Mapped[int] = mapped_column(Integer)
    fair_rank: Mapped[int] = mapped_column(Integer)
    in_context: Mapped[bool] = mapped_column(Boolean)
    cited: Mapped[bool] = mapped_column(Boolean, default=False)
    entailed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)


class Experiment(Base):
    __tablename__ = "experiments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    queries_json: Mapped[list] = mapped_column(JSON)
    grid_json: Mapped[list] = mapped_column(JSON)
    n_rank_samples: Mapped[int] = mapped_column(Integer, default=100)
    n_gen: Mapped[int] = mapped_column(Integer, default=0)
    generate: Mapped[bool] = mapped_column(Boolean, default=False)
    done_queries: Mapped[int] = mapped_column(Integer, default=0)
    git_commit: Mapped[str] = mapped_column(String(40), default="unknown")
    judge_model: Mapped[str] = mapped_column(String(100), default="")
    error: Mapped[str | None] = mapped_column(Text, nullable=True)


class ExperimentResult(Base):
    __tablename__ = "experiment_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    experiment_id: Mapped[str] = mapped_column(ForeignKey("experiments.id"), index=True)
    query: Mapped[str] = mapped_column(Text)
    config_label: Mapped[str] = mapped_column(String(100))
    config_hash: Mapped[str] = mapped_column(String(12))
    metric: Mapped[str] = mapped_column(String(50))
    value: Mapped[float] = mapped_column(Float)


class Label(Base):
    __tablename__ = "labels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    query_key: Mapped[str] = mapped_column(String(500), index=True)
    query: Mapped[str] = mapped_column(Text)
    candidate_id: Mapped[str] = mapped_column(String(50))
    document_id: Mapped[int] = mapped_column(Integer)
    grade: Mapped[int] = mapped_column(Integer)
    useful: Mapped[bool] = mapped_column(Boolean)
    judge_model: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class RunQuality(Base):
    __tablename__ = "run_quality"

    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), primary_key=True)
    completeness: Mapped[float] = mapped_column(Float)
    conciseness: Mapped[float] = mapped_column(Float)
    verifiability: Mapped[float] = mapped_column(Float)
    n_sub_questions: Mapped[int] = mapped_column(Integer)
    n_claims: Mapped[int] = mapped_column(Integer)
    judge_model: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
