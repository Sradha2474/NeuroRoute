import type {
  ExecutionList,
  ExecutionResponse,
  QueryRequest,
  UploadResponse,
} from "../types/execution";
import type { ModelList } from "../types/models";
import { API_BASE_URL, apiRequest } from "./api";

export const submitQuery = (request: QueryRequest) =>
  apiRequest<ExecutionResponse>("/query", {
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

export const listExecutions = () => apiRequest<ExecutionList>("/executions");

export const getExecution = (id: string) =>
  apiRequest<ExecutionResponse>(`/executions/${encodeURIComponent(id)}`);

export const listModels = () => apiRequest<ModelList>("/models");

export const executionStreamUrl = (id: string) =>
  `${API_BASE_URL}/executions/${encodeURIComponent(id)}/stream`;
