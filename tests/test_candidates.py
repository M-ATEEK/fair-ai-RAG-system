import pytest
from pydantic import ValidationError

from app.config import RunConfig, resolve
from app.retrieval.candidates import build
from tests.conftest import fixture_pool


def test_fixture_facts():
    chunks, _ = fixture_pool()
    assert len(chunks) == 100
    assert len({c.document_id for c in chunks}) == 47
    assert len({c.content.strip() for c in chunks}) == 79


def test_dedup_and_document_unit():
    chunks, papers = fixture_pool()
    as_chunks = build(chunks, papers, RunConfig(candidate_unit="chunk"))
    as_docs = build(chunks, papers, RunConfig(candidate_unit="document"))
    raw = build(chunks, papers, RunConfig(candidate_unit="chunk", dedup="off"))
    all_docs = build(chunks, papers, RunConfig(candidate_unit="document", dedup="off"))
    assert len(as_chunks) == 79
    assert len(raw) == 100
    assert len(all_docs) == 47
    # ten papers only have chunks whose text also appears under another paper
    assert len(as_docs) == 37
    assert as_docs[0].id == "doc:1482" and as_docs[0].original_rank == 1
    assert all(c.score >= 0 for c in as_docs)


def test_provider_keys():
    chunks, papers = fixture_pool()
    by_author = build(chunks, papers, RunConfig(provider_key="first_author"))
    by_doc = build(chunks, papers, RunConfig(provider_key="document"))
    assert by_author[0].provider == "zain jafar"
    assert by_doc[0].provider == "1482"


def test_resolve_presets_and_hash():
    base = resolve("baseline")
    fair = resolve("fair", {"alpha": 3})
    assert base.strategy == "deterministic"
    assert fair.alpha == 3 and fair.strategy == "plackett_luce"
    assert fair.hash() != resolve("fair").hash()
    assert resolve("fair").hash() == resolve("fair").hash()
    with pytest.raises(ValueError):
        resolve("nope")
    with pytest.raises(ValidationError):
        RunConfig(alpha=99)
