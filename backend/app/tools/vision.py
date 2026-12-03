"""Image understanding through a vision provider or OCR."""

from typing import Any

from app.core.exceptions import NotImplementedFeatureError
from app.tools.base import Tool, ToolResult


class VisionTool(Tool):
    tool_id = "vision"

    async def run(self, payload: dict[str, Any]) -> ToolResult:
        # TODO(Phase 4): route to a VisionProvider; label OCR output as such.
        raise NotImplementedFeatureError("Vision tool", phase=4)
