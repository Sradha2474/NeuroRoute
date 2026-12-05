"""Verified live response cache to avoid paying twice for identical verified queries."""

from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import ExecutionMode, ExecutionStatus, VerificationStatus
from app.db.models import ExecutionRecord
from app.schemas.execution import ExecutionResponse


def normalize_query_key(query: str) -> str:
    return re.sub(r"\s+", " ", query.strip().lower())


def lookup_verified_cache(
    session: Session | None,
    query: str,
    optimization_mode: str,
) -> ExecutionResponse | None:
    """Return the most recent verified LIVE response for an identical standalone query."""
    if session is None:
        return None
    norm = normalize_query_key(query)
    if not norm:
        return None

    rows = session.scalars(
        select(ExecutionRecord)
        .where(ExecutionRecord.execution_mode == ExecutionMode.LIVE)
        .where(ExecutionRecord.status == ExecutionStatus.COMPLETED)
        .where(ExecutionRecord.verification_status == VerificationStatus.PASSED)
        .where(ExecutionRecord.optimization_mode == optimization_mode)
        .order_by(ExecutionRecord.created_at.desc())
        .limit(40)
    )
    for row in rows:
        if normalize_query_key(row.query_text) == norm:
            cached = ExecutionResponse.model_validate(row.response_json)
            if cached.answer and not cached.citations:
                return cached
    return None
