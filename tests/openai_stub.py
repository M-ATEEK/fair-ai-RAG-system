import json
import re

import httpx


def answer_for(prompt: str) -> str:
    k = len(re.findall(r"^\[(\d+)\] ", prompt, flags=re.MULTILINE))
    if k == 0:
        return "No sources were available, so this answer comes from general knowledge."
    return " ".join(f"Passage {i} supports this point [{i}]." for i in range(1, k + 1))


def grades_for(prompt: str) -> str:
    ids = re.findall(r'"id": "([^"]+)"', prompt)
    cut = max(1, round(len(ids) * 0.3))
    grades = [{"id": i, "grade": 3 if n < cut else 1} for n, i in enumerate(ids)]
    return json.dumps({"grades": grades})


def score_for(prompt: str) -> str:
    cited = len(set(re.findall(r"\[(\d+)\]", prompt)))
    return json.dumps({"score": min(5, 3 + 0.2 * cited), "reason": "stub"})


def split_for(prompt: str) -> str:
    data = json.loads(prompt)
    claims = [s.strip() for s in data["answer"].split(".") if s.strip()]
    return json.dumps({"sub_questions": [data["question"], "what are the risks"], "claims": claims})


def check_for(prompt: str) -> str:
    data = json.loads(prompt)
    n_passages = len(data["passages"])
    rows = []
    for c in data["claims"]:
        supported = [c["id"]] if c["id"] <= n_passages else []
        rows.append({"id": c["id"], "answers": [1], "supported_by": supported})
    return json.dumps({"claims": rows, "covered": [1]})


def chunk(model: str, content: str | None, finish: str | None = None) -> str:
    delta = {"content": content} if content is not None else {}
    data = {
        "id": "chatcmpl-stub",
        "object": "chat.completion.chunk",
        "created": 0,
        "model": model,
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
    }
    return f"data: {json.dumps(data)}\n\n"


def chat_completion(request: httpx.Request) -> httpx.Response:
    body = json.loads(request.content)
    system = body["messages"][0]["content"].lower()
    prompt = body["messages"][-1]["content"]
    if "grade how useful" in system:
        text = grades_for(prompt)
    elif "split the question" in system:
        text = split_for(prompt)
    elif "numbered sub-questions" in system:
        text = check_for(prompt)
    elif "score 1 to 5" in system:
        text = score_for(prompt)
    else:
        text = answer_for(prompt)

    if body.get("stream"):
        pieces = [chunk(body["model"], w + " ") for w in text.split(" ")]
        pieces.append(chunk(body["model"], None, "stop"))
        pieces.append("data: [DONE]\n\n")
        return httpx.Response(
            200, headers={"content-type": "text/event-stream"}, content="".join(pieces)
        )
    return httpx.Response(
        200,
        json={
            "id": "chatcmpl-stub",
            "object": "chat.completion",
            "created": 0,
            "model": body["model"],
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": text},
                    "finish_reason": "stop",
                }
            ],
        },
    )
