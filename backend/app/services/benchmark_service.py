"""Runs fixed_small vs fixed_large vs neuroroute over evaluation datasets."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.constants import ExecutionMode, ExecutionStatus, OptimizationMode
from app.core.exceptions import NotFoundError
from app.db import repositories
from app.engine.model_registry import model_registry
from app.schemas.benchmark import BenchmarkRun, BenchmarkRunRequest, DataProvenance
from app.schemas.query import AttachmentRef, QueryRequest
from app.services.inference_service import execute_pipeline

REPO_ROOT = Path(__file__).resolve().parents[3]
EVAL_DIR = REPO_ROOT / "evaluation"
DATASETS_DIR = EVAL_DIR / "datasets"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation.metrics import aggregate, grade  # noqa: E402


def load_dataset(name: str) -> list[dict]:
    path = DATASETS_DIR / f"{name}.json"
    if not path.exists():
        raise NotFoundError(f"Benchmark dataset '{name}' was not found.")
    data = json.loads(path.read_text(encoding="utf-8"))
    return list(data.get("items", []))


async def run_benchmark(
    request: BenchmarkRunRequest,
    session: Session,
    settings: Settings | None = None,
) -> BenchmarkRun:
    """Execute each requested pipeline across the dataset and persist the run."""
    cfg = settings or get_settings()
    items = load_dataset(request.dataset)
    metrics_list = []
    saw_mock = model_registry.is_mock_only()

    for pipeline in request.pipelines:
        records: list[dict] = []
        for item in items:
            # Skip unattached fixture items that explicitly require missing local files.
            if item.get("requires_fixture") and not item.get("attachments"):
                records.append(
                    {
                        "correct": None,
                        "latency_ms": None,
                        "total_tokens": None,
                        "cost_usd": None,
                        "escalation_count": 0,
                        "failed": False,
                    }
                )
                continue

            q_req = QueryRequest(
                query=item["query"],
                attachments=[AttachmentRef(**a) for a in item.get("attachments", [])],
                optimization_mode=OptimizationMode.BALANCED,
            )
            exec_res = await execute_pipeline(
                q_req,
                cfg,
                session=session,
                pipeline_override=pipeline if pipeline.value != "neuroroute" else None,
            )
            if exec_res.execution_mode == ExecutionMode.MOCK:
                saw_mock = True

            correct = grade(
                exec_res.answer, item.get("expected_answer"), item.get("grading", "manual")
            )
            records.append(
                {
                    "correct": correct,
                    "latency_ms": exec_res.execution_time_ms,
                    "total_tokens": exec_res.token_usage.total_tokens
                    if exec_res.token_usage
                    else None,
                    "cost_usd": exec_res.cost_usd,
                    "escalation_count": exec_res.escalation_count,
                    "failed": exec_res.status == ExecutionStatus.FAILED,
                }
            )
        metrics_list.append(aggregate(pipeline, records))

    provenance = DataProvenance.MOCK if saw_mock else DataProvenance.MEASURED
    run = BenchmarkRun(
        run_id=uuid4().hex,
        dataset=request.dataset,
        provenance=provenance,
        created_at=datetime.now(UTC),
        metrics=metrics_list,
    )
    repositories.save_benchmark_run(session, run)
    return run
