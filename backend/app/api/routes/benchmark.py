"""Benchmark endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db import repositories
from app.db.database import get_session
from app.schemas.benchmark import BenchmarkResults, BenchmarkRun, BenchmarkRunRequest
from app.services import benchmark_service

router = APIRouter(prefix="/benchmark", tags=["benchmark"])


@router.post("/run", response_model=BenchmarkRun)
async def run(
    request: BenchmarkRunRequest,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> BenchmarkRun:
    return await benchmark_service.run_benchmark(request, session, settings)


@router.get("/results", response_model=BenchmarkResults)
def results(session: Session = Depends(get_session)) -> BenchmarkResults:
    return BenchmarkResults(runs=repositories.list_benchmark_runs(session))
