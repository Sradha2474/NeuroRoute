import type { BenchmarkResults, BenchmarkRunRequest } from "../types/benchmark";
import { apiRequest } from "./api";

export const getBenchmarkResults = () => apiRequest<BenchmarkResults>("/benchmark/results");

/** The backend currently answers 501 (Phase 6). */
export const runBenchmark = (request: BenchmarkRunRequest) =>
  apiRequest<never>("/benchmark/run", { method: "POST", json: request });
