"""Full NeuroRoute inference orchestration: analyze -> plan -> execute -> verify -> escalate."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.constants import (
    ExecutionMode,
    ExecutionStatus,
    ModelTier,
    NodeStatus,
    NodeType,
    StreamEventType,
    TerminationReason,
)
from app.core.exceptions import NotImplementedFeatureError, ProviderUnavailableError
from app.core.logging import get_logger
from app.db import repositories
from app.db.database import SessionLocal
from app.engine import escalation_engine, learning_engine
from app.engine.budget_manager import BudgetLimits, BudgetManager
from app.engine.complexity_estimator import ComplexityEstimate, estimate_complexity
from app.engine.confidence_checker import verify_answer
from app.engine.graph_executor import (
    ExecutionContext,
    GraphExecutor,
    aggregate_token_usage,
)
from app.engine.input_analyzer import AnalysisResult, analyze_input
from app.engine.model_registry import ModelRegistry, model_registry
from app.engine.response_cache import lookup_verified_cache
from app.engine.workflow_generator import generate_workflow
from app.schemas.benchmark import Pipeline
from app.schemas.execution import ExecutionResponse, VerificationReport
from app.schemas.query import QueryRequest
from app.schemas.workflow import StreamEvent, WorkflowGraph, WorkflowNode
from app.services.execution_service import stream_hub
from app.utils.timers import Timer

logger = get_logger("inference")


def _build_fixed_pipeline_graph(
    request: QueryRequest,
    tier: ModelTier,
    registry: ModelRegistry,
) -> WorkflowGraph:
    """Build a baseline fixed-model graph for benchmark comparison."""
    candidates = registry.find_by_tier(tier, only_available=True)
    if not candidates:
        candidates = [m for m in registry.list_models() if m.available]
    if not candidates:
        raise ProviderUnavailableError("No available LLM providers.")
    model = candidates[0]
    node_type = NodeType.LARGE_LLM if tier == ModelTier.LARGE else NodeType.SMALL_LLM
    return WorkflowGraph(
        workflow_id=uuid4().hex,
        nodes=[
            WorkflowNode(
                node_id="answer",
                node_type=node_type,
                component_id=model.model_id,
                input_refs=["request.query"],
                output_refs=["answer.text"],
            )
        ],
        edges=[],
        optimization_mode=request.optimization_mode,
        estimated_cost_usd=None,
        estimated_latency_ms=None,
        planning_explanation=f"Fixed baseline pipeline ({model.model_id}).",
    )


def _budget_limits(request: QueryRequest, settings: Settings) -> BudgetLimits:
    return BudgetLimits(
        max_cost_usd=request.max_cost_usd or settings.default_max_cost_usd,
        timeout_seconds=request.timeout_seconds or settings.default_timeout_seconds,
        max_escalations=(
            request.max_escalations
            if request.max_escalations is not None
            else settings.default_max_escalations
        ),
    )


def plan_initial_execution(
    request: QueryRequest,
    settings: Settings,
    *,
    registry: ModelRegistry | None = None,
    session: Session | None = None,
    pipeline_override: Pipeline | None = None,
) -> tuple[ExecutionResponse, AnalysisResult, ComplexityEstimate, BudgetLimits]:
    """Analyze, score complexity, consult historical stats, and plan initial DAG."""
    reg = registry or model_registry
    if reg.is_mock_only() and not settings.enable_mock_execution:
        raise NotImplementedFeatureError("Live LLM provider", phase=2)

    execution_id = uuid4().hex
    analysis = analyze_input(request)
    learned_prob = (
        learning_engine.predict_learned_complexity(request.query, session=session)
        if session is not None
        else None
    )
    complexity = estimate_complexity(request.query, analysis, learned_prob=learned_prob)
    limits = _budget_limits(request, settings)
    models = reg.list_models()

    if pipeline_override == Pipeline.FIXED_SMALL:
        graph = _build_fixed_pipeline_graph(request, ModelTier.SMALL, reg)
    elif pipeline_override == Pipeline.FIXED_LARGE:
        graph = _build_fixed_pipeline_graph(request, ModelTier.LARGE, reg)
    else:
        stats_lookup = {}
        if session is not None:
            for sig in (
                "small_llm",
                "small_llm>verification",
                "large_llm>verification",
                "calculator>small_llm>verification",
                "calculator>large_llm>verification",
                "retrieval>small_llm>verification",
                "retrieval>large_llm>verification",
            ):
                stats = learning_engine.get_stats(analysis.task_category, sig, session=session)
                if stats.samples > 0:
                    stats_lookup[sig] = stats
        graph = generate_workflow(
            request=request,
            analysis=analysis,
            complexity=complexity,
            models=models,
            limits=limits,
            stats_lookup=stats_lookup,
        )

    exec_mode = ExecutionMode.MOCK if reg.is_mock_only() else ExecutionMode.LIVE
    initial = ExecutionResponse(
        execution_id=execution_id,
        execution_mode=exec_mode,
        status=ExecutionStatus.QUEUED,
        query=request.query,
        optimization_mode=request.optimization_mode,
        task_category=analysis.task_category,
        complexity_score=complexity.score,
        workflow=graph,
        cost_is_estimate=True,
        created_at=datetime.now(UTC),
    )
    return initial, analysis, complexity, limits


async def execute_pipeline(
    request: QueryRequest,
    settings: Settings,
    *,
    registry: ModelRegistry | None = None,
    session: Session | None = None,
    pipeline_override: Pipeline | None = None,
    existing_initial: tuple[ExecutionResponse, AnalysisResult, ComplexityEstimate, BudgetLimits]
    | None = None,
    emit_stream: bool = False,
    defer_complete_event: bool = False,
) -> ExecutionResponse:
    """Run the full DAG execution, verification, and bounded escalation loop."""
    reg = registry or model_registry
    initial, analysis, complexity, limits = existing_initial or plan_initial_execution(
        request,
        settings,
        registry=reg,
        session=session,
        pipeline_override=pipeline_override,
    )
    execution_id = initial.execution_id
    graph = initial.workflow
    assert graph is not None

    if emit_stream:
        stream_hub.start(execution_id)
        stream_hub.publish(
            StreamEvent(type=StreamEventType.EXECUTION_STARTED, execution_id=execution_id)
        )

    # Serve identical standalone verified live queries from cache at zero cost/latency.
    if (
        pipeline_override is None
        and not request.attachments
        and not request.conversation_context
        and not reg.pending_faults()
    ):
        cached = lookup_verified_cache(session, request.query, request.optimization_mode)
        if cached is not None:
            cache_node = WorkflowNode(
                node_id="cache",
                node_type=NodeType.AGGREGATION,
                component_id="verified-response-cache",
                input_refs=["request.query"],
                output_refs=["cache.answer"],
                status=NodeStatus.COMPLETED,
                duration_ms=0.5,
                cost_usd=0.0,
            )
            cache_graph = WorkflowGraph(
                workflow_id=uuid4().hex,
                nodes=[cache_node],
                edges=[],
                optimization_mode=request.optimization_mode,
                estimated_cost_usd=0.0,
                estimated_latency_ms=0.5,
                planning_explanation=(
                    "Cache hit: reused verified response from an identical live execution."
                ),
            )
            if emit_stream:
                stream_hub.publish(
                    StreamEvent(
                        type=StreamEventType.NODE_UPDATE,
                        execution_id=execution_id,
                        node=cache_node,
                    )
                )
                if not defer_complete_event:
                    stream_hub.publish(
                        StreamEvent(
                            type=StreamEventType.EXECUTION_COMPLETED, execution_id=execution_id
                        )
                    )
                    stream_hub.finish(execution_id)
            return ExecutionResponse(
                execution_id=execution_id,
                execution_mode=ExecutionMode.LIVE,
                status=ExecutionStatus.COMPLETED,
                termination_reason=TerminationReason.VERIFIED,
                query=request.query,
                optimization_mode=request.optimization_mode,
                answer=cached.answer,
                task_category=cached.task_category,
                complexity_score=cached.complexity_score,
                workflow=cache_graph,
                models_used=["verified-response-cache"],
                tools_used=["response_cache"],
                verification=cached.verification,
                token_usage=None,
                cost_usd=0.0,
                cost_is_estimate=False,
                execution_time_ms=0.5,
                escalation_count=0,
                citations=[],
                warnings=[
                    "Cache hit: served verified answer from memory/SQLite without LLM spend."
                ],
                created_at=initial.created_at,
            )

    budget = BudgetManager(limits)
    executor = GraphExecutor(registry=reg, settings=settings)
    ctx = ExecutionContext(request=request)
    escalation_count = 0
    executed_nodes_history: list[WorkflowNode] = []
    termination_reason = TerminationReason.UNVERIFIED

    with Timer() as total_timer:
        while True:
            async for event in executor.execute(
                graph, budget, execution_id=execution_id, context=ctx
            ):
                if emit_stream:
                    stream_hub.publish(event)

            executed_nodes_history.extend(graph.nodes)

            # Fixed baselines skip verification node, so evaluate deterministically if needed.
            if pipeline_override is not None:
                termination_reason = (
                    TerminationReason.ERROR if ctx.provider_failed else TerminationReason.UNVERIFIED
                )
                break

            has_verify_node = any(n.node_type == NodeType.VERIFICATION for n in graph.nodes)
            if not has_verify_node and ctx.answer:
                ctx.verification = verify_answer(
                    query=request.query,
                    answer=ctx.answer,
                    citations=ctx.citations,
                    calc_expected=ctx.calc_value,
                )

            decision = escalation_engine.decide(
                graph=graph,
                report=ctx.verification,
                budget=budget,
                attempts=escalation_count,
                models=reg.list_models(),
                request=request,
                analysis=analysis,
                complexity=complexity,
                provider_failed=ctx.provider_failed,
            )

            if not decision.escalate or decision.next_graph is None:
                termination_reason = decision.termination_reason or TerminationReason.UNVERIFIED
                break

            # Mark prior LLM node(s) as escalated and advance to next graph revision.
            for prior in graph.nodes:
                if prior.node_type in (NodeType.SMALL_LLM, NodeType.LARGE_LLM) and prior.status in (
                    NodeStatus.COMPLETED,
                    NodeStatus.FAILED,
                ):
                    prior.status = NodeStatus.ESCALATED
                    if emit_stream:
                        stream_hub.publish(
                            StreamEvent(
                                type=StreamEventType.NODE_UPDATE,
                                execution_id=execution_id,
                                node=prior.model_copy(deep=True),
                            )
                        )
            escalation_count += 1
            ctx.warnings.append(
                f"Escalated to revision {decision.next_graph.revision} "
                f"({decision.next_graph.planning_explanation})."
            )
            ctx.provider_failed = False
            graph = decision.next_graph

    all_tokens = aggregate_token_usage(executed_nodes_history)
    total_cost = (
        round(budget.spent_usd, 6) if budget.spent_usd > 0 or all_tokens is not None else None
    )
    exec_mode = (
        ExecutionMode.MOCK if (reg.is_mock_only() or ctx.has_mock_output) else ExecutionMode.LIVE
    )
    warnings = list(dict.fromkeys(ctx.warnings))
    if exec_mode == ExecutionMode.MOCK:
        warnings.insert(
            0,
            "MOCK EXECUTION: LLM output came from deterministic mock providers "
            "(tools and DAG routing are real).",
        )

    final_status = (
        ExecutionStatus.FAILED
        if (
            ctx.answer is None
            and termination_reason
            in (
                TerminationReason.NO_PROVIDER,
                TerminationReason.ERROR,
                TerminationReason.MAX_ESCALATIONS,
            )
        )
        else ExecutionStatus.COMPLETED
    )

    response = ExecutionResponse(
        execution_id=execution_id,
        execution_mode=exec_mode,
        status=final_status,
        termination_reason=termination_reason,
        query=request.query,
        optimization_mode=request.optimization_mode,
        answer=ctx.answer,
        task_category=analysis.task_category,
        complexity_score=complexity.score,
        workflow=graph,
        models_used=ctx.models_used,
        tools_used=list(dict.fromkeys(ctx.tools_used)),
        verification=ctx.verification if pipeline_override is None else VerificationReport(),
        token_usage=all_tokens,
        cost_usd=total_cost,
        cost_is_estimate=True,
        execution_time_ms=round(total_timer.elapsed_ms, 2),
        escalation_count=escalation_count,
        citations=ctx.citations,
        warnings=warnings,
        created_at=initial.created_at,
    )

    if emit_stream and not defer_complete_event:
        stream_hub.publish(
            StreamEvent(type=StreamEventType.EXECUTION_COMPLETED, execution_id=execution_id)
        )
        stream_hub.finish(execution_id)

    logger.info(
        "Execution finished",
        extra={
            "execution_id": execution_id,
            "category": analysis.task_category,
            "escalations": escalation_count,
            "status": final_status,
        },
    )
    return response


async def start_background_execution(
    request: QueryRequest, settings: Settings, session: Session
) -> ExecutionResponse:
    """Persist initial queued execution and run the DAG asynchronously for live SSE."""
    planned = plan_initial_execution(request, settings, session=session)
    initial = planned[0]
    await asyncio.to_thread(repositories.save_execution, session, initial)
    stream_hub.start(initial.execution_id)

    async def _runner() -> None:
        with SessionLocal() as bg_session:
            try:
                result = await execute_pipeline(
                    request,
                    settings,
                    session=bg_session,
                    existing_initial=planned,
                    emit_stream=True,
                    defer_complete_event=True,
                )
                await asyncio.to_thread(repositories.save_execution, bg_session, result)
                stream_hub.publish(
                    StreamEvent(
                        type=StreamEventType.EXECUTION_COMPLETED,
                        execution_id=initial.execution_id,
                    )
                )
                stream_hub.finish(initial.execution_id)
            except Exception as exc:
                logger.error("Background execution failed", exc_info=exc)
                failed = initial.model_copy(
                    update={
                        "status": ExecutionStatus.FAILED,
                        "termination_reason": TerminationReason.ERROR,
                        "warnings": [str(exc)],
                    }
                )
                await asyncio.to_thread(repositories.save_execution, bg_session, failed)
                stream_hub.publish(
                    StreamEvent(
                        type=StreamEventType.EXECUTION_COMPLETED,
                        execution_id=initial.execution_id,
                    )
                )
                stream_hub.finish(initial.execution_id)

    asyncio.create_task(_runner())
    return initial
