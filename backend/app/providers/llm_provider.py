"""Real LLM adapter (LiteLLM or direct SDK). TODO(Phase 2)."""

from app.core.exceptions import NotImplementedFeatureError
from app.providers.base import GenerationRequest, GenerationResult, LLMProvider
from app.schemas.model import ModelInfo


class ConfiguredLLMProvider(LLMProvider):
    """Adapter configured entirely from settings: model name, endpoint, key, prices.

    TODO(Phase 2): bounded retries, per-call timeout, real token usage.
    """

    def __init__(self, info: ModelInfo) -> None:
        self._info = info

    @property
    def info(self) -> ModelInfo:
        return self._info

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        raise NotImplementedFeatureError("Real LLM provider", phase=2)
