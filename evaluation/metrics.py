"""Benchmark grading and metric aggregation (with full overhead accounting)."""

from __future__ import annotations

import math
import re
from statistics import mean

from app.schemas.benchmark import Pipeline, PipelineMetrics

_NUMBER_RE = re.compile(r"[-+]?\d+(?:\.\d+)?")
_MOCK_TAG_RE = re.compile(r"^\[MOCK\]\s*", re.IGNORECASE)


def _normalize_text(value: str) -> str:
    cleaned = _MOCK_TAG_RE.sub("", value.strip())
    cleaned = re.sub(r"\s+", " ", cleaned).strip().rstrip(".")
    return cleaned.lower()


def grade(answer: str | None, expected: str | None, grading: str) -> bool | None:
    """Grade one answer against expected ground truth. Returns None when ungraded."""
    if grading == "manual" or expected is None:
        return None
    if not answer:
        return False

    if grading == "exact_match":
        norm_ans = _normalize_text(answer)
        norm_exp = _normalize_text(expected)
        if norm_ans == norm_exp:
            return True
        # Also accept structured answer sentences ending/starting with the exact token (e.g. "yes — ...").
        first_token = re.split(r"[\s—\-:,.;]+", norm_ans)[0] if norm_ans else ""
        return first_token == norm_exp or norm_ans.endswith(f"is {norm_exp}")

    if grading == "contains":
        return expected.lower() in answer.lower()

    if grading == "numeric":
        try:
            exp_val = float(expected)
        except ValueError:
            return False
        for token in _NUMBER_RE.findall(answer):
            try:
                if math.isclose(float(token), exp_val, rel_tol=1e-3, abs_tol=1e-3):
                    return True
            except ValueError:
                continue
        return False

    raise ValueError(f"Unsupported grading mode: {grading}")


def aggregate(pipeline: Pipeline, results: list[dict]) -> PipelineMetrics:
    """Aggregate accuracy, latency, tokens, cost, escalation, failure, and recovery rates."""
    sample_count = len(results)
    graded = [r for r in results if r.get("correct") is not None]
    graded_count = len(graded)
    accuracy = (
        round(sum(1 for r in graded if r["correct"]) / graded_count, 4)
        if graded_count > 0
        else None
    )

    latencies = [float(r["latency_ms"]) for r in results if r.get("latency_ms") is not None]
    mean_latency = round(mean(latencies), 2) if latencies else None

    tokens = [int(r["total_tokens"]) for r in results if r.get("total_tokens") is not None]
    total_tokens = sum(tokens) if tokens else None

    costs = [float(r["cost_usd"]) for r in results if r.get("cost_usd") is not None]
    total_cost = round(sum(costs), 6) if costs else None

    escalated = sum(1 for r in results if (r.get("escalation_count") or 0) > 0)
    failed = sum(1 for r in results if r.get("failed"))
    recovered = sum(1 for r in results if (r.get("escalation_count") or 0) > 0 and not r.get("failed"))

    return PipelineMetrics(
        pipeline=pipeline,
        sample_count=sample_count,
        graded_count=graded_count,
        accuracy=accuracy,
        mean_latency_ms=mean_latency,
        total_tokens=total_tokens,
        total_cost_usd=total_cost,
        escalation_rate=round(escalated / sample_count, 4) if sample_count else None,
        failure_rate=round(failed / sample_count, 4) if sample_count else None,
        recovery_rate=round(recovered / escalated, 4) if escalated else 0.0 if sample_count else None,
    )
