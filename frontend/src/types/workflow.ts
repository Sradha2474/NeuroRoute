/** Mirrors backend/app/schemas/workflow.py (checked by backend/tests/test_contract.py). */

export type OptimizationMode = "low_cost" | "balanced" | "high_accuracy";

export type NodeStatus = "pending" | "running" | "completed" | "failed" | "skipped" | "escalated";

export type NodeType =
  | "small_llm"
  | "large_llm"
  | "retrieval"
  | "calculator"
  | "vision"
  | "verification"
  | "aggregation";

export type StreamEventType = "execution_started" | "node_update" | "execution_completed";

export interface TokenUsage {
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
}

export interface WorkflowNode {
  node_id: string;
  node_type: NodeType;
  component_id: string;
  dependencies: string[];
  input_refs: string[];
  status: NodeStatus;
  duration_ms: number | null;
  output_refs: string[];
  token_usage: TokenUsage | null;
  cost_usd: number | null;
  error: string | null;
}

export interface WorkflowEdge {
  source: string;
  target: string;
}

export interface WorkflowGraph {
  workflow_id: string;
  revision: number;
  parent_workflow_id: string | null;
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
  optimization_mode: OptimizationMode;
  estimated_cost_usd: number | null;
  estimated_latency_ms: number | null;
  planning_explanation: string;
}

export interface StreamEvent {
  type: StreamEventType;
  execution_id: string;
  node: WorkflowNode | null;
  replay: boolean;
}
