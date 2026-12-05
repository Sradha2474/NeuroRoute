"""POST /query endpoint (supports synchronous completion or ?live=true async SSE)."""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db import repositories
from app.db.database import get_session
from app.schemas.execution import ExecutionResponse
from app.schemas.query import QueryRequest
from app.services.inference_service import execute_pipeline, start_background_execution

router = APIRouter(tags=["query"])


@router.post("/query", response_model=ExecutionResponse)
async def submit_query(
    request: QueryRequest,
    response: Response,
    live: bool = Query(False, description="Return 202 queued immediately for live SSE streaming."),
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> ExecutionResponse:
    if live:
        queued = await start_background_execution(request, settings, session)
        response.status_code = 202
        return queued
    result = await execute_pipeline(request, settings, session=session)
    await asyncio.to_thread(repositories.save_execution, session, result)
    return result
