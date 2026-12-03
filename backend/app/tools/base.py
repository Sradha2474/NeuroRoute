"""Common interface for non-LLM tools."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ToolResult:
    ok: bool
    output: Any = None
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class Tool(ABC):
    tool_id: str

    @abstractmethod
    async def run(self, payload: dict[str, Any]) -> ToolResult: ...
