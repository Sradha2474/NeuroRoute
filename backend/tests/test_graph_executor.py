"""Graph executor tests."""

import asyncio
import time

from app.core.constants import ModelTier, NodeStatus, NodeType
from app.core.exceptions import ProviderUnavailableError
from app.engine.budget_manager import BudgetLimits, BudgetManager
from app.engine.graph_executor import ExecutionContext, GraphExecutor
from app.engine.model_registry import ModelRegistry
from app.providers.base import GenerationRequest, GenerationResult, LLMProvider
from app.schemas.model import ModelInfo
from app.schemas.query import QueryRequest
from app.schemas.workflow import WorkflowEdge, WorkflowGraph, WorkflowNode


class _SlowMockProvider(LLMProvider):
    def __init__(self, model_id: str, fail: bool = False) -> None:
        self._info = ModelInfo(
            model_id=model_id, provider="test", tier=ModelTier.SMALL, is_mock=True
        )
        self._fail = fail

    @property
    def info(self) -> ModelInfo:
        return self._info

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        if self._fail:
            raise ProviderUnavailableError("Simulated provider outage")
        await asyncio.sleep(0.03)
        return GenerationResult(
            text=f"Answer based on: {request.prompt}",
            model_id=self._info.model_id,
            token_usage=None,
            latency_ms=30.0,
            is_mock=True,
        )


def test_runs_independent_nodes_in_parallel_and_respects_dependencies():
    reg = ModelRegistry({"small": _SlowMockProvider("small")})
    executor = GraphExecutor(registry=reg)
    graph = WorkflowGraph(
        workflow_id="w1",
        nodes=[
            WorkflowNode(node_id="calc", node_type=NodeType.CALCULATOR, component_id="calculator"),
            WorkflowNode(
                node_id="synth",
                node_type=NodeType.SMALL_LLM,
                component_id="small",
                dependencies=["calc"],
            ),
            WorkflowNode(
                node_id="verify",
                node_type=NodeType.VERIFICATION,
                component_id="confidence_checker",
                dependencies=["synth"],
            ),
        ],
        edges=[
            WorkflowEdge(source="calc", target="synth"),
            WorkflowEdge(source="synth", target="verify"),
        ],
        optimization_mode="balanced",
        planning_explanation="test",
    )
    req = QueryRequest(query="What is 12 * 12?")
    ctx = ExecutionContext(request=req)
    budget = BudgetManager(BudgetLimits(0.05, 10, 1))

    async def _run():
        events = []
        async for ev in executor.execute(graph, budget, execution_id="e1", context=ctx):
            events.append(ev)
        return events

    t0 = time.perf_counter()
    events = asyncio.run(_run())
    assert (time.perf_counter() - t0) < 1.0
    assert events
    assert all(n.status == NodeStatus.COMPLETED for n in graph.nodes)
    assert ctx.calc_formatted == "144"


def test_skips_descendants_when_provider_fails():
    reg = ModelRegistry({"bad": _SlowMockProvider("bad", fail=True)})
    executor = GraphExecutor(registry=reg)
    graph = WorkflowGraph(
        workflow_id="w2",
        nodes=[
            WorkflowNode(node_id="synth", node_type=NodeType.SMALL_LLM, component_id="bad"),
            WorkflowNode(
                node_id="verify",
                node_type=NodeType.VERIFICATION,
                component_id="confidence_checker",
                dependencies=["synth"],
            ),
        ],
        edges=[WorkflowEdge(source="synth", target="verify")],
        optimization_mode="balanced",
        planning_explanation="test",
    )
    ctx = ExecutionContext(request=QueryRequest(query="hello"))
    budget = BudgetManager(BudgetLimits(0.05, 10, 1))

    async def _run():
        async for _ in executor.execute(graph, budget, execution_id="e2", context=ctx):
            pass

    asyncio.run(_run())
    assert graph.nodes[0].status == NodeStatus.FAILED
    assert graph.nodes[1].status == NodeStatus.SKIPPED
    assert ctx.provider_failed is True
    assert not reg.list_models()[0].available
