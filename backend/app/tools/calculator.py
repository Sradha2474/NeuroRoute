"""Safe arithmetic evaluation. Must never use eval() or exec()."""

from __future__ import annotations

import ast
import math
import operator
import re
from typing import Any

from app.tools.base import Tool, ToolResult

MAX_EXPRESSION_LENGTH = 256
MAX_AST_DEPTH = 16
MAX_EXPONENT = 1000
MAX_ABS_VALUE = 1e12

_BIN_OPS: dict[type[ast.operator], Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPS: dict[type[ast.unaryop], Any] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_FUNCS: dict[str, Any] = {
    "abs": abs,
    "round": round,
    "sqrt": math.sqrt,
    "pow": pow,
    "min": min,
    "max": max,
    "log": math.log,
    "log10": math.log10,
}

_CONSTS: dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
}

_COMPOUND_RE = re.compile(
    r"compound\s+(?:amount|interest)\s+on\s+(\d+(?:\.\d+)?)\s+at\s+(\d+(?:\.\d+)?)\s*%"
    r"\s*(?:per\s+year|annually|p\.a\.)?\s+for\s+(\d+(?:\.\d+)?)\s+years?",
    re.IGNORECASE,
)
_PERCENT_OF_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%\s+of\s+(\d+(?:\.\d+)?)", re.IGNORECASE)
_ARITH_RE = re.compile(
    r"(?:(?<=^)|(?<=[\s=:(]))"
    r"([-+]?(?:\d+(?:\.\d+)?|\([^()]*\))(?:\s*(?:\*\*|[+\-*/%])\s*[-+]?(?:\d+(?:\.\d+)?|\([^()]*\)))+)"
)


def extract_expression(text: str) -> str | None:
    """Extract a deterministic arithmetic expression from natural-language math queries."""
    if match := _COMPOUND_RE.search(text):
        principal, rate, years = match.groups()
        return f"{principal} * (1 + {rate} / 100) ** {years}"
    if match := _PERCENT_OF_RE.search(text):
        pct, base = match.groups()
        return f"({pct} / 100) * {base}"
    cleaned = text.replace("×", "*").replace("÷", "/").replace("^", "**")
    if match := _ARITH_RE.search(cleaned):
        candidate = match.group(1).strip()
        if any(op in candidate for op in ("+", "-", "*", "/", "%")):
            return candidate
    return None


def safe_eval(expression: str) -> float:
    """Evaluate an arithmetic AST using an explicit allow-list."""
    expr = expression.strip()
    if not expr or len(expr) > MAX_EXPRESSION_LENGTH:
        raise ValueError("Expression is empty or exceeds maximum length.")
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"Invalid arithmetic syntax: {exc.msg}") from exc
    result = _eval_node(tree.body, depth=0)
    if not math.isfinite(result) or abs(result) > MAX_ABS_VALUE:
        raise ValueError("Computed result is out of safe bounds.")
    return result


def _eval_node(node: ast.AST, depth: int) -> float:
    if depth > MAX_AST_DEPTH:
        raise ValueError("Expression nesting exceeds maximum depth.")

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ValueError("Only numeric constants are allowed.")
        if abs(float(node.value)) > MAX_ABS_VALUE:
            raise ValueError("Numeric literal exceeds safe bounds.")
        return float(node.value)

    if isinstance(node, ast.Name):
        if node.id not in _CONSTS:
            raise ValueError(f"Identifier '{node.id}' is not allowed.")
        return _CONSTS[node.id]

    if isinstance(node, ast.UnaryOp):
        op_fn = _UNARY_OPS.get(type(node.op))
        if op_fn is None:
            raise ValueError("Unsupported unary operator.")
        return float(op_fn(_eval_node(node.operand, depth + 1)))

    if isinstance(node, ast.BinOp):
        op_fn = _BIN_OPS.get(type(node.op))
        if op_fn is None:
            raise ValueError("Unsupported binary operator.")
        left = _eval_node(node.left, depth + 1)
        right = _eval_node(node.right, depth + 1)
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
            raise ValueError(f"Exponent {right} exceeds limit {MAX_EXPONENT}.")
        if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
            raise ValueError("Division by zero.")
        return float(op_fn(left, right))

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.keywords:
            raise ValueError("Only simple allow-listed math functions are permitted.")
        fn = _FUNCS.get(node.func.id)
        if fn is None:
            raise ValueError(f"Function '{node.func.id}' is not allowed.")
        if not node.args or len(node.args) > 4:
            raise ValueError("Invalid argument count.")
        args = [_eval_node(arg, depth + 1) for arg in node.args]
        return float(fn(*args))

    raise ValueError(f"Disallowed AST node: {type(node).__name__}")


def format_number(value: float) -> str:
    """Format cleanly without trailing .0 for exact integers."""
    rounded = round(value, 10)
    if rounded.is_integer():
        return str(int(rounded))
    return f"{rounded:.6f}".rstrip("0").rstrip(".")


class Calculator(Tool):
    tool_id = "calculator"

    async def run(self, payload: dict[str, Any]) -> ToolResult:
        raw_expr = payload.get("expression")
        if not raw_expr and payload.get("query"):
            raw_expr = extract_expression(str(payload["query"]))
        if not raw_expr:
            return ToolResult(ok=False, error="No arithmetic expression found.")
        try:
            value = safe_eval(str(raw_expr))
        except ValueError as exc:
            return ToolResult(ok=False, error=str(exc), metadata={"expression": str(raw_expr)})
        formatted = format_number(value)
        return ToolResult(
            ok=True,
            output={"expression": str(raw_expr), "value": value, "formatted": formatted},
            metadata={"expression": str(raw_expr)},
        )
