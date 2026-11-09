import json

import httpx

from app.errors import UpstreamError
from app.schemas.common import PaperMeta, RawChunk


class UpstreamClient:
    def __init__(self, base_url: str, timeout: float = 20):
        self.http = httpx.Client(base_url=base_url, timeout=timeout)

    def search(self, query: str, max_results: int = 100) -> list[RawChunk]:
        data = self._get("/documents/search/semantic", {"query": query, "max_results": max_results})
        try:
            return [RawChunk(**hit) for hit in data["results"]]
        except (KeyError, TypeError, ValueError) as exc:
            raise UpstreamError(f"unexpected search response: {exc}")

    def paper(self, document_id: int) -> PaperMeta:
        return self.paper_from(document_id, self._get(f"/documents/{document_id}"))

    def paper_from(self, document_id: int, data: dict) -> PaperMeta:
        # upstream stores document_metadata as a JSON string, sometimes empty
        try:
            meta = json.loads(data.get("document_metadata") or "{}")
        except ValueError:
            meta = {}
        title = meta.get("title") or data.get("original_filename") or f"document {document_id}"
        if isinstance(title, list):
            title = title[0] if title else f"document {document_id}"
        return PaperMeta(
            document_id=document_id,
            title=title,
            authors=[
                a
                for a in meta.get("crossrefauthors") or meta.get("s2orcauthors") or []
                if a.strip()
            ],
            venue=meta.get("venue") or None,
            year=meta.get("year") or None,
            doi=meta.get("doi") or None,
        )

    def _get(self, path: str, params: dict | None = None) -> dict:
        last = None
        for _ in range(2):
            try:
                r = self.http.get(path, params=params)
                if r.status_code < 500:
                    break
                last = f"status {r.status_code}"
            except httpx.HTTPError as exc:
                last = exc.__class__.__name__
        else:
            raise UpstreamError(last or "no response")
        if r.status_code != 200:
            raise UpstreamError(f"status {r.status_code} for {path}")
        return r.json()
