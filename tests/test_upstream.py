import httpx
import pytest
import respx

from app.errors import UpstreamError
from app.retrieval.upstream import UpstreamClient
from tests.conftest import load_fixture

BASE = "http://upstream.test"


@respx.mock
def test_search_and_paper_only_touch_the_two_read_endpoints():
    search = respx.get(f"{BASE}/documents/search/semantic").mock(
        return_value=httpx.Response(200, json=load_fixture("search_social_media.json"))
    )
    paper = respx.get(f"{BASE}/documents/1482").mock(
        return_value=httpx.Response(200, json=load_fixture("doc_1482.json"))
    )
    client = UpstreamClient(BASE)
    chunks = client.search("social media and mental health", 100)
    meta = client.paper(1482)

    assert len(chunks) == 100
    assert chunks[0].chunk_id == "1482_10"
    assert meta.title.startswith("Social media for public health")
    assert meta.authors[0] == "Zain Jafar"
    assert meta.year == 2023
    assert search.called and paper.called
    for call in respx.calls:
        assert call.request.method == "GET"
        assert call.request.url.path.startswith(("/documents/search/semantic", "/documents/"))


@respx.mock
def test_search_retries_then_raises():
    route = respx.get(f"{BASE}/documents/search/semantic").mock(return_value=httpx.Response(500))
    with pytest.raises(UpstreamError):
        UpstreamClient(BASE).search("x", 10)
    assert route.call_count == 2


@respx.mock
def test_bad_shape_is_an_upstream_error():
    respx.get(f"{BASE}/documents/search/semantic").mock(
        return_value=httpx.Response(200, json={"results": [{"nope": 1}]})
    )
    with pytest.raises(UpstreamError):
        UpstreamClient(BASE).search("x", 10)


def test_paper_tolerates_missing_metadata():
    meta = UpstreamClient(BASE).paper_from(
        7, {"original_filename": "7.txt", "document_metadata": None}
    )
    assert meta.title == "7.txt"
    assert meta.authors == []
