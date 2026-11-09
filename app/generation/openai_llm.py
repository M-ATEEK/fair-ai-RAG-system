import json

from openai import OpenAI, OpenAIError

from app.errors import GenerationError

DEFAULT_BASE_URL = "https://api.openai.com/v1"


class OpenAILLM:
    def __init__(self, api_key: str, model: str, base_url: str = ""):
        self.client = OpenAI(api_key=api_key, base_url=base_url or DEFAULT_BASE_URL, timeout=60)
        self.model = model

    def complete(self, messages, temperature=0.7, max_tokens=500, model=None) -> str:
        try:
            r = self.client.chat.completions.create(
                model=model or self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        except OpenAIError as exc:
            raise GenerationError(str(exc))
        return r.choices[0].message.content or ""

    def stream(self, messages, temperature=0.7, max_tokens=500, model=None):
        try:
            chunks = self.client.chat.completions.create(
                model=model or self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )
            for chunk in chunks:
                piece = chunk.choices[0].delta.content if chunk.choices else None
                if piece:
                    yield piece
        except OpenAIError as exc:
            raise GenerationError(str(exc))

    def json(self, messages, model=None) -> dict:
        text = self.complete(messages, temperature=0, max_tokens=2000, model=model)
        text = text.strip().removeprefix("```json").removesuffix("```").strip()
        try:
            return json.loads(text)
        except ValueError:
            raise GenerationError("judge did not return json")
