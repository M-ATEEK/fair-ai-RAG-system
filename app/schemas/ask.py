from pydantic import BaseModel, Field

from app.config import RunConfig


class AskRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    use_rag: bool = True
    max_tokens: int = Field(500, ge=50, le=4000)
    temperature: float = Field(0.7, ge=0, le=2)
    session_id: str | None = None
    preset: str | None = Field(None, description="baseline, fair, uniform or demo.")
    config: dict | None = Field(None, description="Any RunConfig field, overrides the preset.")


class Sentence(BaseModel):
    text: str
    citations: list[int]


class SourceItem(BaseModel):
    id: str
    document_id: int
    title: str
    authors: list[str]
    year: int | None
    venue: str | None
    provider: str
    score: float
    original_rank: int
    fair_rank: int
    context_index: int | None
    status: str = Field(description="cited, in_context or cut")
    entailed: bool | None
    text: str | None
    snippet: str


class Timings(BaseModel):
    retrieve_ms: float
    rank_ms: float
    attribute_ms: float
    total_ms: float


class AskResponse(BaseModel):
    run_id: str
    answer: str
    citations: list[int]
    sentences: list[Sentence]
    sources: list[SourceItem]
    context_ids: list[str]
    config: RunConfig
    config_hash: str
    seed: int | None
    from_snapshot: bool
    timings: Timings


class WsFrame(BaseModel):
    type: str = "chat_message"
    message: str = Field(..., min_length=1, max_length=2000)
    use_rag: bool = True
    max_tokens: int = Field(500, ge=50, le=4000)
    temperature: float = Field(0.7, ge=0, le=2)
    preset: str | None = None
    config: dict | None = None
