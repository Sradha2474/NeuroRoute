"""Vendor-neutral provider interfaces. Nothing here names a specific AI vendor."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.schemas.model import ModelInfo
from app.schemas.workflow import TokenUsage


@dataclass(frozen=True)
class GenerationRequest:
    prompt: str
    system: str | None = None
    max_output_tokens: int = 1024
    timeout_seconds: float = 30.0


@dataclass(frozen=True)
class GenerationResult:
    text: str
    model_id: str
    # None when the provider does not report usage. Do not invent it.
    token_usage: TokenUsage | None
    latency_ms: float
    is_mock: bool = False


class LLMProvider(ABC):
    @property
    @abstractmethod
    def info(self) -> ModelInfo: ...

    @abstractmethod
    async def generate(self, request: GenerationRequest) -> GenerationResult:
        """Raise ProviderUnavailableError on failure so the engine can replan."""


class VisionProvider(ABC):
    @property
    @abstractmethod
    def info(self) -> ModelInfo: ...

    @abstractmethod
    async def describe(self, image: bytes, request: GenerationRequest) -> GenerationResult: ...
