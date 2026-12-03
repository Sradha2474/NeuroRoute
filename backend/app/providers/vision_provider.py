"""Real vision-model adapter. TODO(Phase 4)."""

from app.core.exceptions import NotImplementedFeatureError
from app.providers.base import GenerationRequest, GenerationResult, VisionProvider
from app.schemas.model import ModelInfo


class ConfiguredVisionProvider(VisionProvider):
    def __init__(self, info: ModelInfo) -> None:
        self._info = info

    @property
    def info(self) -> ModelInfo:
        return self._info

    async def describe(self, image: bytes, request: GenerationRequest) -> GenerationResult:
        raise NotImplementedFeatureError("Vision provider", phase=4)
