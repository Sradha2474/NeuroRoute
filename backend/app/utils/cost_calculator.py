"""Token cost estimation from registry prices."""

from app.schemas.model import ModelInfo
from app.schemas.workflow import TokenUsage


def estimate_cost_usd(model: ModelInfo, usage: TokenUsage | None) -> float | None:
    """Return None (unknown), never 0, when usage or prices are missing."""
    if (
        usage is None
        or model.input_cost_per_1k_usd is None
        or model.output_cost_per_1k_usd is None
    ):
        return None
    return (
        usage.input_tokens * model.input_cost_per_1k_usd
        + usage.output_tokens * model.output_cost_per_1k_usd
    ) / 1000
