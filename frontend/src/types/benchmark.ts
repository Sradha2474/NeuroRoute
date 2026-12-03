/** Mirrors backend/app/schemas/benchmark.py. */

export type Pipeline = "fixed_small" | "fixed_large" | "neuroroute";

export type DataProvenance = "measured" | "mock";

export interface BenchmarkRunRequest {
  dataset: string;
  pipelines: Pipeline[];
}

export interface PipelineMetrics {
  pipeline: Pipeline;
  sample_count: number;
  graded_count: number;
  accuracy: number | null;
  mean_latency_ms: number | null;
  total_tokens: number | null;
  total_cost_usd: number | null;
  escalation_rate: number | null;
  failure_rate: number | null;
  recovery_rate: number | null;
}

export interface BenchmarkRun {
  run_id: string;
  dataset: string;
  provenance: DataProvenance;
  created_at: string;
  metrics: PipelineMetrics[];
}

export interface BenchmarkResults {
  runs: BenchmarkRun[];
}
