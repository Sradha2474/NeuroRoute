"""Graph contract validation and workflow generator behaviour."""

import pytest
from pydantic import ValidationError

from app.core.constants import AttachmentKind, ModelTier, NodeType, OptimizationMode
from app.engine.budget_manager import BudgetLimits
from app.engine.complexity_estimator import estimate_complexity
from app.engine.input_analyzer import analyze_input
from app.engine.workflow_generator import generate_workflow
from app.schemas.model import ModelInfo
from app.schemas.query import AttachmentRef, QueryRequest
from app.schemas.workflow import WorkflowEdge, WorkflowGraph, WorkflowNode


def _node(node_id: str, deps: list[str] | None = None) -> WorkflowNode:
    return WorkflowNode(
        node_id=node_id, node_type="small_llm", component_id="mock", dependencies=deps or []
    )


def _graph(nodes, edges) -> WorkflowGraph:
    return WorkflowGraph(
        workflow_id="w",
        nodes=nodes,
        edges=[WorkflowEdge(source=s, target=t) for s, t in edges],
        optimization_mode="balanced",
        planning_explanation="test fixture",
    )


def _models() -> list[ModelInfo]:
    return [
        ModelInfo(
            model_id="small-m",
            provider="mock",
            tier=ModelTier.SMALL,
            input_cost_per_1k_usd=0.00015,
            output_cost_per_1k_usd=0.0006,
            is_mock=True,
        ),
        ModelInfo(
            model_id="large-m",
            provider="mock",
            tier=ModelTier.LARGE,
            input_cost_per_1k_usd=0.0025,
            output_cost_per_1k_usd=0.010,
            is_mock=True,
        ),
    ]


def test_accepts_valid_dag():
    assert _graph([_node("a"), _node("b", ["a"])], [("a", "b")])


@pytest.mark.parametrize(
    ("nodes", "edges"),
    [
        ([_node("a", ["b"]), _node("b", ["a"])], [("b", "a"), ("a", "b")]),
        ([_node("a", ["a"])], [("a", "a")]),
        ([_node("a"), _node("a")], []),
        ([_node("a", ["ghost"])], [("ghost", "a")]),
        ([_node("a"), _node("b", ["a"])], []),
    ],
)
def test_rejects_invalid_graphs(nodes, edges):
    with pytest.raises(ValidationError):
        _graph(nodes, edges)


def test_simple_query_selects_small_model_and_high_accuracy_selects_large():
    simple = QueryRequest(
        query="What is the chemical symbol for gold?", optimization_mode=OptimizationMode.LOW_COST
    )
    analysis = analyze_input(simple)
    complexity = estimate_complexity(simple.query, analysis)
    low_graph = generate_workflow(
        simple, analysis, complexity, _models(), BudgetLimits(0.05, 30, 1)
    )
    assert any(n.node_type == NodeType.SMALL_LLM for n in low_graph.nodes)
    assert not any(n.node_type == NodeType.LARGE_LLM for n in low_graph.nodes)

    high = QueryRequest(query=simple.query, optimization_mode=OptimizationMode.HIGH_ACCURACY)
    high_graph = generate_workflow(high, analysis, complexity, _models(), BudgetLimits(0.05, 30, 1))
    assert any(n.node_type == NodeType.LARGE_LLM for n in high_graph.nodes)
    assert any(n.node_type == NodeType.VERIFICATION for n in high_graph.nodes)


def test_multitool_query_creates_parallel_tool_branches():
    req = QueryRequest(
        query="Calculate 15 * 8 from the attached PDF",
        attachments=[AttachmentRef(file_id="1" * 32, kind=AttachmentKind.PDF, filename="a.pdf")],
    )
    analysis = analyze_input(req)
    complexity = estimate_complexity(req.query, analysis)
    graph = generate_workflow(req, analysis, complexity, _models(), BudgetLimits(0.05, 30, 1))
    types = {n.node_type for n in graph.nodes}
    assert {NodeType.CALCULATOR, NodeType.RETRIEVAL, NodeType.VERIFICATION}.issubset(types)
    synth = next(n for n in graph.nodes if n.node_type in (NodeType.SMALL_LLM, NodeType.LARGE_LLM))
    assert set(synth.dependencies) == {"calc", "retrieve"}
