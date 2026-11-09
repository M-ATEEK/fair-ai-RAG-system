import json

from app.ledger import repo
from app.ledger.models import Label
from app.schemas.common import Candidate

GRADE_PROMPT = (
    "Grade how useful each passage is for answering the question: "
    "0 irrelevant, 1 tangential, 2 useful, 3 essential. "
    'Reply with JSON only, shaped as {"grades": [{"id": "...", "grade": 0}]}.'
)


def get_labels(
    question: str, candidates: list[Candidate], llm, judge_model: str
) -> dict[str, bool]:
    cached = repo.labels_for(question, judge_model)
    missing = [c for c in candidates if c.id not in cached]
    for start in range(0, len(missing), 10):
        batch = missing[start : start + 10]
        payload = {
            "question": question,
            "passages": [{"id": c.id, "text": c.text[:1500]} for c in batch],
        }
        messages = [
            {"role": "system", "content": GRADE_PROMPT},
            {"role": "user", "content": json.dumps(payload, indent=1)},
        ]
        data = llm.json(messages, model=judge_model)
        grades = {g["id"]: int(g["grade"]) for g in data.get("grades", [])}
        rows = []
        for c in batch:
            grade = max(0, min(3, grades.get(c.id, 0)))
            rows.append(
                Label(
                    query_key=repo.query_key(question),
                    query=question,
                    candidate_id=c.id,
                    document_id=c.document_id,
                    grade=grade,
                    useful=grade >= 2,
                    judge_model=judge_model,
                )
            )
        repo.save_labels(rows)
        cached.update({r.candidate_id: r for r in rows})
    return {c.id: cached[c.id].useful for c in candidates}
