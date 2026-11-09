from pydantic import BaseModel


class RawChunk(BaseModel):
    document_id: int
    chunk_id: str
    content: str
    relevance_score: float
    chunk_index: int = 0
    filename: str | None = None


class PaperMeta(BaseModel):
    document_id: int
    title: str
    authors: list[str] = []
    venue: str | None = None
    year: int | None = None
    doi: str | None = None


class Candidate(BaseModel):
    id: str
    document_id: int
    chunk_id: str
    text: str
    score: float
    original_rank: int
    provider: str
    paper: PaperMeta


class RankedItem(BaseModel):
    candidate: Candidate
    fair_rank: int
    in_context: bool
