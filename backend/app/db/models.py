"""Initial execution-log schema (feeds history and, later, the learning engine)."""

from datetime import UTC, datetime

from sqlalchemy import JSON, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


def _now() -> datetime:
    return datetime.now(UTC)


class ExecutionRecord(Base):
    __tablename__ = "executions"

    execution_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(default=_now, index=True)
    execution_mode: Mapped[str] = mapped_column(String(8), index=True)
    status: Mapped[str] = mapped_column(String(16))
    termination_reason: Mapped[str | None] = mapped_column(String(32))
    query_text: Mapped[str] = mapped_column(Text)
    optimization_mode: Mapped[str] = mapped_column(String(16))
    task_category: Mapped[str] = mapped_column(String(32), index=True)
    complexity_score: Mapped[float | None]
    workflow_signature: Mapped[str | None] = mapped_column(String(255), index=True)
    verification_status: Mapped[str] = mapped_column(String(16))
    # Ground truth only (benchmark label or explicit user confirmation); None = unknown.
    known_correct: Mapped[bool | None]
    input_tokens: Mapped[int | None]
    output_tokens: Mapped[int | None]
    cost_usd: Mapped[float | None]
    cost_is_estimate: Mapped[bool] = mapped_column(default=True)
    latency_ms: Mapped[float | None]
    escalation_count: Mapped[int] = mapped_column(default=0)
    # Full ExecutionResponse snapshot, including every graph detail.
    response_json: Mapped[dict] = mapped_column(JSON)


class NodeExecutionRecord(Base):
    """One row per node run: model/tool usage, failures and recovery."""

    __tablename__ = "node_executions"

    id: Mapped[int] = mapped_column(primary_key=True)
    execution_id: Mapped[str] = mapped_column(
        ForeignKey("executions.execution_id", ondelete="CASCADE"), index=True
    )
    workflow_revision: Mapped[int] = mapped_column(default=1)
    node_id: Mapped[str] = mapped_column(String(64))
    node_type: Mapped[str] = mapped_column(String(32))
    component_id: Mapped[str] = mapped_column(String(128), index=True)
    status: Mapped[str] = mapped_column(String(16))
    duration_ms: Mapped[float | None]
    input_tokens: Mapped[int | None]
    output_tokens: Mapped[int | None]
    cost_usd: Mapped[float | None]
    error: Mapped[str | None] = mapped_column(Text)


class FeedbackRecord(Base):
    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(primary_key=True)
    execution_id: Mapped[str] = mapped_column(
        ForeignKey("executions.execution_id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(default=_now)
    rating: Mapped[int]
    known_correct: Mapped[bool | None]
    comment: Mapped[str | None] = mapped_column(Text)


class BenchmarkRunRecord(Base):
    __tablename__ = "benchmark_runs"

    run_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    dataset: Mapped[str] = mapped_column(String(64), index=True)
    provenance: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(default=_now, index=True)
    run_json: Mapped[dict] = mapped_column(JSON)


class UploadedDocumentRecord(Base):
    __tablename__ = "uploaded_documents"

    file_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    kind: Mapped[str] = mapped_column(String(16))
    filename: Mapped[str] = mapped_column(String(255))
    size_bytes: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(default=_now, index=True)
