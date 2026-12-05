import { Play } from "lucide-react";
import { useEffect, useState } from "react";
import ComparisonChart from "../components/analytics/ComparisonChart";
import MetricCard from "../components/analytics/MetricCard";
import ErrorState from "../components/common/ErrorState";
import LoadingState from "../components/common/LoadingState";
import { getBenchmarkResults, runBenchmark } from "../services/benchmarkService";
import type { BenchmarkRun, Pipeline, PipelineMetrics } from "../types/benchmark";
import { errorMessage, formatCount, formatLabel } from "../utils/formatters";

const PIPELINES: Pipeline[] = ["fixed_small", "fixed_large", "neuroroute"];

const CHARTS: { title: string; metric: keyof Omit<PipelineMetrics, "pipeline"> }[] = [
  { title: "Total cost (USD)", metric: "total_cost_usd" },
  { title: "Mean latency (ms)", metric: "mean_latency_ms" },
  { title: "Accuracy (0–1)", metric: "accuracy" },
  { title: "Total tokens", metric: "total_tokens" },
  { title: "Escalation rate (0–1)", metric: "escalation_rate" },
  { title: "Failure rate (0–1)", metric: "failure_rate" },
];

export default function Benchmarks() {
  const [runs, setRuns] = useState<BenchmarkRun[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [selectedPipelines, setSelectedPipelines] = useState<Pipeline[]>(PIPELINES);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getBenchmarkResults()
      .then((res) => {
        setRuns(res.runs);
        setSelectedRunId(res.runs[0]?.run_id ?? null);
      })
      .catch((cause) => setError(errorMessage(cause)));
  }, []);

  const run = runs.find((r) => r.run_id === selectedRunId) ?? runs[0] ?? null;

  function togglePipeline(pipeline: Pipeline) {
    setSelectedPipelines((prev) =>
      prev.includes(pipeline)
        ? prev.length > 1
          ? prev.filter((p) => p !== pipeline)
          : prev
        : [...prev, pipeline],
    );
  }

  async function handleRun() {
    setRunning(true);
    setError(null);
    try {
      const created = await runBenchmark({
        dataset: "sample_queries",
        pipelines: selectedPipelines,
      });
      setRuns((prev) => [created, ...prev]);
      setSelectedRunId(created.run_id);
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-ink">Benchmark Arena</h1>
          <p className="mt-1 text-sm text-muted">
            Compare Fixed Small, Fixed Large, and NeuroRoute adaptive routing across accuracy, cost,
            and latency.
          </p>
        </div>
        <button
          type="button"
          disabled={running}
          onClick={handleRun}
          className="flex cursor-pointer items-center gap-2 rounded-lg bg-accent px-4 py-2 text-sm font-medium text-black transition-colors hover:bg-sky-300 disabled:opacity-40"
        >
          <Play className="size-4" /> {running ? "Running suite…" : "Run Benchmark"}
        </button>
      </div>

      <div className="panel flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex flex-wrap items-center gap-4">
          <span className="font-medium text-muted">Pipelines</span>
          {PIPELINES.map((p) => (
            <label key={p} className="flex cursor-pointer items-center gap-2 text-ink">
              <input
                type="checkbox"
                className="accent-sky-400"
                checked={selectedPipelines.includes(p)}
                onChange={() => togglePipeline(p)}
              />
              {formatLabel(p)}
            </label>
          ))}
        </div>
        {runs.length > 0 && (
          <label className="flex items-center gap-2 text-muted">
            Run:
            <select
              className="rounded-lg border border-line bg-canvas px-2.5 py-1 text-xs text-ink outline-none focus:border-accent"
              value={run?.run_id ?? ""}
              onChange={(e) => setSelectedRunId(e.target.value)}
            >
              {runs.map((r) => (
                <option key={r.run_id} value={r.run_id}>
                  {r.dataset} · {formatLabel(r.provenance)} ·{" "}
                  {new Date(r.created_at).toLocaleTimeString()}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>

      {running && <LoadingState label="Executing benchmark across selected pipelines…" />}
      {error && <ErrorState message={error} />}
      {run?.provenance === "mock" && (
        <ErrorState message="Mock provenance: results were generated using deterministic mock LLM providers. Configure live keys in backend/.env for measured inference benchmarks." />
      )}

      <div className="grid gap-3 sm:grid-cols-4">
        <MetricCard label="Evaluated samples" value={formatCount(run?.metrics[0]?.sample_count)} />
        <MetricCard label="Graded samples" value={formatCount(run?.metrics[0]?.graded_count)} />
        <MetricCard label="Dataset" value={run?.dataset ?? "—"} />
        <MetricCard label="Provenance" value={run ? formatLabel(run.provenance) : "—"} />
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
