"""Budget manager and cost utility tests."""

import pytest

from app.core.exceptions import NotImplementedFeatureError
from app.engine.budget_manager import BudgetLimits, BudgetManager
from app.schemas.model import ModelInfo
from app.schemas.workflow import TokenUsage
from app.utils.cost_calculator import estimate_cost_usd


def test_unknown_price_gives_unknown_cost_not_zero():
    model = ModelInfo(model_id="m", provider="p", tier="small")
    usage = TokenUsage(input_tokens=10, output_tokens=10, total_tokens=20)
    assert estimate_cost_usd(model, usage) is None


def test_cost_from_registry_prices():
    model = ModelInfo(
        model_id="fixture",
        provider="p",
        tier="small",
        input_cost_per_1k_usd=1.0,
        output_cost_per_1k_usd=2.0,
    )
    usage = TokenUsage(input_tokens=500, output_tokens=250, total_tokens=750)
    assert estimate_cost_usd(model, usage) == pytest.approx(1.0)


def test_placeholder_fails_loudly():
    manager = BudgetManager(BudgetLimits(0.01, 10, 1))
    with pytest.raises(NotImplementedFeatureError):
        manager.can_afford(0.001, 100)


@pytest.mark.skip(reason="Phase 1: budget manager not implemented")
def test_never_exceeds_cost_ceiling(): ...
