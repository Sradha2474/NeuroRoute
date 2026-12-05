"""Execution history and feedback."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import repositories
from app.db.database import get_session
from app.schemas.execution import ExecutionList, ExecutionResponse
from app.schemas.feedback import FeedbackRequest
from app.services import execution_service, feedback_service

router = APIRouter(prefix="/executions", tags=["executions"])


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
