"""Live workflow updates over Server-Sent Events."""

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.services import execution_service

router = APIRouter(prefix="/executions", tags=["workflow"])


@router.get("/{execution_id}/stream")
def stream_execution(
    execution_id: str, session: Session = Depends(get_session)
) -> StreamingResponse:
    execution = execution_service.require_execution(session, execution_id)
    return StreamingResponse(
        execution_service.stream_events(execution),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
