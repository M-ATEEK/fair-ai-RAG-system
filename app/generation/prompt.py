from app.schemas.common import Candidate

TEACHER_PROMPT = """You are a helpful AI assistant that answers questions based on provided context from documents.

Instructions:
1. Ground your answer in the provided context, aiming for accuracy and full coverage of what the sources support.
2. Limit your answer no more than 80 words.
3. Wherever the passage contains in-text author names, replace them with the provided authors.
4. Cite every passage exactly once — each [N] from the context list must appear in the answer one time, no more and no less.
5. Place each citation marker [N] directly in the sentence it supports and before a dot "." .
6. If no context is provided, answer from general knowledge and clearly disclose that no sources were available.

Context will be provided in the following format:
[CONTEXT]
[1] {passage text}
[2] {passage text}
...
[N] {passage text}
[/CONTEXT]

Always maintain a helpful and professional tone."""

CITE_IF_USED = (
    "4. Cite a passage only if you used it, with its [N] marker. Leave unused passages uncited."
)


def author_tag(candidate: Candidate) -> str:
    paper = candidate.paper
    year = str(paper.year) if paper.year else "n.d."
    authors = [a for a in paper.authors if a.strip()]
    if not authors:
        return f"(Unknown, {year})"
    surname = authors[0].split()[-1]
    if len(authors) > 1:
        surname += " et al."
    tag = f"({surname}, {year}"
    if paper.venue:
        tag += f", {paper.venue}"
    return tag + ")"


def system_prompt(variant: str) -> str:
    if variant == "cite_if_used":
        lines = TEACHER_PROMPT.splitlines()
        lines = [CITE_IF_USED if line.startswith("4.") else line for line in lines]
        return "\n".join(lines)
    return TEACHER_PROMPT


def build_messages(
    question: str, passages: list[Candidate], variant: str = "teacher"
) -> list[dict]:
    if passages:
        block = "\n".join(
            f"[{i}] {author_tag(c)} {c.text.strip()}" for i, c in enumerate(passages, start=1)
        )
        user = f"[CONTEXT]\n{block}\n[/CONTEXT]\n\nQuestion: {question}"
    else:
        user = f"Question: {question}"
    return [
        {"role": "system", "content": system_prompt(variant)},
        {"role": "user", "content": user},
    ]
