"""Builds providers from configuration. Phase 0 only builds mocks."""

from app.core.constants import ModelTier
from app.providers.base import LLMProvider
from app.providers.mock_provider import MockLLMProvider


def build_llm_providers() -> dict[str, LLMProvider]:
    """TODO(Phase 2): read provider definitions from environment/config file."""
    providers = [
        MockLLMProvider("mock-small", ModelTier.SMALL),
        MockLLMProvider("mock-large", ModelTier.LARGE),
    ]
    return {p.info.model_id: p for p in providers}
