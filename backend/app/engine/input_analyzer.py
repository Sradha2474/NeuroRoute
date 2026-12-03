"""Detects what a request needs (documents, math, images)."""

from dataclasses import dataclass

from app.core.constants import TaskCategory
from app.core.exceptions import NotImplementedFeatureError
from app.schemas.query import QueryRequest


@dataclass(frozen=True)
class AnalysisResult:
    task_category: TaskCategory
    needs_retrieval: bool
    needs_calculator: bool
    needs_vision: bool
    signals: tuple[str, ...] = ()


def analyze_input(request: QueryRequest) -> AnalysisResult:
    """TODO(Phase 1): attachment types + lexical/math signals; no LLM call needed."""
    raise NotImplementedFeatureError("Input analyzer", phase=1)
