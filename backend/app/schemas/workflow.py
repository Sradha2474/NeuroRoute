"""Workflow DAG contract. Mirrors frontend/src/types/workflow.ts."""

import networkx as nx
from pydantic import BaseModel, Field, model_validator

from app.core.constants import NodeStatus, NodeType, OptimizationMode, StreamEventType


class TokenUsage(BaseModel):
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    total_tokens: int = Field(ge=0)


class WorkflowNode(BaseModel):
    node_id: str = Field(min_length=1)
    node_type: NodeType
    component_id: str
    dependencies: list[str] = Field(default_factory=list)
    input_refs: list[str] = Field(default_factory=list)
    status: NodeStatus = NodeStatus.PENDING
    duration_ms: float | None = Field(None, ge=0)
    output_refs: list[str] = Field(default_factory=list)
    token_usage: TokenUsage | None = None
    cost_usd: float | None = Field(None, ge=0)
    error: str | None = None


class WorkflowEdge(BaseModel):
    source: str
    target: str


class WorkflowGraph(BaseModel):
    """A validated DAG. Replanning creates a new revision; it never adds back-edges."""

    workflow_id: str
    revision: int = Field(1, ge=1)
    parent_workflow_id: str | None = None
    nodes: list[WorkflowNode] = Field(min_length=1)
    edges: list[WorkflowEdge] = Field(default_factory=list)
    optimization_mode: OptimizationMode
    estimated_cost_usd: float | None = Field(None, ge=0)
    estimated_latency_ms: float | None = Field(None, ge=0)
    planning_explanation: str

    @model_validator(mode="after")
    def validate_dag(self) -> "WorkflowGraph":
        ids = [n.node_id for n in self.nodes]
        known = set(ids)
        if len(ids) != len(known):
            raise ValueError("node_id values must be unique")
        edges = {(e.source, e.target) for e in self.edges}
        if any(s not in known or t not in known for s, t in edges):
            raise ValueError("edges must reference existing nodes")
        declared = {(dep, n.node_id) for n in self.nodes for dep in n.dependencies}
        if declared != edges:
            raise ValueError("edges must match node dependencies exactly")
        graph = nx.DiGraph(list(edges))
        if not nx.is_directed_acyclic_graph(graph):
            raise ValueError("workflow graph must be acyclic")
        return self


class StreamEvent(BaseModel):
    """One Server-Sent Event payload."""

    type: StreamEventType
    execution_id: str
    node: WorkflowNode | None = None
    replay: bool = False
