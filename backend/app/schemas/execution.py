"""Execution response contract. Mirrors frontend/src/types/execution.ts.

There is deliberately no "confidence percentage": confidence is expressed only as
the outcome of named, evidence-based verification checks.
"""

from datetime import datetime

from pydantic import BaseModel, Field

from app.core.constants import (
    ExecutionMode,
    ExecutionStatus,
    OptimizationMode,
    TaskCategory,
    TerminationReason,
    VerificationStatus,
)
from app.schemas.workflow import TokenUsage, WorkflowGraph


class VerificationCheck(BaseModel):
    name: str
    status: VerificationStatus
    detail: str


class VerificationReport(BaseModel):
    status: VerificationStatus = VerificationStatus.NOT_RUN
    checks: list[VerificationCheck] = Field(default_factory=list)


class Citation(BaseModel):
    source_id: str
    filename: str
    page: int | None = None
    snippet: str


class ExecutionResponse(BaseModel):
    execution_id: str
    execution_mode: ExecutionMode
    status: ExecutionStatus
    termination_reason: TerminationReason | None = None
    query: str
    optimization_mode: OptimizationMode
    answer: str | None = None
    task_category: TaskCategory = TaskCategory.UNKNOWN
    complexity_score: float | None = Field(None, ge=0, le=1)
    workflow: WorkflowGraph | None = None
    models_used: list[str] = Field(default_factory=list)
    tools_used: list[str] = Field(default_factory=list)
    verification: VerificationReport = Field(default_factory=VerificationReport)
    token_usage: TokenUsage | None = None
    cost_usd: float | None = Field(None, ge=0)
    cost_is_estimate: bool = True
    execution_time_ms: float | None = Field(None, ge=0)
    escalation_count: int = Field(0, ge=0)
    citations: list[Citation] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    created_at: datetime


class ExecutionSummary(BaseModel):
    execution_id: str
    execution_mode: ExecutionMode
    status: ExecutionStatus
    query: str
    task_category: TaskCategory
    optimization_mode: OptimizationMode
    verification_status: VerificationStatus
    cost_usd: float | None
    execution_time_ms: float | None
    escalation_count: int
    created_at: datetime


class ExecutionList(BaseModel):
    items: list[ExecutionSummary]
    total: int
    limit: int
    offset: int
