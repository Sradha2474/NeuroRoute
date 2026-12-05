"""Builds configured live or mock providers from environment settings."""

from __future__ import annotations

from urllib.parse import urlparse

from app.core.config import Settings, get_settings
from app.core.constants import ModelTier
from app.providers.base import LLMProvider, VisionProvider
from app.providers.llm_provider import ConfiguredLLMProvider
from app.providers.mock_provider import MockLLMProvider
from app.providers.vision_provider import ConfiguredVisionProvider
from app.schemas.model import ModelInfo

DEFAULT_OPENAI_COMPAT_URL = "https://api.openai.com/v1"


def _is_local_url(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return host in ("localhost", "127.0.0.1", "::1")


def _provider_label(base_url: str) -> str:
    host = (urlparse(base_url).hostname or "").lower()
    if "groq.com" in host:
        return "groq"
    if "generativelanguage.googleapis.com" in host:
        return "gemini"
    if "openrouter.ai" in host:
        return "openrouter"
    if "openai.com" in host:
        return "openai"
    if _is_local_url(base_url):
        return "local"
    return "configured"


def _is_usable(model: str | None, base_url: str, api_key: str | None) -> bool:
    if not model:
        return False
    return bool(api_key and api_key.strip()) or _is_local_url(base_url)


def build_llm_providers(settings: Settings | None = None) -> dict[str, LLMProvider]:
    """Build live OpenAI-compatible providers when configured; otherwise mock providers."""
    cfg = settings or get_settings()
    providers: list[LLMProvider] = []

    small_url = cfg.small_llm_base_url or cfg.llm_base_url or DEFAULT_OPENAI_COMPAT_URL
    small_key = cfg.small_llm_api_key or cfg.llm_api_key
    if _is_usable(cfg.small_llm_model, small_url, small_key):
        assert cfg.small_llm_model is not None
        providers.append(
            ConfiguredLLMProvider(
                info=ModelInfo(
                    model_id=cfg.small_llm_model,
                    provider=_provider_label(small_url),
                    tier=ModelTier.SMALL,
                    capabilities=["text"],
                    input_cost_per_1k_usd=cfg.small_llm_input_cost_per_1k,
                    output_cost_per_1k_usd=cfg.small_llm_output_cost_per_1k,
                    is_mock=False,
                ),
                base_url=small_url,
                api_key=small_key,
            )
        )

    large_url = cfg.large_llm_base_url or cfg.llm_base_url or DEFAULT_OPENAI_COMPAT_URL
    large_key = cfg.large_llm_api_key or cfg.llm_api_key
    if _is_usable(cfg.large_llm_model, large_url, large_key):
        assert cfg.large_llm_model is not None
        providers.append(
            ConfiguredLLMProvider(
                info=ModelInfo(
                    model_id=cfg.large_llm_model,
                    provider=_provider_label(large_url),
                    tier=ModelTier.LARGE,
                    capabilities=["text", "reasoning"],
                    input_cost_per_1k_usd=cfg.large_llm_input_cost_per_1k,
                    output_cost_per_1k_usd=cfg.large_llm_output_cost_per_1k,
                    is_mock=False,
                ),
                base_url=large_url,
                api_key=large_key,
            )
        )

    if not providers:
        providers = [
            MockLLMProvider("mock-small", ModelTier.SMALL, simulated_latency_ms=10.0),
            MockLLMProvider("mock-large", ModelTier.LARGE, simulated_latency_ms=28.0),
        ]

    return {p.info.model_id: p for p in providers}


def build_vision_provider(settings: Settings | None = None) -> VisionProvider | None:
    cfg = settings or get_settings()
    vision_url = cfg.vision_llm_base_url or cfg.llm_base_url or DEFAULT_OPENAI_COMPAT_URL
    vision_key = cfg.vision_llm_api_key or cfg.llm_api_key
    if _is_usable(cfg.vision_llm_model, vision_url, vision_key):
        assert cfg.vision_llm_model is not None
        return ConfiguredVisionProvider(
            info=ModelInfo(
                model_id=cfg.vision_llm_model,
                provider=_provider_label(vision_url),
                tier=ModelTier.VISION,
                capabilities=["vision", "text"],
                input_cost_per_1k_usd=cfg.vision_llm_input_cost_per_1k,
                output_cost_per_1k_usd=cfg.vision_llm_output_cost_per_1k,
                is_mock=False,
            ),
            base_url=vision_url,
            api_key=vision_key,
        )
    return None
