"""In-memory catalogue of available models with health tracking and fault injection."""

from __future__ import annotations

from app.core.constants import ModelTier
from app.providers.base import LLMProvider
from app.providers.provider_factory import build_llm_providers
from app.schemas.model import ModelInfo


class ModelRegistry:
    def __init__(self, providers: dict[str, LLMProvider]) -> None:
        self._providers = providers
        self._unavailable: dict[str, str] = {}
        self._fault_once: set[str] = set()

    def list_models(self) -> list[ModelInfo]:
        result: list[ModelInfo] = []
        for model_id, provider in self._providers.items():
            info = provider.info.model_copy(update={"available": model_id not in self._unavailable})
            result.append(info)
        return result

    def get(self, model_id: str) -> LLMProvider:
        return self._providers[model_id]

    def has_model(self, model_id: str) -> bool:
        return model_id in self._providers

    def find_by_tier(self, tier: ModelTier, only_available: bool = True) -> list[ModelInfo]:
        return [
            m for m in self.list_models() if m.tier == tier and (not only_available or m.available)
        ]

    def mark_unavailable(self, model_id: str, reason: str = "provider_error") -> None:
        if model_id in self._providers:
            self._unavailable[model_id] = reason

    def mark_available(self, model_id: str) -> None:
        self._unavailable.pop(model_id, None)

    def reset_availability(self) -> None:
        self._unavailable.clear()
        self._fault_once.clear()

    def inject_fault_once(self, model_id: str) -> None:
        if model_id in self._providers:
            self._fault_once.add(model_id)

    def consume_fault_once(self, model_id: str) -> bool:
        if model_id in self._fault_once:
            self._fault_once.discard(model_id)
            return True
        return False

    def pending_faults(self) -> list[str]:
        return sorted(self._fault_once)

    def is_mock_only(self) -> bool:
        models = self.list_models()
        return bool(models) and all(m.is_mock for m in models)


model_registry = ModelRegistry(build_llm_providers())
