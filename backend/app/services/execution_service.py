"""Read access to stored executions and SSE replay."""

from collections.abc import AsyncIterator

from sqlalchemy.orm import Session

from app.core.constants import StreamEventType
from app.core.exceptions import NotFoundError
from app.db import repositories
from app.schemas.execution import ExecutionResponse
from app.schemas.workflow import StreamEvent


def require_execution(session: Session, execution_id: str) -> ExecutionResponse:
    execution = repositories.get_execution(session, execution_id)
    if execution is None:
        raise NotFoundError(f"Execution '{execution_id}' was not found.")
    return execution


def _sse(event: StreamEvent) -> str:
    return f"event: {event.type}\ndata: {event.model_dump_json()}\n\n"


async def replay_events(execution: ExecutionResponse) -> AsyncIterator[str]:
    """Replay a finished execution (marked replay=true).

    TODO(Phase 3): subscribe to live executor events; POST /query will then return early.
    """
    base = {"execution_id": execution.execution_id, "replay": True}
    yield _sse(StreamEvent(type=StreamEventType.EXECUTION_STARTED, **base))
    for node in execution.workflow.nodes if execution.workflow else []:
        yield _sse(StreamEvent(type=StreamEventType.NODE_UPDATE, node=node, **base))
    yield _sse(StreamEvent(type=StreamEventType.EXECUTION_COMPLETED, **base))
