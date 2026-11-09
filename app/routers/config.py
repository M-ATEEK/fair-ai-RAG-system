from fastapi import APIRouter

from app.config import PRESETS, RunConfig, resolve

router = APIRouter(prefix="/config", tags=["config"])


@router.get("/defaults", summary="Default run configuration", response_model=RunConfig)
def defaults():
    return resolve()


@router.get("/presets", summary="Named presets and their resolved values")
def presets():
    return {name: resolve(name).model_dump(mode="json") for name in PRESETS}


@router.get("/schema", summary="JSON schema of RunConfig with bounds and descriptions")
def schema():
    return RunConfig.model_json_schema()
