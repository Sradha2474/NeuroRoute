"""Evidence-based verification. Never invents a percentage confidence score."""

from __future__ import annotations

import math
import re

from app.core.constants import VerificationStatus
from app.schemas.execution import Citation, VerificationCheck, VerificationReport
from app.tools.calculator import extract_expression, safe_eval

_NUMBER_RE = re.compile(r"[-+]?\d+(?:\.\d+)?")
_STOPWORDS = {
    "the",
    "and",
    "for",
    "that",
    "with",
    "this",
    "from",
    "are",
    "was",
    "were",
    "what",
    "which",
    "when",
    "where",
    "how",
    "according",
    "based",
    "document",
}


def verify_answer(
    query: str,
    answer: str,
    citations: list[Citation],
    calc_expected: float | None = None,
) -> VerificationReport:
    """Run deterministic checks over the produced answer and supporting evidence."""
    checks: list[VerificationCheck] = []
    clean = (answer or "").strip()

    # 1. Non-empty substantive answer check.
    if len(clean) < 2:
        checks.append(
            VerificationCheck(
                name="non_empty_answer",
                status=VerificationStatus.FAILED,
                detail="Answer is empty.",
            )
        )
        return VerificationReport(status=VerificationStatus.FAILED, checks=checks)
    checks.append(
        VerificationCheck(
            name="non_empty_answer",
            status=VerificationStatus.PASSED,
            detail=f"Answer contains {len(clean)} characters.",
        )
    )

    # 2. Deterministic arithmetic recomputation check.
    expected_num = calc_expected
    if expected_num is None:
        expr = extract_expression(query)
        if expr is not None:
            try:
                expected_num = safe_eval(expr)
            except ValueError:
                expected_num = None

    if expected_num is not None:
        found_nums: list[float] = []
        for token in _NUMBER_RE.findall(clean):
            try:
                found_nums.append(float(token))
            except ValueError:
                continue
        matched = any(
            math.isclose(num, expected_num, rel_tol=1e-3, abs_tol=1e-4) for num in found_nums
        )
        checks.append(
            VerificationCheck(
                name="arithmetic_recheck",
                status=VerificationStatus.PASSED if matched else VerificationStatus.FAILED,
                detail=(
                    f"Answer matches deterministic calculation ({expected_num:g})."
                    if matched
                    else f"Expected numeric result {expected_num:g} not found in answer."
                ),
            )
        )

    # 3. Citation grounding check when document evidence was retrieved.
    if citations:
        ans_words = {
            w.lower() for w in re.findall(r"[a-zA-Z0-9]{3,}", clean) if w.lower() not in _STOPWORDS
        }
        cite_words = {
            w.lower()
            for c in citations
            for w in re.findall(r"[a-zA-Z0-9]{3,}", c.snippet)
            if w.lower() not in _STOPWORDS
        }
        overlap = ans_words & cite_words
        grounded = len(overlap) >= 2 or len(ans_words) == 0
        checks.append(
            VerificationCheck(
                name="citation_grounding",
                status=VerificationStatus.PASSED if grounded else VerificationStatus.FAILED,
                detail=(
                    f"Answer aligns with {len(citations)} retrieved snippet(s) "
                    f"({len(overlap)} shared terms)."
                    if grounded
                    else "Answer has minimal overlap with retrieved citations."
                ),
            )
        )

    # 4. Explicit format constraint check (e.g., yes/no).
    if "answer yes or no" in query.lower():
        has_yes_no = bool(re.search(r"\b(yes|no)\b", clean, re.IGNORECASE))
        checks.append(
            VerificationCheck(
                name="format_constraint",
                status=VerificationStatus.PASSED if has_yes_no else VerificationStatus.FAILED,
                detail=(
                    "Answer satisfies yes/no constraint."
                    if has_yes_no
                    else "Query requested yes/no, but neither appeared in answer."
                ),
            )
        )

    statuses = {c.status for c in checks}
    if VerificationStatus.FAILED in statuses:
        overall = VerificationStatus.FAILED
    elif VerificationStatus.INCONCLUSIVE in statuses:
        overall = VerificationStatus.INCONCLUSIVE
    else:
        overall = VerificationStatus.PASSED

    return VerificationReport(status=overall, checks=checks)
