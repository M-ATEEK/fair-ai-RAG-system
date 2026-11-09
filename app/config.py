import hashlib
import json
from typing import Literal

from pydantic import BaseModel, Field

from app.settings import settings


class RunConfig(BaseModel):
    pool_size: int = Field(100, ge=5, le=100, description="Chunks requested from the search API.")
    dedup: Literal["off", "exact"] = Field(
        "exact", description="Drop chunks whose text is identical to an earlier one."
    )
    candidate_unit: Literal["chunk", "document"] = Field(
        "document", description="document keeps only the best chunk of each paper."
    )
    provider_key: Literal["document", "first_author", "venue"] = Field(
        "document", description="Grouping used when exposure is aggregated per provider."
    )
    strategy: Literal["deterministic", "plackett_luce"] = Field(
        "plackett_luce",
        description="deterministic sorts by score; plackett_luce samples a ranking.",
    )
    alpha: float = Field(
        2.0, ge=0, le=16, description="Fairness dial. 0 is uniform, large values are deterministic."
    )
    score_norm: Literal["minmax_1_2", "minmax_0_1", "zscore"] = Field(
        "minmax_1_2", description="Score normalisation applied before sampling."
    )
    seed: int | None = Field(None, description="Seed for the sampler. Omit for a fresh draw.")
    top_k: int = Field(5, ge=1, le=20, description="Passages sent to the LLM.")
    model: str = Field(settings.openai_model, description="Generator model name.")
    temperature: float = Field(0.7, ge=0, le=2)
    max_tokens: int = Field(500, ge=50, le=4000)
    prompt_variant: Literal["teacher", "cite_if_used"] = Field(
        "teacher", description="teacher forces every passage to be cited once."
    )
    attribution: Literal["citations", "nli"] = Field(
        "citations", description="nli also checks entailment with a local model."
    )

    def hash(self) -> str:
        raw = json.dumps(self.model_dump(mode="json"), sort_keys=True)
        return hashlib.sha1(raw.encode()).hexdigest()[:12]


PRESETS: dict[str, dict] = {
    "baseline": {"strategy": "deterministic"},
    "fair": {"strategy": "plackett_luce", "alpha": 2.0},
    "uniform": {"strategy": "plackett_luce", "alpha": 0.0},
    "demo": {"strategy": "plackett_luce", "alpha": 2.0, "temperature": 0.7},
}


def resolve(preset: str | None = None, override: dict | None = None) -> RunConfig:
    name = preset or settings.default_preset
    if name not in PRESETS:
        raise ValueError(f"unknown preset {name}")
    values = dict(PRESETS[name])
    values.update({k: v for k, v in (override or {}).items() if v is not None})
    return RunConfig(**values)
