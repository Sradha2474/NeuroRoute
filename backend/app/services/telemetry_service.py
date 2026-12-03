"""Collects per-node tokens, cost, latency and failures."""

from app.core.exceptions import NotImplementedFeatureError


def record_node_telemetry() -> None:
    """TODO(Phase 3): aggregate node telemetry, including failed calls."""
    raise NotImplementedFeatureError("Telemetry", phase=3)
