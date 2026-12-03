"""Historical statistics used to bias future planning."""

from dataclasses import dataclass

from app.core.exceptions import NotImplementedFeatureError


@dataclass(frozen=True)
class ComponentStats:
    samples: int
    success_rate: float | None
    ewma_latency_ms: float | None
    ewma_cost_usd: float | None
    failure_rate: float | None
    escalation_rate: float | None


def get_stats(task_category: str, workflow_signature: str) -> ComponentStats:
    """TODO(Phase 5): moving averages and smoothed success rates.

    Rules: ignore execution_mode == "mock"; count success only from known_correct or
    deterministic verification, never from an unverified model answer.
    """
    raise NotImplementedFeatureError("Learning engine", phase=5)
