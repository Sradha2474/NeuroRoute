"""Benchmark CLI: validates datasets and runs the 3-pipeline evaluation suite."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.database import SessionLocal, init_db  # noqa: E402
from app.schemas.benchmark import BenchmarkRunRequest  # noqa: E402
from app.services.benchmark_service import run_benchmark  # noqa: E402

DATASET = Path(__file__).parent / "datasets" / "sample_queries.json"
RESULTS_DIR = Path(__file__).parent / "results"


async def _run() -> int:
    data = json.loads(DATASET.read_text(encoding="utf-8"))
    ids = [item["id"] for item in data["items"]]
    if len(ids) != len(set(ids)):
        print("Dataset error: duplicate ids.")
        return 1
    print(f"Dataset OK: {len(ids)} fixture items ({data['provenance']}).")

    init_db()
    with SessionLocal() as session:
        run = await run_benchmark(BenchmarkRunRequest(dataset="sample_queries"), session=session)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = RESULTS_DIR / f"benchmark_{run.run_id[:8]}.json"
    out_path.write_text(run.model_dump_json(indent=2), encoding="utf-8")
    print(f"Provenance: {run.provenance.value} | Saved: {out_path}")
    for m in run.metrics:
        print(
            f"  {m.pipeline.value:12s} | acc={m.accuracy} | lat={m.mean_latency_ms}ms "
            f"| tokens={m.total_tokens} | cost=${m.total_cost_usd} | esc={m.escalation_rate}"
        )
    return 0


def main() -> int:
    return asyncio.run(_run())


if __name__ == "__main__":
    sys.exit(main())
