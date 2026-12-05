"""Escalation and verification tests."""

from app.core.constants import ModelTier, NodeType, TerminationReason, VerificationStatus
from app.engine.budget_manager import BudgetLimits, BudgetManager
from app.engine.complexity_estimator import estimate_complexity
from app.engine.confidence_checker import verify_answer
from app.engine.escalation_engine import decide
from app.engine.input_analyzer import analyze_input
from app.schemas.execution import VerificationCheck, VerificationReport
from app.schemas.model import ModelInfo
from app.schemas.query import QueryRequest
from app.schemas.workflow import WorkflowEdge, WorkflowGraph, WorkflowNode


def _models():
    return [
        ModelInfo(
            model_id="mock-small",
            provider="mock",
            tier=ModelTier.SMALL,
            input_cost_per_1k_usd=0.00015,
            output_cost_per_1k_usd=0.0006,
            is_mock=True,
        ),
        ModelInfo(
            model_id="mock-large",
            provider="mock",
            tier=ModelTier.LARGE,
            input_cost_per_1k_usd=0.0025,
            output_cost_per_1k_usd=0.010,
            is_mock=True,
        ),
    ]


def _small_graph() -> WorkflowGraph:
    return WorkflowGraph(
        workflow_id="w1",
        revision=1,
        nodes=[
            WorkflowNode(node_id="synth", node_type=NodeType.SMALL_LLM, component_id="mock-small"),
            WorkflowNode(
                node_id="verify",
                node_type=NodeType.VERIFICATION,
                component_id="confidence_checker",
                dependencies=["synth"],
            ),
        ],
        edges=[WorkflowEdge(source="synth", target="verify")],
        optimization_mode="balanced",
        planning_explanation="initial",
    )


def test_escalates_on_verification_failure_and_stops_at_max_attempts():
    req = QueryRequest(query="What is 17 * 24 + 9?")
    analysis = analyze_input(req)
    complexity = estimate_complexity(req.query, analysis)
    budget = BudgetManager(BudgetLimits(max_cost_usd=0.05, timeout_seconds=30, max_escalations=1))
    failed_report = VerificationReport(
        status=VerificationStatus.FAILED,
        checks=[
            VerificationCheck(
                name="arithmetic_recheck",
                status=VerificationStatus.FAILED,
                detail="Mismatch",
            )
        ],
    )

    first = decide(
        _small_graph(),
        failed_report,
        budget,
        attempts=0,
        models=_models(),
        request=req,
        analysis=analysis,
        complexity=complexity,
    )
    assert first.escalate is True
    assert first.next_graph is not None
    assert first.next_graph.revision == 2
    assert any(n.node_type == NodeType.LARGE_LLM for n in first.next_graph.nodes)

    second = decide(
        first.next_graph,
        failed_report,
        budget,
        attempts=1,
        models=_models(),
        request=req,
        analysis=analysis,
        complexity=complexity,
    )
    assert second.escalate is False
    assert second.termination_reason == TerminationReason.MAX_ESCALATIONS


def test_verification_checks_arithmetic_deterministically():
    ok = verify_answer("What is 17 * 24 + 9?", "The answer is 417.", [])
    assert ok.status == VerificationStatus.PASSED

    bad = verify_answer("What is 17 * 24 + 9?", "The answer is 500.", [])
    assert bad.status == VerificationStatus.FAILED
