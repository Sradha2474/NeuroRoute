"""Fails when frontend TypeScript types drift from backend Pydantic schemas.

Checks field names and enum values (not field types).
"""

import re
from pathlib import Path

import pytest

from app.core import constants
from app.schemas import benchmark, execution, feedback, model, query, workflow

TYPES_DIR = Path(__file__).resolve().parents[2] / "frontend" / "src" / "types"
SOURCE = "\n".join(p.read_text(encoding="utf-8") for p in sorted(TYPES_DIR.glob("*.ts")))

MODELS = [
    workflow.TokenUsage,
    workflow.WorkflowNode,
    workflow.WorkflowEdge,
    workflow.WorkflowGraph,
    workflow.StreamEvent,
    query.AttachmentRef,
    query.QueryRequest,
    query.UploadResponse,
    execution.VerificationCheck,
    execution.VerificationReport,
    execution.Citation,
    execution.ExecutionResponse,
    execution.ExecutionSummary,
    execution.ExecutionList,
    model.ModelInfo,
    model.ModelList,
    benchmark.BenchmarkRunRequest,
    benchmark.PipelineMetrics,
    benchmark.BenchmarkRun,
    benchmark.BenchmarkResults,
    feedback.FeedbackRequest,
]
ENUMS = [
    constants.OptimizationMode,
    constants.NodeStatus,
    constants.NodeType,
    constants.ExecutionStatus,
    constants.TerminationReason,
    constants.ExecutionMode,
    constants.TaskCategory,
    constants.VerificationStatus,
    constants.AttachmentKind,
    constants.ModelTier,
    constants.StreamEventType,
    benchmark.Pipeline,
    benchmark.DataProvenance,
]


@pytest.mark.parametrize("schema", MODELS, ids=lambda m: m.__name__)
def test_interface_fields_match(schema):
    match = re.search(rf"export interface {schema.__name__} \{{(.*?)\n\}}", SOURCE, re.S)
    assert match, f"TypeScript interface {schema.__name__} is missing"
    fields = set(re.findall(r"^  (\w+)\??:", match.group(1), re.M))
    assert fields == set(schema.model_fields)


@pytest.mark.parametrize("enum", ENUMS, ids=lambda e: e.__name__)
def test_union_values_match(enum):
    match = re.search(rf"export type {enum.__name__} =(.*?);", SOURCE, re.S)
    assert match, f"TypeScript type {enum.__name__} is missing"
    assert set(re.findall(r'"([^"]+)"', match.group(1))) == {member.value for member in enum}
