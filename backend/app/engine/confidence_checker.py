"""Evidence-based verification plus optional independent LLM cross-check."""

from __future__ import annotations

import math
import re

from app.core.constants import ModelTier, VerificationStatus
from app.engine.budget_manager import BudgetManager
from app.engine.model_registry import ModelRegistry
from app.providers.base import GenerationRequest
from app.schemas.execution import Citation, VerificationCheck, VerificationReport
from app.tools.calculator import extract_expression, safe_eval
from app.utils.cost_calculator import estimate_cost_usd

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

    return _combine_checks(checks)


def _combine_checks(checks: list[VerificationCheck]) -> VerificationReport:
    statuses = {c.status for c in checks}
    if VerificationStatus.FAILED in statuses:
        overall = VerificationStatus.FAILED
    elif VerificationStatus.INCONCLUSIVE in statuses:
        overall = VerificationStatus.INCONCLUSIVE
    else:
        overall = VerificationStatus.PASSED
    return VerificationReport(status=overall, checks=checks)


async def run_independent_verifier(
    *,
    query: str,
    answer: str,
    primary_model_id: str | None,
    registry: ModelRegistry,
    budget: BudgetManager,
) -> tuple[VerificationCheck | None, float | None]:
    """Run a concise independent LLM cross-check in High Accuracy mode."""
    models = [m for m in registry.list_models() if m.available and not m.is_mock]
    if not models:
        return None, None

    # Prefer a different model than the generator (e.g., small verifying large or vice versa).
    alternate = [m for m in models if m.model_id != primary_model_id]
    verifier_info = (
        alternate[0]
        if alternate
        else next((m for m in models if m.tier == ModelTier.SMALL), models[0])
    )
    if not budget.reserve(0.0004):
        return None, None

    actual_cost: float | None = None
    try:
        provider = registry.get(verifier_info.model_id)
        prompt = (
            f"Question: {query[:600]}\n\n"
            f"Candidate Answer: {answer[:1200]}\n\n"
            "Does the candidate answer directly and accurately address the question without "
            "factual errors or internal contradictions? Reply on the first line with "
            "'VERDICT: PASS' or 'VERDICT: FAIL', then one brief sentence."
        )
        res = await provider.generate(
            GenerationRequest(
                prompt=prompt,
                system="You are a strict, concise answer verifier.",
                max_output_tokens=100,
                timeout_seconds=max(1.0, budget.remaining_timeout_ms / 1000.0),
            )
        )
        actual_cost = estimate_cost_usd(verifier_info, res.token_usage)
        first_line = res.text.strip().splitlines()[0].upper() if res.text.strip() else ""
        passed = "PASS" in first_line and "FAIL" not in first_line
        detail_text = res.text.strip().replace("\n", " ")[:220]
        return (
            VerificationCheck(
                name="independent_verifier",
                status=VerificationStatus.PASSED if passed else VerificationStatus.FAILED,
                detail=f"[{verifier_info.model_id}] {detail_text}",
            ),
            actual_cost,
        )
    except Exception:
        return None, None
    finally:
        budget.commit(0.0004, actual_cost)
