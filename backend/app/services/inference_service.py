"""Request entry point. Phase 0: mock execution only."""

import asyncio
from datetime import UTC, datetime
from uuid import uuid4

from app.core.config import Settings
from app.core.constants import (
    ExecutionMode,
    ExecutionStatus,
    NodeStatus,
    NodeType,
    TerminationReason,
)
from app.core.exceptions import (
    NotImplementedFeatureError,
    ProviderUnavailableError,
)
from app.core.logging import get_logger
from app.engine.model_registry import model_registry
from app.providers.base import GenerationRequest
from app.schemas.execution import ExecutionResponse
from app.schemas.query import QueryRequest
from app.schemas.workflow import WorkflowEdge, WorkflowGraph, WorkflowNode
from app.utils.timers import Timer

logger = get_logger("inference")


async def run_mock_execution(request: QueryRequest, settings: Settings) -> ExecutionResponse:
    """Return a fixed, clearly labelled two-node mock. No routing or planning happens.

    TODO(Phase 1-4): replace with analyze -> estimate -> plan -> execute -> verify -> escalate.
    """
    if not settings.enable_mock_execution:
        raise NotImplementedFeatureError("Query execution", phase=3)

    execution_id = uuid4().hex
    provider = model_registry.get("mock-small")
    timeout = request.timeout_seconds or settings.default_timeout_seconds
    with Timer() as timer:
        try:
            result = await asyncio.wait_for(
                provider.generate(
                    GenerationRequest(prompt=request.query, timeout_seconds=timeout)
                ),
                timeout=timeout,
            )
        except TimeoutError as exc:
            raise ProviderUnavailableError("Mock provider timed out.") from exc

    nodes = [
        WorkflowNode(
            node_id="answer",
            node_type=NodeType.SMALL_LLM,
            component_id=result.model_id,
            input_refs=["request.query"],
            output_refs=["answer.text"],
            status=NodeStatus.COMPLETED,
            duration_ms=result.latency_ms,
        ),
        WorkflowNode(
            node_id="verify",
            node_type=NodeType.VERIFICATION,
            component_id="not-implemented",
            dependencies=["answer"],
            input_refs=["answer.text"],
            status=NodeStatus.SKIPPED,
        ),
    ]
    graph = WorkflowGraph(
        workflow_id=uuid4().hex,
        nodes=nodes,
        edges=[WorkflowEdge(source="answer", target="verify")],
        optimization_mode=request.optimization_mode,
        planning_explanation="MOCK: fixed placeholder graph. Dynamic planning is not implemented.",
    )
    warnings = [
        "MOCK EXECUTION: no AI model, retrieval, tool or verification was run.",
        "Mode and budget settings are accepted but do not affect this result yet.",
    ]
    if request.attachments:
        warnings.append("Attachments were not read or processed.")

    logger.info("Mock execution created", extra={"execution_id": execution_id})
    return ExecutionResponse(
        execution_id=execution_id,
        execution_mode=ExecutionMode.MOCK,
        status=ExecutionStatus.COMPLETED,
        termination_reason=TerminationReason.UNVERIFIED,
        query=request.query,
        optimization_mode=request.optimization_mode,
        answer=result.text,
        workflow=graph,
        models_used=[result.model_id],
        execution_time_ms=timer.elapsed_ms,
        warnings=warnings,
        created_at=datetime.now(UTC),
    )
