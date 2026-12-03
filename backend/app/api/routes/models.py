"""GET /models."""

from fastapi import APIRouter

from app.engine.model_registry import model_registry
from app.schemas.model import ModelList

router = APIRouter(tags=["models"])


@router.get("/models", response_model=ModelList)
def list_models() -> ModelList:
    return ModelList(items=model_registry.list_models())
