"""Benchmark endpoints."""

from fastapi import APIRouter

from app.schemas.benchmark import BenchmarkResults, BenchmarkRunRequest
from app.services import benchmark_service

router = APIRouter(prefix="/benchmark", tags=["benchmark"])


@router.post("/run", status_code=501)
def run(request: BenchmarkRunRequest) -> None:
    benchmark_service.run_benchmark()


@router.get("/results", response_model=BenchmarkResults)
def results() -> BenchmarkResults:
    # Truthfully empty: no benchmark has been run. TODO(Phase 6): load stored runs.
    return BenchmarkResults(runs=[])
