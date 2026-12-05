/** Mirrors backend/app/schemas/{query,execution,feedback}.py. */

import type { OptimizationMode, TokenUsage, WorkflowGraph } from "./workflow";

export type ExecutionStatus = "queued" | "running" | "completed" | "failed" | "terminated";

export type TerminationReason =
  | "verified"
  | "unverified"
  | "budget_exhausted"
  | "timeout"
  | "max_escalations"
  | "no_provider"
  | "error";

export type ExecutionMode = "live" | "mock";

export type TaskCategory =
  | "general_knowledge"
  | "math"
  | "document_qa"
  | "complex_reasoning"
  | "multimodal"
  | "unknown";

export type VerificationStatus = "not_run" | "passed" | "failed" | "inconclusive";

export type AttachmentKind = "pdf" | "image";

export interface AttachmentRef {
  file_id: string;
  kind: AttachmentKind;
  filename: string;
}

export interface QueryRequest {
  query: string;
  attachments: AttachmentRef[];
  optimization_mode: OptimizationMode;
  max_cost_usd: number | null;
  timeout_seconds: number | null;
  max_escalations: number | null;
  conversation_context?: string | null;
}

export interface UploadResponse {
  file_id: string;
  kind: AttachmentKind;
  filename: string;
  size_bytes: number;
}

export interface VerificationCheck {
  name: string;
  status: VerificationStatus;
  detail: string;
}

export interface VerificationReport {
  status: VerificationStatus;
  checks: VerificationCheck[];
}

export interface Citation {
  source_id: string;
  filename: string;
  page: number | null;
  snippet: string;
}

export interface ExecutionResponse {
  execution_id: string;
  execution_mode: ExecutionMode;
  status: ExecutionStatus;
  termination_reason: TerminationReason | null;
  query: string;
  optimization_mode: OptimizationMode;
  answer: string | null;
  task_category: TaskCategory;
  complexity_score: number | null;
  workflow: WorkflowGraph | null;
  models_used: string[];
  tools_used: string[];
  verification: VerificationReport;
  token_usage: TokenUsage | null;
  cost_usd: number | null;
  cost_is_estimate: boolean;
  execution_time_ms: number | null;
  escalation_count: number;
  citations: Citation[];
  warnings: string[];
  created_at: string;
}

export interface ExecutionSummary {
  execution_id: string;
  execution_mode: ExecutionMode;
  status: ExecutionStatus;
  query: string;
  task_category: TaskCategory;
  optimization_mode: OptimizationMode;
  verification_status: VerificationStatus;
  cost_usd: number | null;
  execution_time_ms: number | null;
  escalation_count: number;
  created_at: string;
}

export interface ExecutionList {
  items: ExecutionSummary[];
  total: number;
  limit: number;
  offset: number;
}

export interface FeedbackRequest {
  rating: number;
  known_correct: boolean | null;
  comment: string | null;
}
