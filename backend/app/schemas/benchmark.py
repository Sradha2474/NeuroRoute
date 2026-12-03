"""Benchmark contract. Mirrors frontend/src/types/benchmark.ts."""

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class Pipeline(StrEnum):
    FIXED_SMALL = "fixed_small"
    FIXED_LARGE = "fixed_large"
    NEUROROUTE = "neuroroute"


class DataProvenance(StrEnum):
    MEASURED = "measured"
    MOCK = "mock"


class BenchmarkRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset: str = Field("sample_queries", pattern=r"^[a-z0-9_]{1,64}$")
    pipelines: list[Pipeline] = Field(default_factory=lambda: list(Pipeline), min_length=1)


class PipelineMetrics(BaseModel):
    """All overheads (routing, verification, retrieval, failed calls) must be included."""

    pipeline: Pipeline
    sample_count: int
    graded_count: int
    accuracy: float | None = Field(None, ge=0, le=1)
    mean_latency_ms: float | None = None
    total_tokens: int | None = None
    total_cost_usd: float | None = None
    escalation_rate: float | None = Field(None, ge=0, le=1)
    failure_rate: float | None = Field(None, ge=0, le=1)
    recovery_rate: float | None = Field(None, ge=0, le=1)


class BenchmarkRun(BaseModel):
    run_id: str
    dataset: str
    provenance: DataProvenance
    created_at: datetime
    metrics: list[PipelineMetrics]


class BenchmarkResults(BaseModel):
    runs: list[BenchmarkRun]
