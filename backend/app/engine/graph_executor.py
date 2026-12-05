"""Executes a validated DAG with asyncio, respecting dependencies and budgets."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass, field

import networkx as nx

from app.core.config import Settings, get_settings
from app.core.constants import (
    NodeStatus,
    NodeType,
    OptimizationMode,
    StreamEventType,
    VerificationStatus,
)
from app.core.exceptions import ProviderUnavailableError
from app.engine.budget_manager import BudgetManager
from app.engine.confidence_checker import (
    _combine_checks,
    run_independent_verifier,
    verify_answer,
)
from app.engine.model_registry import ModelRegistry, model_registry
from app.providers.base import GenerationRequest, VisionProvider
from app.providers.provider_factory import build_vision_provider
from app.schemas.execution import Citation, VerificationReport
from app.schemas.query import QueryRequest
from app.schemas.workflow import StreamEvent, TokenUsage, WorkflowGraph, WorkflowNode
from app.tools.calculator import Calculator
from app.tools.rag_engine import RagEngine
from app.tools.vision import VisionTool
from app.utils.cost_calculator import estimate_cost_usd
from app.utils.timers import Timer


@dataclass
class ExecutionContext:
    """Shared state populated as DAG nodes complete."""

    request: QueryRequest
    calc_value: float | None = None
    calc_formatted: str | None = None
    citations: list[Citation] = field(default_factory=list)
    vision_summary: str | None = None
    answer: str | None = None
    verification: VerificationReport = field(default_factory=VerificationReport)
    models_used: list[str] = field(default_factory=list)
    tools_used: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    provider_failed: bool = False
    has_mock_output: bool = False
    has_live_output: bool = False


class GraphExecutor:
    def __init__(
        self,
        registry: ModelRegistry | None = None,
        settings: Settings | None = None,
        vision_provider: VisionProvider | None = None,
    ) -> None:
        self._registry = registry or model_registry
        self._settings = settings or get_settings()
        self._vision_provider = (
            vision_provider
            if vision_provider is not None
            else build_vision_provider(self._settings)
        )

    async def execute(
        self,
        graph: WorkflowGraph,
        budget: BudgetManager,
        *,
        execution_id: str = "exec",
        context: ExecutionContext | None = None,
    ) -> AsyncIterator[StreamEvent]:
        """Run topological batches concurrently, emitting node_update events."""
        ctx = context or ExecutionContext(request=QueryRequest(query=""))
        nx_graph = nx.DiGraph([(e.source, e.target) for e in graph.edges])
        for node in graph.nodes:
            nx_graph.add_node(node.node_id)

        node_map = {n.node_id: n for n in graph.nodes}
        failed_or_skipped: set[str] = set()

        for batch in nx.topological_generations(nx_graph):
            ready: list[WorkflowNode] = []
            for nid in sorted(batch):
                node = node_map[nid]
                if any(dep in failed_or_skipped for dep in node.dependencies):
                    node.status = NodeStatus.SKIPPED
                    node.error = "Skipped because upstream dependency failed."
                    failed_or_skipped.add(nid)
                    yield StreamEvent(
                        type=StreamEventType.NODE_UPDATE,
                        execution_id=execution_id,
                        node=node.model_copy(deep=True),
                    )
                else:
                    node.status = NodeStatus.RUNNING
                    yield StreamEvent(
                        type=StreamEventType.NODE_UPDATE,
                        execution_id=execution_id,
                        node=node.model_copy(deep=True),
                    )
                    ready.append(node)

            if not ready:
                continue

            results = await asyncio.gather(
                *(self._run_node(node, budget, ctx) for node in ready),
                return_exceptions=False,
            )
            for node in results:
                if node.status == NodeStatus.FAILED:
                    failed_or_skipped.add(node.node_id)
                yield StreamEvent(
                    type=StreamEventType.NODE_UPDATE,
                    execution_id=execution_id,
                    node=node.model_copy(deep=True),
                )

    async def _run_node(
        self, node: WorkflowNode, budget: BudgetManager, ctx: ExecutionContext
    ) -> WorkflowNode:
        timeout_s = max(0.05, budget.remaining_timeout_ms / 1000.0)
        with Timer() as timer:
            try:
                if node.node_type == NodeType.CALCULATOR:
                    await self._exec_calculator(node, ctx, timeout_s)
                elif node.node_type == NodeType.RETRIEVAL:
                    await self._exec_retrieval(node, ctx, timeout_s)
                elif node.node_type == NodeType.VISION:
                    await self._exec_vision(node, ctx, timeout_s)
                elif node.node_type in (
                    NodeType.SMALL_LLM,
                    NodeType.LARGE_LLM,
                    NodeType.AGGREGATION,
                ):
                    await self._exec_llm(node, budget, ctx, timeout_s)
                elif node.node_type == NodeType.VERIFICATION:
                    await self._exec_verification(node, budget, ctx)
            except TimeoutError:
                node.status = NodeStatus.FAILED
                node.error = "Node execution timed out."
                if node.node_type in (NodeType.SMALL_LLM, NodeType.LARGE_LLM):
                    ctx.provider_failed = True
            except ProviderUnavailableError as exc:
                node.status = NodeStatus.FAILED
                node.error = exc.message
                ctx.provider_failed = True
                ctx.warnings.append(exc.message)
                self._registry.mark_unavailable(node.component_id, exc.message)
            except Exception as exc:
                node.status = NodeStatus.FAILED
                node.error = str(exc)
        node.duration_ms = round(timer.elapsed_ms, 2)
        return node

    async def _exec_calculator(
        self, node: WorkflowNode, ctx: ExecutionContext, timeout_s: float
    ) -> None:
        res = await asyncio.wait_for(
            Calculator().run({"query": ctx.request.query}),
            timeout=timeout_s,
        )
        if not res.ok:
            node.status = NodeStatus.FAILED
            node.error = res.error or "Calculator failed."
            ctx.warnings.append(f"Calculator skipped: {node.error}")
            return
        out = res.output or {}
        ctx.calc_value = float(out["value"])
        ctx.calc_formatted = str(out["formatted"])
        ctx.tools_used.append("calculator")
        node.status = NodeStatus.COMPLETED

    async def _exec_retrieval(
        self, node: WorkflowNode, ctx: ExecutionContext, timeout_s: float
    ) -> None:
        atts = [a.model_dump() for a in ctx.request.attachments]
        res = await asyncio.wait_for(
            RagEngine(settings=self._settings).run(
                {"query": ctx.request.query, "attachments": atts}
            ),
            timeout=timeout_s,
        )
        if not res.ok:
            node.status = NodeStatus.FAILED
            node.error = res.error or "No readable document content."
            ctx.warnings.append(f"Retrieval: {node.error}")
            return
        raw_cites = (res.output or {}).get("citations", [])
        ctx.citations = [Citation(**c) for c in raw_cites]
        ctx.tools_used.append("rag_engine")
        node.status = NodeStatus.COMPLETED

    async def _exec_vision(
        self, node: WorkflowNode, ctx: ExecutionContext, timeout_s: float
    ) -> None:
        atts = [a.model_dump() for a in ctx.request.attachments]
        res = await asyncio.wait_for(
            VisionTool(settings=self._settings, vision_provider=self._vision_provider).run(
                {"query": ctx.request.query, "attachments": atts}
            ),
            timeout=timeout_s,
        )
        if not res.ok:
            node.status = NodeStatus.FAILED
            node.error = res.error or "Vision processing failed."
            ctx.warnings.append(f"Vision: {node.error}")
            return
        out = res.output or {}
        ctx.vision_summary = str(out.get("summary", ""))
        if out.get("is_mock"):
            ctx.has_mock_output = True
        else:
            ctx.has_live_output = True
        ctx.tools_used.append("vision")
        node.status = NodeStatus.COMPLETED

    async def _exec_llm(
        self, node: WorkflowNode, budget: BudgetManager, ctx: ExecutionContext, timeout_s: float
    ) -> None:
        if self._registry.consume_fault_once(node.component_id):
            raise ProviderUnavailableError(
                f"Simulated fault on '{node.component_id}' triggered mid-execution."
            )

        provider = self._registry.get(node.component_id)
        est_reserve = 0.0005 if provider.info.tier == "small" else 0.005
        if not budget.reserve(est_reserve):
            node.status = NodeStatus.FAILED
            node.error = "Cost budget exhausted before LLM invocation."
            return

        prompt_parts: list[str] = []
        if ctx.request.conversation_context:
            prompt_parts.append(
                f"[Conversation Context]:\n{ctx.request.conversation_context.strip()}"
            )
        prompt_parts.append(ctx.request.query)
        if ctx.calc_formatted is not None:
            prompt_parts.append(f"[Calculator Result]: {ctx.calc_formatted}")
        if ctx.citations:
            evidence = "\n".join(
                f"- ({c.filename} p.{c.page}): {c.snippet}" for c in ctx.citations[:3]
            )
            prompt_parts.append(f"[Retrieved Evidence]:\n{evidence}")
        if ctx.vision_summary:
            prompt_parts.append(f"[Vision Output]: {ctx.vision_summary}")

        actual_cost: float | None = None
        try:
            gen = await asyncio.wait_for(
                provider.generate(
                    GenerationRequest(
                        prompt="\n\n".join(prompt_parts),
                        system=(
                            "Answer accurately and concisely using provided tool evidence "
                            "when present."
                        ),
                        timeout_seconds=timeout_s,
                    )
                ),
                timeout=timeout_s,
            )
            ctx.answer = gen.text
            if gen.model_id not in ctx.models_used:
                ctx.models_used.append(gen.model_id)
            if gen.is_mock:
                ctx.has_mock_output = True
            else:
                ctx.has_live_output = True
            node.token_usage = gen.token_usage
            actual_cost = estimate_cost_usd(provider.info, gen.token_usage)
            node.cost_usd = round(actual_cost, 6) if actual_cost is not None else None
            node.status = NodeStatus.COMPLETED
        finally:
            budget.commit(est_reserve, actual_cost)

    async def _exec_verification(
        self, node: WorkflowNode, budget: BudgetManager, ctx: ExecutionContext
    ) -> None:
        report = verify_answer(
            query=ctx.request.query,
            answer=ctx.answer or "",
            citations=ctx.citations,
            calc_expected=ctx.calc_value,
        )
        if (
            ctx.request.optimization_mode == OptimizationMode.HIGH_ACCURACY
            and report.status == VerificationStatus.PASSED
            and ctx.answer
        ):
            primary_model = ctx.models_used[-1] if ctx.models_used else None
            ind_check, ind_cost = await run_independent_verifier(
                query=ctx.request.query,
                answer=ctx.answer,
                primary_model_id=primary_model,
                registry=self._registry,
                budget=budget,
            )
            if ind_check is not None:
                report = _combine_checks([*report.checks, ind_check])
                if ind_cost is not None:
                    node.cost_usd = round(ind_cost, 6)

        ctx.verification = report
        ctx.tools_used.append("confidence_checker")
        node.status = (
            NodeStatus.COMPLETED
            if report.status == VerificationStatus.PASSED
            else NodeStatus.FAILED
        )
        if report.status == VerificationStatus.FAILED:
            failed_details = [
                c.detail for c in report.checks if c.status == VerificationStatus.FAILED
            ]
            node.error = "; ".join(failed_details) or "Verification checks failed."


def aggregate_token_usage(nodes: list[WorkflowNode]) -> TokenUsage | None:
    usages = [n.token_usage for n in nodes if n.token_usage is not None]
    if not usages:
        return None
    return TokenUsage(
        input_tokens=sum(u.input_tokens for u in usages),
        output_tokens=sum(u.output_tokens for u in usages),
        total_tokens=sum(u.total_tokens for u in usages),
    )
