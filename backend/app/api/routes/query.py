"""POST /query (mock in Phase 0)."""

import asyncio

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db import repositories
from app.db.database import get_session
from app.schemas.execution import ExecutionResponse
from app.schemas.query import QueryRequest
from app.services.inference_service import run_mock_execution

router = APIRouter(tags=["query"])


@router.post("/query", response_model=ExecutionResponse)
async def submit_query(
    request: QueryRequest,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> ExecutionResponse:
    response = await run_mock_execution(request, settings)
    await asyncio.to_thread(repositories.save_execution, session, response)
    return response
