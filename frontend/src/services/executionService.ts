import type {
  ExecutionList,
  ExecutionResponse,
  FeedbackRequest,
  QueryRequest,
  UploadResponse,
} from "../types/execution";
import type { ModelList } from "../types/models";
import { API_BASE_URL, apiRequest } from "./api";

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

export const getExecution = (id: string) =>
  apiRequest<ExecutionResponse>(`/executions/${encodeURIComponent(id)}`);

export const submitFeedback = (id: string, feedback: FeedbackRequest) =>
  apiRequest<{ status: string; execution_id: string; rating: number }>(
    `/executions/${encodeURIComponent(id)}/feedback`,
    { method: "POST", json: feedback },
  );

export const listModels = () => apiRequest<ModelList>("/models");

export const executionStreamUrl = (id: string) =>
  `${API_BASE_URL}/executions/${encodeURIComponent(id)}/stream`;
