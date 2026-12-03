"""Model registry contract. Mirrors frontend/src/types/models.ts."""

from pydantic import BaseModel, Field

from app.core.constants import ModelTier


class ModelInfo(BaseModel):
    model_id: str
    provider: str
    tier: ModelTier
    capabilities: list[str] = Field(default_factory=list)
    # None means unknown / not applicable. Never guess prices.
    input_cost_per_1k_usd: float | None = Field(None, ge=0)
    output_cost_per_1k_usd: float | None = Field(None, ge=0)
    available: bool = True
    is_mock: bool = False


class ModelList(BaseModel):
    items: list[ModelInfo]
