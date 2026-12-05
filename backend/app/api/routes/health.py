"""GET /health."""

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.constants import APP_VERSION
from app.db.database import get_session
from app.engine.model_registry import model_registry

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str
    version: str
    database: Literal["ok"]
    mock_execution: bool


@router.get("/health", response_model=HealthResponse)
def health(session: Session = Depends(get_session)) -> HealthResponse:
    session.execute(text("SELECT 1"))
    return HealthResponse(
        status="ok",
        service="neuroroute",
        version=APP_VERSION,
        database="ok",
        mock_execution=model_registry.is_mock_only(),
    )
