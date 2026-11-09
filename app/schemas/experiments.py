from datetime import datetime

from pydantic import BaseModel, Field


class ExperimentCreate(BaseModel):
    name: str = Field(..., max_length=200)
    queries: list[str] | None = Field(None, description="Omit to use the default query set.")
    grid: list[dict] | None = Field(
        None, description="Config overrides with a label each; one must be labelled baseline."
    )
    config_file: str = Field("alpha_sweep", description="Grid file under app/eval/configs.")
    n_rank_samples: int = Field(100, ge=10, le=1000)
    n_gen: int = Field(0, ge=0, le=20, description="Generated answers per config and query.")
    generate: bool = False


class ExperimentStatus(BaseModel):
    id: str
    name: str
    status: str
    created_at: datetime
    finished_at: datetime | None
    done_queries: int
    total_queries: int
    n_rank_samples: int
    n_gen: int
    generate: bool
    git_commit: str
    error: str | None


class ResultRow(BaseModel):
    query: str
    config_label: str
    config_hash: str
    metric: str
    value: float
