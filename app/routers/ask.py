from fastapi import APIRouter, Body, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from pydantic import ValidationError

from app.attribution.nli import get_checker
from app.config import resolve
from app.errors import GenerationError, UpstreamError
from app.generation.llm import get_llm
from app.schemas.ask import AskRequest, AskResponse, WsFrame
from app.services.ask import finish, prepare, source_list

router = APIRouter(tags=["chat"])

EXAMPLES = {
    "course": {
        "summary": "The course chat API body, unchanged",
        "value": {
            "message": "social media and mental health",
            "use_rag": True,
            "max_tokens": 1000,
            "temperature": 0.7,
        },
    },
    "fair": {
        "summary": "Fair preset with overrides",
        "value": {
            "message": "What is ADHD?",
            "preset": "fair",
            "config": {"alpha": 1.0, "top_k": 5, "seed": 42},
        },
    },
}

_llm = None
_checker = None


def llm():
    global _llm
    if _llm is None:
        _llm = get_llm()
    return _llm


def checker():
    global _checker
    if _checker is None:
        _checker = get_checker()
    return _checker


def config_for(req) -> object:
    override = dict(req.config or {})
    override.setdefault("max_tokens", req.max_tokens)
    override.setdefault("temperature", req.temperature)
    try:
        return resolve(req.preset, override)
    except (ValueError, ValidationError) as exc:
        raise HTTPException(422, str(exc))


@router.post(
    "/ask",
    summary="Ask a question, get a grounded answer with sources",
    description="Every retrieved source comes back with a status: cited (in context and cited), "
    "in_context (sent to the LLM but not cited) or cut (ranked below top_k and never seen by the LLM).",
    response_model=AskResponse,
    responses={
        422: {"description": "invalid body or config"},
        502: {"description": "search api unavailable and no snapshot"},
        504: {"description": "llm timed out or failed"},
    },
)
def ask(req: AskRequest = Body(openapi_examples=EXAMPLES)):
    config = config_for(req)
    prep = prepare(req.message, config, req.use_rag)
    answer = llm().complete(
        prep.messages,
        temperature=config.temperature,
        max_tokens=config.max_tokens,
        model=config.model,
    )
    return finish(prep, answer, checker=checker(), session_id=req.session_id, preset=req.preset)


@router.websocket("/ask/ws/{session_id}")
async def ask_ws(ws: WebSocket, session_id: str):
    await ws.accept()
    while True:
        try:
            frame = await ws.receive_json()
        except WebSocketDisconnect:
            return
        except ValueError:
            await ws.send_json({"type": "error", "detail": "frame must be json"})
            continue
        try:
            req = WsFrame(**frame)
            config = config_for(req)
        except (ValidationError, HTTPException) as exc:
            await ws.send_json({"type": "error", "detail": str(exc)})
            continue
        try:
            await stream_answer(ws, req, config, session_id)
        except (UpstreamError, GenerationError) as exc:
            await ws.send_json({"type": "error", "detail": str(exc)})


async def stream_answer(ws: WebSocket, req: WsFrame, config, session_id: str):
    prep = await run_in_threadpool(prepare, req.message, config, req.use_rag)
    await ws.send_json(
        {
            "type": "sources",
            "run_id": prep.run_id,
            "context_ids": [i.candidate.id for i in prep.items if i.in_context],
            "sources": source_list(prep.items, set(), {}),
        }
    )
    pieces = []
    tokens = llm().stream(
        prep.messages,
        temperature=config.temperature,
        max_tokens=config.max_tokens,
        model=config.model,
    )
    while True:
        piece = await run_in_threadpool(next, tokens, None)
        if piece is None:
            break
        pieces.append(piece)
        await ws.send_json({"type": "token", "content": piece})
    result = await run_in_threadpool(
        finish, prep, "".join(pieces), checker(), session_id, req.preset, "ws"
    )
    await ws.send_json({"type": "done", **result})
