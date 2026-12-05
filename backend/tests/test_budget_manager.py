"""Budget manager and cost utility tests."""

import pytest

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


def test_never_exceeds_cost_ceiling():
    manager = BudgetManager(BudgetLimits(max_cost_usd=0.01, timeout_seconds=10, max_escalations=1))
    assert manager.can_afford(0.006, 100)
    assert manager.reserve(0.006)
    assert not manager.can_afford(0.006, 100)
    assert not manager.reserve(0.006)
    manager.commit(0.006, 0.005)
    assert manager.remaining_cost_usd == pytest.approx(0.005)
    assert manager.can_afford(0.005, 100)
