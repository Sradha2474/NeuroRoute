"""Read access to stored executions, live SSE event hub, and replay."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import AsyncIterator

from sqlalchemy.orm import Session

from app.core.constants import StreamEventType
from app.core.exceptions import NotFoundError
from app.db import repositories
from app.schemas.execution import ExecutionResponse
from app.schemas.workflow import StreamEvent


class ExecutionStreamHub:
    """In-memory pub/sub for active executions so SSE streams live updates."""

    def __init__(self) -> None:
        self._active: set[str] = set()
        self._history: dict[str, list[StreamEvent]] = defaultdict(list)
        self._subscribers: dict[str, list[asyncio.Queue[StreamEvent | None]]] = defaultdict(list)

    def start(self, execution_id: str) -> None:
        self._active.add(execution_id)
        self._history[execution_id] = []

    def publish(self, event: StreamEvent) -> None:
        eid = event.execution_id
        self._history[eid].append(event)
        for queue in list(self._subscribers.get(eid, [])):
            queue.put_nowait(event)

    def finish(self, execution_id: str) -> None:
        self._active.discard(execution_id)
        for queue in list(self._subscribers.get(execution_id, [])):
            queue.put_nowait(None)

    def is_active(self, execution_id: str) -> bool:
        return execution_id in self._active

    async def subscribe(self, execution_id: str) -> AsyncIterator[StreamEvent]:
        queue: asyncio.Queue[StreamEvent | None] = asyncio.Queue()
        self._subscribers[execution_id].append(queue)
        try:
            # Emit already-buffered live events first.
            for past in list(self._history.get(execution_id, [])):
                yield past
                if past.type == StreamEventType.EXECUTION_COMPLETED:
                    return

            if not self.is_active(execution_id):
                return

            while True:
                event = await queue.get()
                if event is None:
                    break
                yield event
                if event.type == StreamEventType.EXECUTION_COMPLETED:
                    break
        finally:
            subs = self._subscribers.get(execution_id, [])
            if queue in subs:
                subs.remove(queue)
            if not self.is_active(execution_id) and not subs:
                self._history.pop(execution_id, None)
                self._subscribers.pop(execution_id, None)


stream_hub = ExecutionStreamHub()


def require_execution(session: Session, execution_id: str) -> ExecutionResponse:
    execution = repositories.get_execution(session, execution_id)
    if execution is None:
        raise NotFoundError(f"Execution '{execution_id}' was not found.")
    return execution


def _sse(event: StreamEvent) -> str:
    return f"event: {event.type}\ndata: {event.model_dump_json()}\n\n"


async def stream_events(execution: ExecutionResponse) -> AsyncIterator[str]:
    """Stream live events if the execution is running, otherwise replay from storage."""
    eid = execution.execution_id
    if stream_hub.is_active(eid):
        async for event in stream_hub.subscribe(eid):
            yield _sse(event)
        return

    base = {"execution_id": eid, "replay": True}
    yield _sse(StreamEvent(type=StreamEventType.EXECUTION_STARTED, **base))
    for node in execution.workflow.nodes if execution.workflow else []:
        yield _sse(StreamEvent(type=StreamEventType.NODE_UPDATE, node=node, **base))
    yield _sse(StreamEvent(type=StreamEventType.EXECUTION_COMPLETED, **base))
