import { useEffect, useState } from "react";
import ComparisonChart from "../components/analytics/ComparisonChart";
import MetricCard from "../components/analytics/MetricCard";
import ErrorState from "../components/common/ErrorState";
import { getBenchmarkResults } from "../services/benchmarkService";
import type { BenchmarkRun, Pipeline, PipelineMetrics } from "../types/benchmark";
import { errorMessage, formatCount, formatLabel } from "../utils/formatters";

const PIPELINES: Pipeline[] = ["fixed_small", "fixed_large", "neuroroute"];

const CHARTS: { title: string; metric: keyof Omit<PipelineMetrics, "pipeline"> }[] = [
  { title: "Total cost (USD)", metric: "total_cost_usd" },
  { title: "Mean latency (ms)", metric: "mean_latency_ms" },
  { title: "Accuracy (0–1)", metric: "accuracy" },
  { title: "Total tokens", metric: "total_tokens" },
  { title: "Escalation rate (0–1)", metric: "escalation_rate" },
];

export default function Benchmarks() {
  const [run, setRun] = useState<BenchmarkRun | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getBenchmarkResults()
      .then(({ runs }) => setRun(runs[0] ?? null))
      .catch((cause) => setError(errorMessage(cause)));
  }, []);

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Benchmark Arena</h1>
      <p className="text-sm text-muted">
        Fixed small vs fixed large vs NeuroRoute. The benchmark runner is planned for Phase 6; only
        measured results will appear here.
      </p>
      {error && <ErrorState message={error} />}
      {run?.provenance === "mock" && <ErrorState message="These results are MOCK data." />}
      <div className="grid gap-2 sm:grid-cols-3">
        <MetricCard label="Evaluated samples" value={formatCount(run?.metrics[0]?.sample_count)} />
        <MetricCard label="Graded samples" value={formatCount(run?.metrics[0]?.graded_count)} />
        <MetricCard label="Dataset" value={run?.dataset ?? "—"} />
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        {CHARTS.map(({ title, metric }) => (
          <ComparisonChart
            key={metric}
            title={title}
            data={PIPELINES.map((pipeline) => ({
              label: formatLabel(pipeline),
              value: run?.metrics.find((m) => m.pipeline === pipeline)?.[metric] ?? null,
            }))}
          />
        ))}
      </div>
    </div>
  );
}
