"""Scores task complexity in [0, 1]."""

from dataclasses import dataclass

from app.core.exceptions import NotImplementedFeatureError
from app.engine.input_analyzer import AnalysisResult


@dataclass(frozen=True)
class ComplexityEstimate:
    score: float
    reasons: tuple[str, ...]


def estimate_complexity(query: str, analysis: AnalysisResult) -> ComplexityEstimate:
    """TODO(Phase 1): transparent weighted features; later a scikit-learn classifier."""
    raise NotImplementedFeatureError("Complexity estimator", phase=1)
