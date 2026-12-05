"""Persistence functions. Routes and services never build SQL themselves."""

from __future__ import annotations

from datetime import UTC

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.db.models import (
    BenchmarkRunRecord,
    ExecutionRecord,
    FeedbackRecord,
    NodeExecutionRecord,
)
from app.schemas.benchmark import BenchmarkRun
from app.schemas.execution import ExecutionResponse, ExecutionSummary
from app.schemas.feedback import FeedbackRequest


def save_execution(session: Session, response: ExecutionResponse) -> None:
    """Insert or update an execution and its node execution rows."""
    usage = response.token_usage
    graph = response.workflow
    existing = session.get(ExecutionRecord, response.execution_id)

    fields = {
        "created_at": response.created_at.astimezone(UTC),
        "execution_mode": response.execution_mode,
        "status": response.status,
        "termination_reason": response.termination_reason,
        "query_text": response.query,
        "optimization_mode": response.optimization_mode,
        "task_category": response.task_category,
        "complexity_score": response.complexity_score,
        "workflow_signature": ">".join(n.node_type for n in graph.nodes) if graph else None,
        "verification_status": response.verification.status,
        "input_tokens": usage.input_tokens if usage else None,
        "output_tokens": usage.output_tokens if usage else None,
        "cost_usd": response.cost_usd,
        "cost_is_estimate": response.cost_is_estimate,
        "latency_ms": response.execution_time_ms,
        "escalation_count": response.escalation_count,
        "response_json": response.model_dump(mode="json"),
    }

    if existing is None:
        session.add(ExecutionRecord(execution_id=response.execution_id, **fields))
        session.flush()
    else:
        for key, value in fields.items():
            setattr(existing, key, value)
        session.execute(
            delete(NodeExecutionRecord).where(
                NodeExecutionRecord.execution_id == response.execution_id
            )
        )
        session.flush()

    for node in graph.nodes if graph else []:
        tokens = node.token_usage
        session.add(
            NodeExecutionRecord(
                execution_id=response.execution_id,
                workflow_revision=graph.revision,
                node_id=node.node_id,
                node_type=node.node_type,
                component_id=node.component_id,
                status=node.status,
                duration_ms=node.duration_ms,
                input_tokens=tokens.input_tokens if tokens else None,
                output_tokens=tokens.output_tokens if tokens else None,
                cost_usd=node.cost_usd,
                error=node.error,
            )
        )
    session.commit()


def get_execution(session: Session, execution_id: str) -> ExecutionResponse | None:
    record = session.get(ExecutionRecord, execution_id)
    return ExecutionResponse.model_validate(record.response_json) if record else None


def list_executions(
    session: Session, limit: int, offset: int
) -> tuple[list[ExecutionSummary], int]:
    total = session.scalar(select(func.count()).select_from(ExecutionRecord)) or 0
    rows = session.scalars(
        select(ExecutionRecord)
        .order_by(ExecutionRecord.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    items = [
        ExecutionSummary(
            execution_id=r.execution_id,
            execution_mode=r.execution_mode,
            status=r.status,
            query=r.query_text,
            task_category=r.task_category,
            optimization_mode=r.optimization_mode,
            verification_status=r.verification_status,
            cost_usd=r.cost_usd,
            execution_time_ms=r.latency_ms,
            escalation_count=r.escalation_count,
            # SQLite drops tzinfo; values are stored in UTC.
            created_at=r.created_at.replace(tzinfo=UTC),
        )
        for r in rows
    ]
    return items, total


def save_feedback(session: Session, execution_id: str, feedback: FeedbackRequest) -> None:
    session.add(
        FeedbackRecord(
            execution_id=execution_id,
            rating=feedback.rating,
            known_correct=feedback.known_correct,
            comment=feedback.comment,
        )
    )
    record = session.get(ExecutionRecord, execution_id)
    if record is not None and feedback.known_correct is not None:
        record.known_correct = feedback.known_correct
    session.commit()


def save_benchmark_run(session: Session, run: BenchmarkRun) -> None:
    session.add(
        BenchmarkRunRecord(
            run_id=run.run_id,
            dataset=run.dataset,
            provenance=run.provenance,
            created_at=run.created_at.astimezone(UTC),
            run_json=run.model_dump(mode="json"),
        )
    )
    session.commit()


def list_benchmark_runs(session: Session, limit: int = 20) -> list[BenchmarkRun]:
    rows = session.scalars(
        select(BenchmarkRunRecord).order_by(BenchmarkRunRecord.created_at.desc()).limit(limit)
    )
    return [BenchmarkRun.model_validate(r.run_json) for r in rows]
