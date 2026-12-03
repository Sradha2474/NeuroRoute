"""Safe arithmetic evaluation. Must never use eval() or exec()."""

from typing import Any

from app.core.exceptions import NotImplementedFeatureError
from app.tools.base import Tool, ToolResult


class Calculator(Tool):
    tool_id = "calculator"

    async def run(self, payload: dict[str, Any]) -> ToolResult:
        # TODO(Phase 3): AST allow-list with limits on expression length and exponent size.
        raise NotImplementedFeatureError("Calculator", phase=3)
