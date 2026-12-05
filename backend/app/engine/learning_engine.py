"""Historical statistics and scikit-learn complexity classifier."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import ExecutionMode, ExecutionStatus, VerificationStatus
from app.db.database import SessionLocal
from app.db.models import ExecutionRecord

MIN_TRAINING_SAMPLES = 10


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
    """Query historical executions and return smoothed performance statistics."""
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


def _is_verified_live(row: ExecutionRecord) -> bool:
    if row.execution_mode == ExecutionMode.MOCK:
        return False
    if row.known_correct is True:
        return True
    return row.verification_status == VerificationStatus.PASSED


def _complexity_label(row: ExecutionRecord) -> int:
    """Label 1 when task required escalation or large tier; 0 when small tier succeeded."""
    sig = row.workflow_signature or ""
    if row.escalation_count > 0 or "large_llm" in sig:
        return 1
    return 0


def train_complexity_classifier(
    session: Session | None = None, min_samples: int = MIN_TRAINING_SAMPLES
) -> tuple[Pipeline | None, int]:
    """Train a lightweight TF-IDF + LogisticRegression router helper on verified live runs."""
    owns_session = session is None
    db = session or SessionLocal()
    try:
        rows = list(
            db.scalars(
                select(ExecutionRecord)
                .where(ExecutionRecord.execution_mode != ExecutionMode.MOCK)
                .order_by(ExecutionRecord.created_at.desc())
                .limit(250)
            )
        )
        usable = [r for r in rows if _is_verified_live(r) and r.query_text.strip()]
        if len(usable) < min_samples:
            return None, len(usable)

        texts = [r.query_text for r in usable]
        labels = [_complexity_label(r) for r in usable]
        if len(set(labels)) < 2:
            return None, len(usable)

        clf = Pipeline(
            [
                ("tfidf", TfidfVectorizer(max_features=300, ngram_range=(1, 2))),
                ("lr", LogisticRegression(max_iter=300, C=1.0)),
            ]
        )
        clf.fit(texts, labels)
        return clf, len(usable)
    finally:
        if owns_session:
            db.close()


def predict_learned_complexity(query: str, session: Session | None = None) -> float | None:
    """Return learned probability of needing large-tier reasoning, or None if not ready."""
    clf, _ = train_complexity_classifier(session=session)
    if clf is None:
        return None
    prob = float(clf.predict_proba([query])[0][1])
    return round(prob, 4)


def get_learning_summary(session: Session | None = None) -> dict:
    """Summarize live verified samples, scikit-learn readiness, and top learned pathways."""
    owns_session = session is None
    db = session or SessionLocal()
    try:
        clf, sample_count = train_complexity_classifier(session=db)
        rows = list(
            db.scalars(
                select(ExecutionRecord)
                .where(ExecutionRecord.execution_mode != ExecutionMode.MOCK)
                .order_by(ExecutionRecord.created_at.asc())
                .limit(250)
            )
        )
        grouped: dict[tuple[str, str], list[ExecutionRecord]] = defaultdict(list)
        for row in rows:
            if row.workflow_signature:
                grouped[(row.task_category, row.workflow_signature)].append(row)

        pathways = []
        for (cat, sig), grp in grouped.items():
            stats = compute_stats_from_records(grp)
            pathways.append(
                {
                    "task_category": cat,
                    "workflow_signature": sig,
                    "samples": stats.samples,
                    "success_rate": stats.success_rate,
                    "ewma_latency_ms": stats.ewma_latency_ms,
                    "ewma_cost_usd": stats.ewma_cost_usd,
                }
            )
        pathways.sort(key=lambda p: p["samples"], reverse=True)
        return {
            "router_mode": "scikit_learn" if clf is not None else "heuristic",
            "live_verified_samples": sample_count,
            "min_samples_required": MIN_TRAINING_SAMPLES,
            "top_pathways": pathways[:6],
        }
    finally:
        if owns_session:
            db.close()
