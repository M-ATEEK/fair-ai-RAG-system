import json
import os
import tempfile
from pathlib import Path

import httpx
import pytest
import respx

TMP = tempfile.mkdtemp()
os.environ["OPENAI_API_KEY"] = "test-key"
os.environ["SNAPSHOT_DIR"] = f"{TMP}/snapshots"
os.environ["DATABASE_URL"] = f"sqlite:///{TMP}/ledger.db"
os.environ["UPSTREAM_BASE_URL"] = "http://upstream.test"
os.environ["ADMIN_TOKEN"] = ""
os.environ["NLI_ENABLED"] = "false"

from fastapi.testclient import TestClient

from app.main import create_app
from app.retrieval import snapshots
from app.retrieval.upstream import UpstreamClient
from app.schemas.common import PaperMeta, RawChunk
from tests.openai_stub import chat_completion

FIXTURES = Path(__file__).parent / "fixtures"
QUERY = "social media and mental health"


def load_fixture(name):
    return json.loads((FIXTURES / name).read_text())


def fixture_pool():
    chunks = [RawChunk(**hit) for hit in load_fixture("search_social_media.json")["results"]]
    client = UpstreamClient("http://unused")
    papers = {}
    for doc_id in {c.document_id for c in chunks}:
        path = FIXTURES / f"doc_{doc_id}.json"
        if path.exists():
            raw = json.loads(path.read_text())
            papers[doc_id] = client.paper_from(doc_id, raw)
        else:
            papers[doc_id] = PaperMeta(
                document_id=doc_id, title=f"paper {doc_id}", authors=[f"Author {doc_id}"], year=2020
            )
    return chunks, papers


def install_snapshot(query=QUERY, pool_size=100):
    chunks, papers = fixture_pool()
    snapshots.save_pool(query, pool_size, chunks, papers)
    return chunks, papers


@pytest.fixture(autouse=True)
def openai_api():
    with respx.mock(assert_all_called=False) as mock:
        mock.post("https://api.openai.com/v1/chat/completions").mock(side_effect=chat_completion)
        mock.get("http://upstream.test/health/").mock(return_value=httpx.Response(200))
        yield mock


@pytest.fixture(scope="session")
def app():
    return create_app()


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def pool():
    return install_snapshot()
