"""PDF text extraction with page numbers."""

from typing import Any

from app.core.exceptions import NotImplementedFeatureError
from app.tools.base import Tool, ToolResult


class PdfReader(Tool):
    tool_id = "pdf_reader"

    async def run(self, payload: dict[str, Any]) -> ToolResult:
        # TODO(Phase 4): PyMuPDF extraction with page and size limits.
        raise NotImplementedFeatureError("PDF reader", phase=4)
