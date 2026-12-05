"""Image inspection and vision-provider routing."""

from __future__ import annotations

import struct
from typing import Any

from app.core.config import Settings, get_settings
from app.providers.base import GenerationRequest, VisionProvider
from app.tools.base import Tool, ToolResult
from app.tools.pdf_reader import find_uploaded_file


def inspect_image_header(data: bytes) -> dict[str, Any]:
    """Read image format and dimensions without requiring external native codecs."""
    info: dict[str, Any] = {
        "size_bytes": len(data),
        "format": "unknown",
        "width": None,
        "height": None,
    }
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24:
        w, h = struct.unpack(">II", data[16:24])
        info.update({"format": "png", "width": w, "height": h})
    elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        info["format"] = "webp"
    elif data.startswith(b"\xff\xd8\xff"):
        info["format"] = "jpeg"
        idx = 2
        while idx + 4 < len(data):
            if data[idx] != 0xFF:
                break
            marker = data[idx + 1]
            if marker in (0xC0, 0xC2) and idx + 9 < len(data):
                h, w = struct.unpack(">HH", data[idx + 5 : idx + 9])
                info.update({"width": w, "height": h})
                break
            if idx + 4 > len(data):
                break
            seg_len = struct.unpack(">H", data[idx + 2 : idx + 4])[0]
            if seg_len < 2:
                break
            idx += 2 + seg_len
    return info


class VisionTool(Tool):
    tool_id = "vision"

    def __init__(
        self,
        settings: Settings | None = None,
        vision_provider: VisionProvider | None = None,
    ) -> None:
        self._settings = settings
        self._vision_provider = vision_provider

    async def run(self, payload: dict[str, Any]) -> ToolResult:
        query = str(payload.get("query", "")).strip()
        attachments = [
            a for a in (payload.get("attachments") or []) if str(a.get("kind")) == "image"
        ]
        if not attachments:
            return ToolResult(ok=False, error="No image attachment provided.")

        settings = self._settings or get_settings()
        upload_dir = settings.resolve_path(settings.upload_dir)
        descriptions: list[str] = []
        is_mock = True
        total_tokens = None

        for att in attachments:
            file_id = str(att.get("file_id", ""))
            filename = str(att.get("filename", "image"))
            path = find_uploaded_file(upload_dir, file_id)
            if path is None:
                return ToolResult(ok=False, error=f"Uploaded image '{file_id}' was not found.")
            raw = path.read_bytes()
            meta = inspect_image_header(raw)
            if self._vision_provider is not None:
                res = await self._vision_provider.describe(
                    raw, GenerationRequest(prompt=query or "Describe this image.")
                )
                is_mock = res.is_mock
                total_tokens = res.token_usage
                descriptions.append(f"{filename}: {res.text}")
            else:
                dims = (
                    f"{meta['width']}x{meta['height']}"
                    if meta["width"] and meta["height"]
                    else "dimensions unknown"
                )
                descriptions.append(
                    f"[MOCK IMAGE INSPECTION] {filename} ({meta['format'].upper()}, {dims}, "
                    f"{meta['size_bytes']} bytes). Configure VISION_LLM_* in backend/.env for "
                    "live visual understanding."
                )

        return ToolResult(
            ok=True,
            output={"summary": "\n".join(descriptions), "is_mock": is_mock},
            metadata={"image_count": len(attachments), "token_usage": total_tokens},
        )
