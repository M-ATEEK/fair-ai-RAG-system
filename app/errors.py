from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class UpstreamError(Exception):
    pass


class GenerationError(Exception):
    pass


def install_handlers(app: FastAPI) -> None:
    @app.exception_handler(UpstreamError)
    def upstream_failed(request: Request, exc: UpstreamError):
        return JSONResponse(status_code=502, content={"detail": f"search api: {exc}"})

    @app.exception_handler(GenerationError)
    def generation_failed(request: Request, exc: GenerationError):
        return JSONResponse(status_code=504, content={"detail": f"llm: {exc}"})
