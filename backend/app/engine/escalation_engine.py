"""Decides whether to terminate or replan with a stronger pathway."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.constants import ModelTier, NodeType, TerminationReason, VerificationStatus
from app.engine.budget_manager import BudgetManager
from app.engine.complexity_estimator import ComplexityEstimate
from app.engine.input_analyzer import AnalysisResult
from app.engine.workflow_generator import generate_workflow
from app.schemas.execution import VerificationReport
from app.schemas.model import ModelInfo
from app.schemas.query import QueryRequest
from app.schemas.workflow import WorkflowGraph


@dataclass(frozen=True)
class EscalationDecision:
    escalate: bool
    termination_reason: TerminationReason | None
    next_graph: WorkflowGraph | None = None


def decide(
    graph: WorkflowGraph,
    report: VerificationReport,
    budget: BudgetManager,
    attempts: int,
    *,
    models: list[ModelInfo] | None = None,
    request: QueryRequest | None = None,
    analysis: AnalysisResult | None = None,
    complexity: ComplexityEstimate | None = None,
    provider_failed: bool = False,
) -> EscalationDecision:
    """Create a new graph revision on verification/provider failure if budget permits."""
    if report.status == VerificationStatus.PASSED and not provider_failed:
        return EscalationDecision(escalate=False, termination_reason=TerminationReason.VERIFIED)

    if attempts >= budget.limits.max_escalations:
        return EscalationDecision(
            escalate=False, termination_reason=TerminationReason.MAX_ESCALATIONS
        )

    if budget.remaining_timeout_ms <= 200.0:
        return EscalationDecision(escalate=False, termination_reason=TerminationReason.TIMEOUT)

    if budget.remaining_cost_usd <= 0.0:
        return EscalationDecision(
            escalate=False, termination_reason=TerminationReason.BUDGET_EXHAUSTED
        )

    used_large = any(n.node_type == NodeType.LARGE_LLM for n in graph.nodes)
    available_models = [m for m in (models or []) if m.available]
    if not available_models:
        return EscalationDecision(escalate=False, termination_reason=TerminationReason.NO_PROVIDER)

    target_tier = (
        ModelTier.LARGE
        if any(m.tier == ModelTier.LARGE for m in available_models)
        else available_models[0].tier
    )
    if used_large and not provider_failed:
        # Already ran the strongest available tier and verification still failed.
        return EscalationDecision(escalate=False, termination_reason=TerminationReason.UNVERIFIED)

    if request is None or analysis is None or complexity is None:
        return EscalationDecision(escalate=False, termination_reason=TerminationReason.UNVERIFIED)

    next_graph = generate_workflow(
        request=request,
        analysis=analysis,
        complexity=complexity,
        models=available_models,
        limits=budget.limits,
        parent_workflow_id=graph.workflow_id,
        revision=graph.revision + 1,
        force_tier=target_tier,
    )
    est_cost = next_graph.estimated_cost_usd or 0.0
    est_lat = next_graph.estimated_latency_ms or 0.0
    if not budget.can_afford(est_cost, est_lat):
        reason = (
            TerminationReason.TIMEOUT
            if est_lat > budget.remaining_timeout_ms
            else TerminationReason.BUDGET_EXHAUSTED
        )
        return EscalationDecision(escalate=False, termination_reason=reason)

    return EscalationDecision(escalate=True, termination_reason=None, next_graph=next_graph)
