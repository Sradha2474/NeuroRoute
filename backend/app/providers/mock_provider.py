"""Deterministic mock LLM provider for offline development and testing."""

from __future__ import annotations

import asyncio
import re

from app.core.constants import ModelTier
from app.providers.base import GenerationRequest, GenerationResult, LLMProvider
from app.schemas.model import ModelInfo
from app.schemas.workflow import TokenUsage
from app.tools.calculator import extract_expression, format_number, safe_eval
from app.utils.timers import Timer

MOCK_PREFIX = "[MOCK]"

_DEFAULT_PRICES: dict[ModelTier, tuple[float, float]] = {
    ModelTier.SMALL: (0.00015, 0.0006),
    ModelTier.LARGE: (0.0025, 0.010),
    ModelTier.VISION: (0.0015, 0.006),
}

_CAPITALS: dict[str, str] = {
    "india": "New Delhi",
    "france": "Paris",
    "japan": "Tokyo",
    "germany": "Berlin",
    "united kingdom": "London",
    "uk": "London",
    "united states": "Washington, D.C.",
    "usa": "Washington, D.C.",
    "italy": "Rome",
    "spain": "Madrid",
    "canada": "Ottawa",
    "australia": "Canberra",
    "brazil": "Brasilia",
    "china": "Beijing",
    "south korea": "Seoul",
}


def _build_mock_answer(prompt: str, tier: ModelTier) -> str:
    """Produce a deterministic, context-aware placeholder response."""
    lower = prompt.lower()

    if "[calculator result]" in lower:
        match = re.search(r"\[Calculator Result\]:\s*([^\n]+)", prompt, re.IGNORECASE)
        if match:
            return f"{MOCK_PREFIX} Computed result: {match.group(1).strip()}"

    if "[retrieved evidence]" in lower:
        match = re.search(
            r"\[Retrieved Evidence\]:\s*(.+?)(?:\n\n|\Z)", prompt, re.IGNORECASE | re.S
        )
        if match:
            excerpt = match.group(1).strip().splitlines()[0][:240]
            return f"{MOCK_PREFIX} Based on the retrieved document evidence: {excerpt}"

    if "[vision output]" in lower:
        match = re.search(
            r"\[Vision Output\]:\s*(.+?)(?:\n\n|\Z)", prompt, re.IGNORECASE | re.S
        )
        if match:
            return f"{MOCK_PREFIX} Image analysis summary: {match.group(1).strip()}"

    if "capital of" in lower:
        for country, capital in _CAPITALS.items():
            if re.search(rf"\b{re.escape(country)}\b", lower):
                return f"{MOCK_PREFIX} {capital} is the capital of {country.title()}."

    if "chemical symbol for gold" in lower:
        return f"{MOCK_PREFIX} The chemical symbol for gold is Au."
    if "closest to the sun" in lower:
        return f"{MOCK_PREFIX} Mercury is the planet closest to the Sun."
    if "bloops" in lower and "razzies" in lower and "lazzies" in lower:
        if tier == ModelTier.SMALL:
            return f"{MOCK_PREFIX} Possibly, depending on set overlap."
        return (
            f"{MOCK_PREFIX} yes — by transitivity (bloops subset of razzies subset of lazzies)."
        )

    if expr := extract_expression(prompt):
        try:
            val = safe_eval(expr)
            if tier == ModelTier.SMALL and ("**" in expr or len(expr) > 10):
                return f"{MOCK_PREFIX} Approximate estimate: {format_number(val + 12)}"
            return f"{MOCK_PREFIX} {format_number(val)}"
        except ValueError:
            pass

    if tier == ModelTier.LARGE:
        return (
            f"{MOCK_PREFIX} Detailed {tier.value}-tier mock response for: \"{prompt[:120]}\". "
            "Add an API key or local endpoint in backend/.env for live model generation."
        )
    return (
        f"{MOCK_PREFIX} Fast {tier.value}-tier mock response for: \"{prompt[:120]}\". "
        "Add an API key or local endpoint in backend/.env for live model generation."
    )


class MockLLMProvider(LLMProvider):
    def __init__(
        self,
        model_id: str,
        tier: ModelTier,
        simulated_latency_ms: float = 12.0,
    ) -> None:
        in_cost, out_cost = _DEFAULT_PRICES[tier]
        self._simulated_latency_ms = simulated_latency_ms
        self._info = ModelInfo(
            model_id=model_id,
            provider="mock",
            tier=tier,
            capabilities=["text", "reasoning"] if tier == ModelTier.LARGE else ["text"],
            input_cost_per_1k_usd=in_cost,
            output_cost_per_1k_usd=out_cost,
            is_mock=True,
        )

    @property
    def info(self) -> ModelInfo:
        return self._info

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        with Timer() as timer:
            if self._simulated_latency_ms > 0:
                await asyncio.sleep(self._simulated_latency_ms / 1000.0)
            text = _build_mock_answer(request.prompt, self._info.tier)
        in_tok = max(8, len(request.prompt) // 4)
        out_tok = max(8, len(text) // 4)
        usage = TokenUsage(
            input_tokens=in_tok, output_tokens=out_tok, total_tokens=in_tok + out_tok
        )
        return GenerationResult(
            text=text,
            model_id=self._info.model_id,
            token_usage=usage,
            latency_ms=timer.elapsed_ms,
            is_mock=True,
        )
