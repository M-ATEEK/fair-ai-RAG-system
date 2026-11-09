import json

from app.schemas.common import Candidate

JUDGE_PROMPT = (
    "You grade a short answer to a question against the passages it was given. "
    "Score 1 to 5: 5 means grounded in the passages, covers what they support and is clear; "
    "1 means wrong, unsupported or unreadable. "
    'Reply with JSON only, shaped as {"score": 3, "reason": "..."}.'
)


def score_answer(
    question: str, answer: str, passages: list[Candidate], llm, judge_model: str
) -> float:
    payload = {
        "question": question,
        "answer": answer,
        "passages": [{"n": i, "text": c.text[:1500]} for i, c in enumerate(passages, start=1)],
    }
    messages = [
        {"role": "system", "content": JUDGE_PROMPT},
        {"role": "user", "content": json.dumps(payload, indent=1)},
    ]
    data = llm.json(messages, model=judge_model)
    return float(max(1, min(5, data.get("score", 1))))
