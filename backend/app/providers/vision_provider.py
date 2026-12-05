"""Vendor-neutral OpenAI-compatible HTTP vision adapter."""

from __future__ import annotations

import base64

import httpx

from app.core.exceptions import ProviderUnavailableError
from app.providers.base import GenerationRequest, GenerationResult, VisionProvider
from app.schemas.model import ModelInfo
from app.schemas.workflow import TokenUsage
from app.utils.timers import Timer


def _detect_mime(image: bytes) -> str:
    if image.startswith(b"\x89PNG"):
        return "image/png"
    if image.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if image.startswith(b"RIFF"):
        return "image/webp"
    return "application/octet-stream"


class ConfiguredVisionProvider(VisionProvider):
    def __init__(self, info: ModelInfo, base_url: str, api_key: str | None = None) -> None:
        self._info = info
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key

    @property
    def info(self) -> ModelInfo:
        return self._info

    async def describe(self, image: bytes, request: GenerationRequest) -> GenerationResult:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        b64 = base64.b64encode(image).decode("ascii")
        mime = _detect_mime(image)
        payload = {
            "model": self._info.model_id,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": request.prompt},
                        {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                    ],
                }
            ],
            "max_tokens": request.max_output_tokens,
        }
        with Timer() as timer:
            try:
                async with httpx.AsyncClient(timeout=request.timeout_seconds) as client:
                    resp = await client.post(
                        f"{self._base_url}/chat/completions", headers=headers, json=payload
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    text = data["choices"][0]["message"]["content"]
                    raw_usage = data.get("usage")
                    usage = None
                    if isinstance(raw_usage, dict) and "prompt_tokens" in raw_usage:
                        in_t = int(raw_usage.get("prompt_tokens", 0))
                        out_t = int(raw_usage.get("completion_tokens", 0))
                        usage = TokenUsage(
                            input_tokens=in_t,
                            output_tokens=out_t,
                            total_tokens=int(raw_usage.get("total_tokens", in_t + out_t)),
                        )
                    return GenerationResult(
                        text=str(text),
                        model_id=self._info.model_id,
                        token_usage=usage,
                        latency_ms=timer.elapsed_ms,
                        is_mock=False,
                    )
            except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
                raise ProviderUnavailableError(
                    f"Vision provider '{self._info.model_id}' failed: {exc}"
                ) from exc
