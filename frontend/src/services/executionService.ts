import type {
  ExecutionList,
  ExecutionResponse,
  FeedbackRequest,
  QueryRequest,
  UploadResponse,
} from "../types/execution";
import type { ModelList } from "../types/models";
import { API_BASE_URL, apiRequest } from "./api";

export interface ExecutionStats {
  total_executions: number;
  live_executions: number;
  mock_executions: number;
  verified_passed: number;
  escalated_executions: number;
  total_cost_usd: number;
  estimated_large_baseline_cost_usd: number;
  estimated_savings_usd: number;
  mean_latency_ms: number | null;
}

export const submitQuery = (request: QueryRequest, options?: { live?: boolean }) =>
  apiRequest<ExecutionResponse>(options?.live ? "/query?live=true" : "/query", {
    method: "POST",
    json: request,
    // Slightly longer than the server-side execution timeout.
    timeoutMs: ((request.timeout_seconds ?? 60) + 5) * 1000,
  });

export function uploadFile(file: File) {
  const form = new FormData();
  form.append("file", file);
  return apiRequest<UploadResponse>("/upload", { method: "POST", form, timeoutMs: 60_000 });
}

export const listExecutions = (limit = 50, offset = 0) =>
  apiRequest<ExecutionList>(`/executions?limit=${limit}&offset=${offset}`);

export interface LearningSummary {
  router_mode: "scikit_learn" | "heuristic";
  live_verified_samples: number;
  min_samples_required: number;
  top_pathways: {
    task_category: string;
    workflow_signature: string;
    samples: number;
    success_rate: number | null;
    ewma_latency_ms: number | null;
    ewma_cost_usd: number | null;
  }[];
}

export const listUploads = () =>
  apiRequest<{ items: UploadResponse[] }>("/uploads");

export const getLearningSummary = () => apiRequest<LearningSummary>("/executions/learning");

export const getExecutionStats = () => apiRequest<ExecutionStats>("/executions/stats");

export const getExecution = (id: string) =>
  apiRequest<ExecutionResponse>(`/executions/${encodeURIComponent(id)}`);

export const submitFeedback = (id: string, feedback: FeedbackRequest) =>
  apiRequest<{ status: string; execution_id: string; rating: number }>(
    `/executions/${encodeURIComponent(id)}/feedback`,
    { method: "POST", json: feedback },
  );

export const listModels = () => apiRequest<ModelList>("/models");

export const setModelAvailability = (modelId: string, available: boolean) =>
  apiRequest<{ model_id: string; available: boolean }>(
    `/models/${modelId}/availability`,
    { method: "POST", json: { available } },
  );

export const injectModelFaultOnce = (modelId: string) =>
  apiRequest<{ model_id: string; fault_armed: boolean }>(
    `/models/${modelId}/fault-once`,
    { method: "POST" },
  );

export const executionStreamUrl = (id: string) =>
  `${API_BASE_URL}/executions/${encodeURIComponent(id)}/stream`;
