from pydantic import BaseModel, Field

from app.config import RunConfig


class RankPreviewRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    preset: str | None = None
    config: dict | None = None
    n_samples: int = Field(100, ge=1, le=1000, description="Sampled rankings used for the metrics.")


class RankedRow(BaseModel):
    id: str
    document_id: int
    title: str
    provider: str
    score: float
    original_rank: int
    fair_rank: int
    in_context: bool
    inclusion_rate: float = Field(description="Share of samples where the item was in the top k.")


class RankPreviewResponse(BaseModel):
    query: str
    config: RunConfig
    config_hash: str
    seed: int | None
    rank_ms: float
    from_snapshot: bool
    ranked: list[RankedRow]
    metrics: dict
