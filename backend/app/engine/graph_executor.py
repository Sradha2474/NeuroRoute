"""Executes a validated DAG with asyncio, respecting dependencies."""

from collections.abc import AsyncIterator

from app.core.exceptions import NotImplementedFeatureError
from app.engine.budget_manager import BudgetManager
from app.schemas.workflow import StreamEvent, WorkflowGraph


class GraphExecutor:
    async def execute(
        self, graph: WorkflowGraph, budget: BudgetManager
    ) -> AsyncIterator[StreamEvent]:
        """TODO(Phase 3): topological batches, parallel ready nodes, per-node timeout,
        output propagation, skip descendants of failed nodes."""
        raise NotImplementedFeatureError("Graph executor", phase=3)
