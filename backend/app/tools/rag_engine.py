"""Chunking, embedding and retrieval with citations."""

from typing import Any

from app.core.exceptions import NotImplementedFeatureError
from app.tools.base import Tool, ToolResult


class RagEngine(Tool):
    tool_id = "rag_engine"

    async def run(self, payload: dict[str, Any]) -> ToolResult:
        # TODO(Phase 4): sentence-transformers + FAISS (requirements-ai.txt).
        raise NotImplementedFeatureError("RAG engine", phase=4)
