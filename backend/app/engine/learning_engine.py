"""Historical statistics used to bias future workflow selection."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import ExecutionMode, ExecutionStatus, VerificationStatus
from app.db.database import SessionLocal
from app.db.models import ExecutionRecord


@dataclass(frozen=True)
class ComponentStats:
    samples: int
    success_rate: float | None
    ewma_latency_ms: float | None
    ewma_cost_usd: float | None
    failure_rate: float | None
    escalation_rate: float | None


def compute_stats_from_records(records: list[ExecutionRecord]) -> ComponentStats:
    """Compute smoothed success rate and EWMAs from verified/known historical runs."""
    if not records:
        return ComponentStats(
            samples=0,
            success_rate=None,
            ewma_latency_ms=None,
            ewma_cost_usd=None,
            failure_rate=None,
            escalation_rate=None,
        )

    alpha = 0.35
    ewma_lat: float | None = None
    ewma_cost: float | None = None
    verified_total = 0
    verified_success = 0
    failed_count = 0
    escalated_count = 0

    # Records are expected oldest-first for EWMA ordering.
    for row in records:
        if row.latency_ms is not None:
            ewma_lat = (
                row.latency_ms
                if ewma_lat is None
                else (alpha * row.latency_ms + (1 - alpha) * ewma_lat)
            )
        if row.cost_usd is not None:
            ewma_cost = (
                row.cost_usd
                if ewma_cost is None
                else (alpha * row.cost_usd + (1 - alpha) * ewma_cost)
            )

        if row.status in (ExecutionStatus.FAILED, ExecutionStatus.TERMINATED):
            failed_count += 1
        if row.escalation_count > 0:
            escalated_count += 1

        # Never treat an unverified model answer as a successful outcome.
        if row.known_correct is not None:
            verified_total += 1
            if row.known_correct:
                verified_success += 1
        elif row.verification_status == VerificationStatus.PASSED:
            verified_total += 1
            verified_success += 1
        elif row.verification_status == VerificationStatus.FAILED:
            verified_total += 1

    n = len(records)
    # Laplace smoothing prevents a single early failure from zeroing out a pathway.
    success_rate = (verified_success + 1) / (verified_total + 2) if verified_total > 0 else None
    return ComponentStats(
        samples=n,
        success_rate=round(success_rate, 4) if success_rate is not None else None,
        ewma_latency_ms=round(ewma_lat, 2) if ewma_lat is not None else None,
        ewma_cost_usd=round(ewma_cost, 6) if ewma_cost is not None else None,
        failure_rate=round(failed_count / n, 4),
        escalation_rate=round(escalated_count / n, 4),
    )


def get_stats(
    task_category: str,
    workflow_signature: str,
    session: Session | None = None,
    include_mock: bool = False,
) -> ComponentStats:
    """Query historical executions and return smoothed performance statistics.

    Rules: ignore execution_mode == "mock" by default; count success only from
    known_correct or deterministic verification, never from unverified answers.
    """
    owns_session = session is None
    db = session or SessionLocal()
    try:
        stmt = (
            select(ExecutionRecord)
            .where(ExecutionRecord.task_category == task_category)
            .where(ExecutionRecord.workflow_signature == workflow_signature)
            .order_by(ExecutionRecord.created_at.asc())
            .limit(100)
        )
        if not include_mock:
            stmt = stmt.where(ExecutionRecord.execution_mode != ExecutionMode.MOCK)
        rows = list(db.scalars(stmt))
        return compute_stats_from_records(rows)
    finally:
        if owns_session:
            db.close()
