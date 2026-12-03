"""In-memory catalogue of available models."""

from app.providers.base import LLMProvider
from app.providers.provider_factory import build_llm_providers
from app.schemas.model import ModelInfo


class ModelRegistry:
    def __init__(self, providers: dict[str, LLMProvider]) -> None:
        self._providers = providers

    def list_models(self) -> list[ModelInfo]:
        return [p.info for p in self._providers.values()]

    def get(self, model_id: str) -> LLMProvider:
        return self._providers[model_id]

    # TODO(Phase 2): health tracking / mark providers unavailable after failures.


model_registry = ModelRegistry(build_llm_providers())
