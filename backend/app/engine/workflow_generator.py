"""Builds a budget-aware, task-specific DAG at runtime."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4

from app.core.constants import ModelTier, NodeType, OptimizationMode
from app.engine.budget_manager import BudgetLimits, BudgetManager
from app.engine.complexity_estimator import ComplexityEstimate
from app.engine.input_analyzer import AnalysisResult
from app.engine.learning_engine import ComponentStats
from app.schemas.model import ModelInfo
from app.schemas.query import QueryRequest
from app.schemas.workflow import WorkflowEdge, WorkflowGraph, WorkflowNode

_EST_TOKENS: dict[ModelTier, tuple[int, int]] = {
    ModelTier.SMALL: (220, 120),
    ModelTier.LARGE: (350, 220),
    ModelTier.VISION: (400, 180),
}
_BASE_LATENCY_MS: dict[NodeType, float] = {
    NodeType.CALCULATOR: 4.0,
    NodeType.RETRIEVAL: 35.0,
    NodeType.VISION: 220.0,
    NodeType.SMALL_LLM: 180.0,
    NodeType.LARGE_LLM: 520.0,
    NodeType.AGGREGATION: 15.0,
    NodeType.VERIFICATION: 12.0,
}


@dataclass(frozen=True)
class _Candidate:
    graph: WorkflowGraph
    est_cost_usd: float
    est_latency_ms: float
    score: float


def _estimate_model_cost(model: ModelInfo) -> float:
    if model.input_cost_per_1k_usd is None or model.output_cost_per_1k_usd is None:
        return 0.0005 if model.tier == ModelTier.SMALL else 0.005
    in_tok, out_tok = _EST_TOKENS.get(model.tier, (250, 150))
    return (in_tok * model.input_cost_per_1k_usd + out_tok * model.output_cost_per_1k_usd) / 1000.0


def _pick_model(models: list[ModelInfo], tier: ModelTier) -> ModelInfo | None:
    available = [m for m in models if m.available and m.tier == tier]
    if available:
        return min(available, key=_estimate_model_cost)
    return None


def _compose_graph(
    *,
    request: QueryRequest,
    analysis: AnalysisResult,
    model: ModelInfo,
    include_verify: bool,
    parent_workflow_id: str | None,
    revision: int,
    explanation: str,
) -> tuple[WorkflowGraph, float, float]:
    nodes: list[WorkflowNode] = []
    edges: list[WorkflowEdge] = []
    tool_ids: list[str] = []

    if analysis.needs_vision:
        nodes.append(
            WorkflowNode(
                node_id="vision",
                node_type=NodeType.VISION,
                component_id="vision",
                input_refs=["request.attachments"],
                output_refs=["vision.summary"],
            )
        )
        tool_ids.append("vision")

    if analysis.needs_retrieval:
        nodes.append(
            WorkflowNode(
                node_id="retrieve",
                node_type=NodeType.RETRIEVAL,
                component_id="rag_engine",
                input_refs=["request.query", "request.attachments"],
                output_refs=["retrieve.citations"],
            )
        )
        tool_ids.append("retrieve")

    if analysis.needs_calculator:
        nodes.append(
            WorkflowNode(
                node_id="calc",
                node_type=NodeType.CALCULATOR,
                component_id="calculator",
                input_refs=["request.query"],
                output_refs=["calc.result"],
            )
        )
        tool_ids.append("calc")

    llm_type = NodeType.LARGE_LLM if model.tier == ModelTier.LARGE else NodeType.SMALL_LLM
    llm_inputs = ["request.query"] + [f"{tid}.output" for tid in tool_ids]
    nodes.append(
        WorkflowNode(
            node_id="synthesize",
            node_type=llm_type,
            component_id=model.model_id,
            dependencies=list(tool_ids),
            input_refs=llm_inputs,
            output_refs=["synthesize.answer"],
        )
    )
    for tid in tool_ids:
        edges.append(WorkflowEdge(source=tid, target="synthesize"))

    if include_verify:
        verify_deps = ["synthesize"]
        verify_inputs = ["synthesize.answer", "request.query"]
        if "calc" in tool_ids:
            verify_inputs.append("calc.result")
        if "retrieve" in tool_ids:
            verify_inputs.append("retrieve.citations")
        nodes.append(
            WorkflowNode(
                node_id="verify",
                node_type=NodeType.VERIFICATION,
                component_id="confidence_checker",
                dependencies=verify_deps,
                input_refs=verify_inputs,
                output_refs=["verify.report"],
            )
        )
        edges.append(WorkflowEdge(source="synthesize", target="verify"))

    est_cost = round(_estimate_model_cost(model), 6)
    tool_lat = max(
        (_BASE_LATENCY_MS[n.node_type] for n in nodes if n.node_id in tool_ids), default=0.0
    )
    est_lat = round(
        tool_lat
        + _BASE_LATENCY_MS[llm_type]
        + (_BASE_LATENCY_MS[NodeType.VERIFICATION] if include_verify else 0.0),
        2,
    )

    graph = WorkflowGraph(
        workflow_id=uuid4().hex,
        revision=revision,
        parent_workflow_id=parent_workflow_id,
        nodes=nodes,
        edges=edges,
        optimization_mode=request.optimization_mode,
        estimated_cost_usd=est_cost,
        estimated_latency_ms=est_lat,
        planning_explanation=explanation,
    )
    return graph, est_cost, est_lat


def _score_candidate(
    *,
    mode: OptimizationMode,
    tier: ModelTier,
    include_verify: bool,
    complexity: ComplexityEstimate,
    analysis: AnalysisResult,
    est_cost: float,
    est_lat: float,
    stats: ComponentStats | None,
) -> float:
    # Base expected quality: small handles low-complexity & tool-grounded tasks well;
    # large shines on high-complexity unassisted reasoning.
    tool_grounded = analysis.needs_calculator or analysis.needs_retrieval
    if tier == ModelTier.SMALL:
        if complexity.score >= 0.45 and not tool_grounded:
            quality = 0.55
        else:
            quality = 0.84
    else:
        high_need = complexity.score >= 0.35 or mode == OptimizationMode.HIGH_ACCURACY
        quality = 0.94 if high_need else 0.86

    if include_verify:
        quality += 0.04
    if stats and stats.success_rate is not None and stats.samples >= 3:
        quality = 0.65 * quality + 0.35 * stats.success_rate
    if stats and stats.failure_rate:
        quality -= 0.25 * stats.failure_rate

    cost_penalty = est_cost * 40.0
    lat_penalty = est_lat / 1500.0

    if mode == OptimizationMode.LOW_COST:
        return (0.35 * quality) - (2.0 * cost_penalty) - (0.6 * lat_penalty)
    if mode == OptimizationMode.HIGH_ACCURACY:
        return (2.0 * quality) - (0.15 * cost_penalty) - (0.15 * lat_penalty)
    return (1.0 * quality) - (1.0 * cost_penalty) - (0.35 * lat_penalty)


def generate_workflow(
    request: QueryRequest,
    analysis: AnalysisResult,
    complexity: ComplexityEstimate,
    models: list[ModelInfo],
    limits: BudgetLimits,
    stats_lookup: dict[str, ComponentStats] | None = None,
    parent_workflow_id: str | None = None,
    revision: int = 1,
    force_tier: ModelTier | None = None,
) -> WorkflowGraph:
    """Compose candidate DAGs, drop unaffordable ones, score the rest, and explain."""
    small = _pick_model(models, ModelTier.SMALL)
    large = _pick_model(models, ModelTier.LARGE)

    tier_choices: list[ModelInfo] = []
    if force_tier == ModelTier.LARGE and large is not None:
        tier_choices = [large]
    elif force_tier == ModelTier.SMALL and small is not None:
        tier_choices = [small]
    else:
        if small is not None:
            tier_choices.append(small)
        if large is not None:
            tier_choices.append(large)

    if not tier_choices:
        # Fall back to any available model regardless of tier if none matched.
        any_avail = [m for m in models if m.available]
        if not any_avail:
            raise ValueError("No available LLM providers in registry.")
        tier_choices = [any_avail[0]]

    has_tools = analysis.needs_calculator or analysis.needs_retrieval or analysis.needs_vision
    verify_options = (
        [True]
        if (
            has_tools
            or request.optimization_mode != OptimizationMode.LOW_COST
            or complexity.score >= 0.4
        )
        else [False, True]
    )

    candidates: list[_Candidate] = []
    budget = BudgetManager(limits)

    for model in tier_choices:
        for include_verify in verify_options:
            reasons = [
                f"category={analysis.task_category.value}",
                f"complexity={complexity.score:.2f}",
                f"mode={request.optimization_mode.value}",
                f"model={model.model_id}",
            ]
            if analysis.needs_calculator:
                reasons.append("tool=calculator")
            if analysis.needs_retrieval:
                reasons.append("tool=rag_engine")
            if analysis.needs_vision:
                reasons.append("tool=vision")
            if include_verify:
                reasons.append("verify=enabled")

            graph, est_cost, est_lat = _compose_graph(
                request=request,
                analysis=analysis,
                model=model,
                include_verify=include_verify,
                parent_workflow_id=parent_workflow_id,
                revision=revision,
                explanation="Planned DAG: " + ", ".join(reasons),
            )
            sig = ">".join(n.node_type for n in graph.nodes)
            stats = stats_lookup.get(sig) if stats_lookup else None
            score = _score_candidate(
                mode=request.optimization_mode,
                tier=model.tier,
                include_verify=include_verify,
                complexity=complexity,
                analysis=analysis,
                est_cost=est_cost,
                est_lat=est_lat,
                stats=stats,
            )
            candidates.append(
                _Candidate(graph=graph, est_cost_usd=est_cost, est_latency_ms=est_lat, score=score)
            )

    affordable = [c for c in candidates if budget.can_afford(c.est_cost_usd, c.est_latency_ms)]
    chosen = (
        max(affordable, key=lambda c: c.score)
        if affordable
        else min(candidates, key=lambda c: c.est_cost_usd)
    )

    if not affordable:
        chosen_graph = chosen.graph.model_copy(
            update={
                "planning_explanation": chosen.graph.planning_explanation
                + " (budget constrained: selected lowest-cost fallback)"
            }
        )
        return chosen_graph
    return chosen.graph
