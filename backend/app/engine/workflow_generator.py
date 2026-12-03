"""Builds a task-specific DAG at runtime. The project's core innovation."""

from app.core.exceptions import NotImplementedFeatureError
from app.engine.budget_manager import BudgetLimits
from app.engine.complexity_estimator import ComplexityEstimate
from app.engine.input_analyzer import AnalysisResult
from app.schemas.model import ModelInfo
from app.schemas.query import QueryRequest
from app.schemas.workflow import WorkflowGraph


def generate_workflow(
    request: QueryRequest,
    analysis: AnalysisResult,
    complexity: ComplexityEstimate,
    models: list[ModelInfo],
    limits: BudgetLimits,
) -> WorkflowGraph:
    """TODO(Phase 1): compose candidate graphs, drop unaffordable ones, score the rest.

    TODO(Phase 5): score with historical success rates from the learning engine.
    """
    raise NotImplementedFeatureError("Workflow generator", phase=1)
