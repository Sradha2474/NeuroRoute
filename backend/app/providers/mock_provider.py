"""Deterministic development provider. Performs NO inference."""

from app.core.constants import ModelTier
from app.providers.base import GenerationRequest, GenerationResult, LLMProvider
from app.schemas.model import ModelInfo
from app.utils.timers import Timer

MOCK_PREFIX = "[MOCK]"


class MockLLMProvider(LLMProvider):
    def __init__(self, model_id: str, tier: ModelTier) -> None:
        self._info = ModelInfo(
            model_id=model_id,
            provider="mock",
            tier=tier,
            capabilities=["text"],
            is_mock=True,
        )

    @property
    def info(self) -> ModelInfo:
        return self._info

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        with Timer() as timer:
            text = (
                f"{MOCK_PREFIX} No AI model was called. This placeholder confirms that the "
                f"request reached the backend ({len(request.prompt)} characters received)."
            )
        return GenerationResult(
            text=text,
            model_id=self._info.model_id,
            token_usage=None,
            latency_ms=timer.elapsed_ms,
            is_mock=True,
        )
