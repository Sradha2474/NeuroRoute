"""Graph contract validation (real) and generator behaviour (Phase 1)."""

import pytest
from pydantic import ValidationError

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


def test_accepts_valid_dag():
    assert _graph([_node("a"), _node("b", ["a"])], [("a", "b")])


@pytest.mark.parametrize(
    ("nodes", "edges"),
    [
        ([_node("a", ["b"]), _node("b", ["a"])], [("b", "a"), ("a", "b")]),  # cycle
        ([_node("a", ["a"])], [("a", "a")]),  # self-loop
        ([_node("a"), _node("a")], []),  # duplicate id
        ([_node("a", ["ghost"])], [("ghost", "a")]),  # unknown node
        ([_node("a"), _node("b", ["a"])], []),  # dependency without edge
    ],
)
def test_rejects_invalid_graphs(nodes, edges):
    with pytest.raises(ValidationError):
        _graph(nodes, edges)


@pytest.mark.skip(reason="Phase 1: workflow generator not implemented")
def test_simple_query_selects_small_model_only(): ...
