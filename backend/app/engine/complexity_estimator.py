"""Transparent weighted task complexity scoring in [0, 1]."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.core.constants import TaskCategory
from app.engine.input_analyzer import AnalysisResult

_REASONING_RE = re.compile(
    r"\b(compare|contrast|analyze|analyse|prove|necessarily|trade-?off|"
    r"architect|design|evaluate|justify|derive|multi-?step)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ComplexityEstimate:
    score: float
    reasons: tuple[str, ...]


def estimate_complexity(
    query: str,
    analysis: AnalysisResult,
    learned_prob: float | None = None,
) -> ComplexityEstimate:
    """Compute a deterministic complexity score, blended with scikit-learn when trained."""
    score = 0.12
    reasons: list[str] = ["base:0.12"]

    word_count = len(query.split())
    if word_count >= 40:
        score += 0.22
        reasons.append("long_prompt:+0.22")
    elif word_count >= 18:
        score += 0.12
        reasons.append("medium_prompt:+0.12")

    clause_count = max(1, len(re.split(r"[.?!;\n]+", query.strip())) - 1)
    if clause_count >= 3:
        score += 0.14
        reasons.append("multi_clause:+0.14")

    if _REASONING_RE.search(query):
        score += 0.24
        reasons.append("reasoning_cue:+0.24")

    tool_count = sum([analysis.needs_calculator, analysis.needs_retrieval, analysis.needs_vision])
    if tool_count >= 2:
        score += 0.25
        reasons.append("multi_tool:+0.25")
    elif tool_count == 1:
        score += 0.12
        reasons.append("single_tool:+0.12")

    if analysis.task_category == TaskCategory.COMPLEX_REASONING:
        score += 0.16
        reasons.append("category_reasoning:+0.16")

    heuristic = min(1.0, max(0.0, score))
    if learned_prob is not None:
        blended = (0.55 * heuristic) + (0.45 * learned_prob)
        reasons.append(f"learned_sklearn:{learned_prob:.2f}")
        bounded = round(min(1.0, max(0.0, blended)), 4)
    else:
        bounded = round(heuristic, 4)

    return ComplexityEstimate(score=bounded, reasons=tuple(reasons))
