"""Model registry and fault-simulation endpoints."""

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.exceptions import NotFoundError
from app.engine.model_registry import model_registry
from app.schemas.model import ModelList

router = APIRouter(tags=["models"])


class AvailabilityUpdate(BaseModel):
    available: bool


@router.get("/models", response_model=ModelList)
def list_models() -> ModelList:
    return ModelList(items=model_registry.list_models())


@router.post("/models/{model_id:path}/availability")
def set_model_availability(model_id: str, body: AvailabilityUpdate) -> dict:
    if not model_registry.has_model(model_id):
        raise NotFoundError(f"Model '{model_id}' was not found.")
    if body.available:
        model_registry.mark_available(model_id)
    else:
        model_registry.mark_unavailable(model_id, "manual_outage_simulation")
    return {"model_id": model_id, "available": body.available}


@router.post("/models/{model_id:path}/fault-once")
def inject_fault_once(model_id: str) -> dict:
    if not model_registry.has_model(model_id):
        raise NotFoundError(f"Model '{model_id}' was not found.")
    model_registry.inject_fault_once(model_id)
    return {"model_id": model_id, "fault_armed": True}
