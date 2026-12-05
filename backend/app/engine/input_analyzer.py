"""Detects task category and required tools without an LLM call."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.core.constants import AttachmentKind, TaskCategory
from app.schemas.query import QueryRequest
from app.tools.calculator import extract_expression

_MATH_WORDS_RE = re.compile(
    r"\b(calculate|compute|sum|total|difference|product|quotient|percent|percentage|"
    r"compound|interest|average|mean|sqrt|square root|ratio|equation|solve)\b",
    re.IGNORECASE,
)
_DOC_WORDS_RE = re.compile(
    r"\b(document|pdf|attached|according to|section|page|report|paper|article|cite|citations?)\b",
    re.IGNORECASE,
)
_VISION_WORDS_RE = re.compile(
    r"\b(image|picture|photo|screenshot|diagram|chart|ocr|attached image)\b",
    re.IGNORECASE,
)
_REASONING_WORDS_RE = re.compile(
    r"\b(compare|contrast|analyze|analyse|prove|explain why|necessarily|trade-?off|"
    r"architect|design|strategy|evaluate|step[- ]by[- ]step|implications?)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class AnalysisResult:
    task_category: TaskCategory
    needs_retrieval: bool
    needs_calculator: bool
    needs_vision: bool
    signals: tuple[str, ...] = ()
    math_expression: str | None = None


def analyze_input(request: QueryRequest) -> AnalysisResult:
    """Inspect attachments and lexical signals to determine required tools and category."""
    query = request.query.strip()
    signals: list[str] = []

    has_pdf = any(a.kind == AttachmentKind.PDF for a in request.attachments)
    has_image = any(a.kind == AttachmentKind.IMAGE for a in request.attachments)

    math_expr = extract_expression(query)
    has_math_words = bool(_MATH_WORDS_RE.search(query))
    needs_calculator = math_expr is not None or (has_math_words and bool(re.search(r"\d", query)))

    needs_retrieval = has_pdf or bool(_DOC_WORDS_RE.search(query))
    needs_vision = has_image or (bool(_VISION_WORDS_RE.search(query)) and has_image)

    if has_image:
        signals.append("attachment:image")
    if has_pdf:
        signals.append("attachment:pdf")
    if math_expr:
        signals.append(f"math_expr:{math_expr}")
    elif needs_calculator:
        signals.append("math_keywords")
    if needs_retrieval and not has_pdf:
        signals.append("doc_reference")
    if _REASONING_WORDS_RE.search(query):
        signals.append("reasoning_markers")

    if needs_vision:
        category = TaskCategory.MULTIMODAL
    elif needs_retrieval:
        category = TaskCategory.DOCUMENT_QA
    elif needs_calculator:
        category = TaskCategory.MATH
    elif _REASONING_WORDS_RE.search(query) or len(query.split()) >= 28:
        category = TaskCategory.COMPLEX_REASONING
    else:
        category = TaskCategory.GENERAL_KNOWLEDGE

    return AnalysisResult(
        task_category=category,
        needs_retrieval=needs_retrieval,
        needs_calculator=needs_calculator,
        needs_vision=needs_vision,
        signals=tuple(signals),
        math_expression=math_expr,
    )
