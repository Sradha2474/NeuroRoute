import type { BenchmarkResults, BenchmarkRun, BenchmarkRunRequest } from "../types/benchmark";
import { apiRequest } from "./api";

export const getBenchmarkResults = () => apiRequest<BenchmarkResults>("/benchmark/results");

export const runBenchmark = (request: BenchmarkRunRequest) =>
  apiRequest<BenchmarkRun>("/benchmark/run", {
    method: "POST",
    json: request,
    timeoutMs: 120_000,
  });
