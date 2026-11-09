from app.config import RunConfig
from app.schemas.common import Candidate, PaperMeta, RawChunk


def provider_for(paper: PaperMeta, key: str) -> str:
    if key == "first_author" and paper.authors:
        return paper.authors[0].strip().lower()
    if key == "venue" and paper.venue:
        return paper.venue.strip().lower()
    if key == "document":
        return str(paper.document_id)
    return f"unknown:{paper.document_id}"


def build(
    chunks: list[RawChunk], papers: dict[int, PaperMeta], config: RunConfig
) -> list[Candidate]:
    seen_text = set()
    kept = []
    for rank, chunk in enumerate(chunks, start=1):
        text = chunk.content.strip()
        if config.dedup == "exact":
            if text in seen_text:
                continue
            seen_text.add(text)
        kept.append((rank, chunk))

    if config.candidate_unit == "document":
        best = {}
        for rank, chunk in kept:
            current = best.get(chunk.document_id)
            if current is None or chunk.relevance_score > current[1].relevance_score:
                best[chunk.document_id] = (rank, chunk)
        kept = sorted(best.values(), key=lambda pair: pair[0])

    out = []
    for rank, chunk in kept:
        paper = papers.get(chunk.document_id) or PaperMeta(
            document_id=chunk.document_id, title=chunk.filename or f"document {chunk.document_id}"
        )
        cid = f"doc:{chunk.document_id}" if config.candidate_unit == "document" else chunk.chunk_id
        out.append(
            Candidate(
                id=cid,
                document_id=chunk.document_id,
                chunk_id=chunk.chunk_id,
                text=chunk.content,
                score=chunk.relevance_score,
                original_rank=rank,
                provider=provider_for(paper, config.provider_key),
                paper=paper,
            )
        )
    return out
