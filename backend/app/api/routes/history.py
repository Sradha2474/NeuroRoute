"""Execution history, aggregate ROI stats, and feedback."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.constants import ModelTier
from app.db import repositories
from app.db.database import get_session
from app.engine import learning_engine
from app.engine.model_registry import model_registry
from app.schemas.execution import ExecutionList, ExecutionResponse
from app.schemas.feedback import FeedbackRequest
from app.services import execution_service, feedback_service

router = APIRouter(prefix="/executions", tags=["executions"])


@router.get("/learning")
def get_learning_status(session: Session = Depends(get_session)) -> dict:
    return learning_engine.get_learning_summary(session=session)


@router.get("/stats")
def get_stats(session: Session = Depends(get_session)) -> dict:
    large = model_registry.find_by_tier(ModelTier.LARGE, only_available=False)
    in_cost = (
        large[0].input_cost_per_1k_usd
        if large and large[0].input_cost_per_1k_usd is not None
        else 0.00015
    )
    out_cost = (
        large[0].output_cost_per_1k_usd
        if large and large[0].output_cost_per_1k_usd is not None
        else 0.00060
    )
    return repositories.get_execution_stats(session, in_cost, out_cost)


@router.get("", response_model=ExecutionList)
def list_executions(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
) -> ExecutionList:
    items, total = repositories.list_executions(session, limit, offset)
    return ExecutionList(items=items, total=total, limit=limit, offset=offset)


@router.get("/{execution_id}", response_model=ExecutionResponse)
def get_execution(execution_id: str, session: Session = Depends(get_session)) -> ExecutionResponse:
    return execution_service.require_execution(session, execution_id)


@router.post("/{execution_id}/feedback")
def post_feedback(
    execution_id: str, feedback: FeedbackRequest, session: Session = Depends(get_session)
) -> dict:
    execution_service.require_execution(session, execution_id)
    return feedback_service.submit_feedback(session, execution_id, feedback)
