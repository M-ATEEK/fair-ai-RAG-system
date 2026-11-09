from app.errors import GenerationError
from app.generation.openai_llm import OpenAILLM
from app.settings import settings


def get_llm() -> OpenAILLM:
    if not settings.openai_api_key:
        raise GenerationError("OPENAI_API_KEY is not set")
    return OpenAILLM(settings.openai_api_key, settings.openai_model, settings.openai_base_url)
