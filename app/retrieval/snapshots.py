import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from app.errors import UpstreamError
from app.retrieval.upstream import UpstreamClient
from app.schemas.common import PaperMeta, RawChunk
from app.settings import settings


def pool_path(query: str, pool_size: int) -> Path:
    key = hashlib.sha1(f"{query.strip().lower()}|{pool_size}".encode()).hexdigest()[:16]
    return Path(settings.snapshot_dir) / f"{key}.json"


def load_pool(query: str, pool_size: int) -> dict | None:
    path = pool_path(query, pool_size)
    if not path.exists():
        return None
    return json.loads(path.read_text())


def save_pool(query: str, pool_size: int, chunks: list[RawChunk], papers: dict[int, PaperMeta]):
    path = pool_path(query, pool_size)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "query": query,
                "pool_size": pool_size,
                "fetched_at": datetime.now(UTC).isoformat(),
                "chunks": [c.model_dump() for c in chunks],
                "papers": {str(k): v.model_dump() for k, v in papers.items()},
            }
        )
    )


def paper_cached(document_id: int, client: UpstreamClient) -> PaperMeta:
    path = Path(settings.snapshot_dir) / "papers" / f"{document_id}.json"
    if path.exists():
        return PaperMeta(**json.loads(path.read_text()))
    meta = client.paper(document_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(meta.model_dump()))
    return meta


def get_pool(query: str, pool_size: int, client: UpstreamClient):
    stored = load_pool(query, pool_size)
    if stored:
        chunks = [RawChunk(**c) for c in stored["chunks"]]
        papers = {int(k): PaperMeta(**v) for k, v in stored["papers"].items()}
        return chunks, papers, True
    try:
        chunks = client.search(query, pool_size)
        papers = {}
        for doc_id in {c.document_id for c in chunks}:
            papers[doc_id] = paper_cached(doc_id, client)
    except UpstreamError:
        fallback = smaller_snapshot(query, pool_size)
        if fallback is None:
            raise
        chunks = [RawChunk(**c) for c in fallback["chunks"]]
        papers = {int(k): PaperMeta(**v) for k, v in fallback["papers"].items()}
        return chunks, papers, True
    save_pool(query, pool_size, chunks, papers)
    return chunks, papers, False


def smaller_snapshot(query: str, pool_size: int) -> dict | None:
    for size in range(pool_size - 1, 4, -1):
        stored = load_pool(query, size)
        if stored:
            return stored
    return None
