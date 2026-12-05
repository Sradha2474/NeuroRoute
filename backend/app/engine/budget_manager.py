"""Tracks spend, wall-clock timeout and escalations against hard limits."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class BudgetLimits:
    max_cost_usd: float
    timeout_seconds: int
    max_escalations: int


class BudgetManager:
    """Thread-safe reserve/commit budget tracker so parallel nodes cannot overspend."""

    def __init__(self, limits: BudgetLimits) -> None:
        self.limits = limits
        self._lock = threading.Lock()
        self._started = time.perf_counter()
        self._reserved_usd = 0.0
        self._spent_usd = 0.0

    @property
    def spent_usd(self) -> float:
        with self._lock:
            return self._spent_usd

    @property
    def reserved_usd(self) -> float:
        with self._lock:
            return self._reserved_usd

    @property
    def remaining_cost_usd(self) -> float:
        with self._lock:
            return max(0.0, self.limits.max_cost_usd - self._spent_usd - self._reserved_usd)

    @property
    def elapsed_ms(self) -> float:
        return (time.perf_counter() - self._started) * 1000.0

    @property
    def remaining_timeout_ms(self) -> float:
        return max(0.0, (self.limits.timeout_seconds * 1000.0) - self.elapsed_ms)

    def can_afford(self, estimated_cost_usd: float, estimated_latency_ms: float) -> bool:
        with self._lock:
            cost_ok = (self._spent_usd + self._reserved_usd + estimated_cost_usd) <= (
                self.limits.max_cost_usd + 1e-12
            )
            time_ok = estimated_latency_ms <= self.remaining_timeout_ms
            return cost_ok and time_ok

    def reserve(self, estimated_cost_usd: float) -> bool:
        with self._lock:
            if (self._spent_usd + self._reserved_usd + estimated_cost_usd) > (
                self.limits.max_cost_usd + 1e-12
            ):
                return False
            self._reserved_usd += max(0.0, estimated_cost_usd)
            return True

    def commit(self, reserved_cost_usd: float, actual_cost_usd: float | None) -> None:
        with self._lock:
            self._reserved_usd = max(0.0, self._reserved_usd - max(0.0, reserved_cost_usd))
            if actual_cost_usd is not None:
                self._spent_usd += max(0.0, actual_cost_usd)

    def record(self, cost_usd: float) -> None:
        with self._lock:
            self._spent_usd += max(0.0, cost_usd)
