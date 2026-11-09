from app.config import RunConfig
from app.generation.citations import parse_citations, split_sentences
from app.generation.prompt import TEACHER_PROMPT, author_tag, build_messages
from app.retrieval.candidates import build
from app.schemas.common import Candidate, PaperMeta
from tests.conftest import fixture_pool


def test_messages_follow_the_course_format():
    chunks, papers = fixture_pool()
    passages = build(chunks, papers, RunConfig())[:5]
    messages = build_messages("social media and mental health", passages)
    assert messages[0]["content"] == TEACHER_PROMPT
    user = messages[1]["content"]
    assert user.startswith("[CONTEXT]\n[1] (Jafar et al., 2023, Health Promotion Perspectives)")
    assert "[5] " in user and "[6] " not in user
    assert user.endswith("[/CONTEXT]\n\nQuestion: social media and mental health")


def test_cite_if_used_variant_changes_rule_four():
    text = build_messages("q", [], "cite_if_used")[0]["content"]
    assert "Cite a passage only if you used it" in text
    assert "exactly once" not in text


def test_no_context_without_passages():
    assert build_messages("q", [])[1]["content"] == "Question: q"


def test_author_tag_variants():
    chunks, papers = fixture_pool()
    single = build(chunks, papers, RunConfig())[0].model_copy()
    single.paper = single.paper.model_copy(update={"authors": ["Ada Lovelace"], "venue": None})
    assert author_tag(single) == "(Lovelace, 2023)"


def test_author_tag_skips_blank_names():
    paper = PaperMeta(document_id=1, title="t", authors=["", "  ", "Grace Hopper"], year=2020)
    tag = author_tag(
        Candidate(
            id="doc:1",
            document_id=1,
            chunk_id="1_0",
            text="x",
            score=1.0,
            original_rank=1,
            provider="1",
            paper=paper,
        )
    )
    assert tag == "(Hopper, 2020)"


def test_parse_citations():
    assert parse_citations("A [1]. B [2][3]. C [1, 4]. D [9].", k=5) == {1, 2, 3, 4}
    assert parse_citations("no markers", k=5) == set()


def test_split_sentences_keeps_citations():
    parts = split_sentences("First claim [1]. Second claim [2, 3]! Third?", k=5)
    assert [p["citations"] for p in parts] == [[1], [2, 3], []]
