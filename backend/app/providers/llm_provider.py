"""Vendor-neutral OpenAI-compatible HTTP LLM adapter."""

from __future__ import annotations

import httpx

from app.core.exceptions import ProviderUnavailableError
from app.providers.base import GenerationRequest, GenerationResult, LLMProvider
from app.schemas.model import ModelInfo
from app.schemas.workflow import TokenUsage
from app.utils.timers import Timer


class ConfiguredLLMProvider(LLMProvider):
    """Calls any OpenAI-compatible /chat/completions endpoint from config."""

    def __init__(
        self,
        info: ModelInfo,
        base_url: str,
        api_key: str | None = None,
        max_retries: int = 1,
    ) -> None:
        self._info = info
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._max_retries = max_retries

    @property
    def info(self) -> ModelInfo:
        return self._info

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        messages: list[dict[str, str]] = []
        if request.system:
            messages.append({"role": "system", "content": request.system})
        messages.append({"role": "user", "content": request.prompt})

        payload = {
            "model": self._info.model_id,
            "messages": messages,
            "max_tokens": request.max_output_tokens,
        }
        url = f"{self._base_url}/chat/completions"

        last_error: Exception | None = None
        with Timer() as timer:
            async with httpx.AsyncClient(timeout=request.timeout_seconds) as client:
                for attempt in range(self._max_retries + 1):
                    try:
                        resp = await client.post(url, headers=headers, json=payload)
                        if (
                            resp.status_code in (429, 500, 502, 503, 504)
                            and attempt < self._max_retries
                        ):
                            continue
                        resp.raise_for_status()
                        data = resp.json()
                        text = data["choices"][0]["message"]["content"]
                        raw_usage = data.get("usage")
                        usage = None
                        if isinstance(raw_usage, dict) and "prompt_tokens" in raw_usage:
                            in_t = int(raw_usage.get("prompt_tokens", 0))
                            out_t = int(raw_usage.get("completion_tokens", 0))
                            tot_t = int(raw_usage.get("total_tokens", in_t + out_t))
                            usage = TokenUsage(
                                input_tokens=in_t,
                                output_tokens=out_t,
                                total_tokens=tot_t,
                            )
                        return GenerationResult(
                            text=str(text),
                            model_id=self._info.model_id,
                            token_usage=usage,
                            latency_ms=timer.elapsed_ms,
                            is_mock=False,
                        )
                    except httpx.HTTPStatusError as exc:
                        detail = exc.response.text[:240] if exc.response is not None else str(exc)
                        last_error = RuntimeError(f"HTTP {exc.response.status_code}: {detail}")
                    except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
                        last_error = exc
        raise ProviderUnavailableError(
            f"Provider '{self._info.model_id}' failed: {last_error}"
        ) from last_error
