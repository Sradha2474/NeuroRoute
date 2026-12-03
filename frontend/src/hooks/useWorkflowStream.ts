import { useEffect, useState } from "react";
import { executionStreamUrl } from "../services/executionService";
import type { StreamEvent, StreamEventType, WorkflowGraph, WorkflowNode } from "../types/workflow";

export type StreamState = "idle" | "streaming" | "done" | "error";

/**
 * Overlays node updates from SSE onto a graph.
 * Phase 0: the backend replays a finished execution; Phase 3 makes this live.
 */
export function useWorkflowStream(executionId: string | null, graph: WorkflowGraph | null) {
  const [updates, setUpdates] = useState<Record<string, WorkflowNode>>({});
  const [state, setState] = useState<StreamState>("idle");

  useEffect(() => {
    setUpdates({});
    if (!executionId) {
      setState("idle");
      return;
    }
    setState("streaming");
    const source = new EventSource(executionStreamUrl(executionId));
    const on = (type: StreamEventType, handler: (event: StreamEvent) => void) =>
      source.addEventListener(type, (message) =>
        handler(JSON.parse((message as MessageEvent<string>).data) as StreamEvent),
      );

    on("node_update", ({ node }) => {
      if (node) setUpdates((current) => ({ ...current, [node.node_id]: node }));
    });
    on("execution_completed", () => {
      setState("done");
      source.close(); // Otherwise EventSource reconnects and replays forever.
    });
    source.onerror = () => {
      setState("error");
      source.close();
    };
    return () => source.close();
  }, [executionId]);

  const merged: WorkflowGraph | null = graph && {
    ...graph,
    nodes: graph.nodes.map((node) => updates[node.node_id] ?? node),
  };
  return { graph: merged, state };
}
