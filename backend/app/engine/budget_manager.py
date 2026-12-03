"""Tracks spend, time and escalations against hard limits."""

from dataclasses import dataclass

from app.core.exceptions import NotImplementedFeatureError


@dataclass(frozen=True)
class BudgetLimits:
    max_cost_usd: float
    timeout_seconds: int
    max_escalations: int


class BudgetManager:
    def __init__(self, limits: BudgetLimits) -> None:
        self.limits = limits

    def can_afford(self, estimated_cost_usd: float, estimated_latency_ms: float) -> bool:
        """TODO(Phase 1): reserve before execution so parallel nodes cannot overspend."""
        raise NotImplementedFeatureError("Budget manager", phase=1)

    def record(self, cost_usd: float) -> None:
        """TODO(Phase 1): include failed calls and verification overhead."""
        raise NotImplementedFeatureError("Budget manager", phase=1)
