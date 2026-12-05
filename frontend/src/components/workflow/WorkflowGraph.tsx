import { Background, Controls, ReactFlow, type Edge } from "@xyflow/react";
import { useMemo, useState } from "react";
import type { WorkflowGraph as Graph, WorkflowNode as WorkflowNodeData } from "../../types/workflow";
import { formatCost, formatDuration, formatLabel } from "../../utils/formatters";
import WorkflowLegend from "./WorkflowLegend";
import WorkflowNode, { type FlowNode } from "./WorkflowNode";

const nodeTypes = { workflow: WorkflowNode };

/** Column = longest dependency chain; row = order within the column. */
function layout(graph: Graph): FlowNode[] {
  const byId = new Map(graph.nodes.map((n) => [n.node_id, n]));
  const depths = new Map<string, number>();
  const depth = (id: string): number => {
    let value = depths.get(id);
    if (value === undefined) {
      const deps = byId.get(id)?.dependencies ?? [];
      value = deps.length ? Math.max(...deps.map(depth)) + 1 : 0;
      depths.set(id, value);
    }
    return value;
  };
  const rows = new Map<number, number>();
  return graph.nodes.map((node) => {
    const column = depth(node.node_id);
    const row = rows.get(column) ?? 0;
    rows.set(column, row + 1);
    return {
      id: node.node_id,
      type: "workflow",
      position: { x: column * 255, y: row * 115 },
      data: { node },
    };
  });
}

export default function WorkflowGraph({ graph }: { graph: Graph | null }) {
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const nodes = useMemo(() => (graph ? layout(graph) : []), [graph]);
  const edges: Edge[] = (graph?.edges ?? []).map(({ source, target }) => ({
    id: `${source}->${target}`,
    source,
    target,
    animated: graph?.nodes.some((n) => n.node_id === target && n.status === "running"),
    style: { stroke: "#38bdf8", strokeWidth: 1.5 },
  }));

  const inspected: WorkflowNodeData | null =
    graph?.nodes.find((n) => n.node_id === selectedNodeId) ?? null;

  return (
    <section className="panel space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-sm font-medium text-ink">Execution Graph</h2>
        {graph && (
          <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
            <span className="rounded-full border border-accent/30 bg-accent/10 px-2.5 py-0.5 font-medium text-accent">
              Revision {graph.revision}
            </span>
            {graph.estimated_cost_usd !== null && (
              <span className="font-mono">Est. {formatCost(graph.estimated_cost_usd)}</span>
            )}
            {graph.estimated_latency_ms !== null && (
              <span className="font-mono">{formatDuration(graph.estimated_latency_ms)}</span>
            )}
          </div>
        )}
      </div>
      {graph ? (
        <>
          <p className="text-xs text-muted">{graph.planning_explanation}</p>
          <div className="h-72 overflow-hidden rounded-xl border border-line bg-canvas">
            <ReactFlow
              key={graph.workflow_id}
              nodes={nodes}
              edges={edges}
              nodeTypes={nodeTypes}
              colorMode="dark"
              fitView
              fitViewOptions={{ padding: 0.32, maxZoom: 0.95 }}
              nodesDraggable={false}
              nodesConnectable={false}
              onNodeClick={(_event, node) => setSelectedNodeId(node.id)}
              onPaneClick={() => setSelectedNodeId(null)}
            >
              <Background color="rgba(255,255,255,0.05)" gap={20} />
              <Controls showInteractive={false} />
            </ReactFlow>
          </div>
          {inspected && (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-line bg-canvas px-3.5 py-2 text-xs">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium text-ink">{formatLabel(inspected.node_type)}</span>
                <span className="font-mono text-accent">{inspected.component_id}</span>
                <span className="text-muted">· {formatLabel(inspected.status)}</span>
              </div>
              <div className="font-mono text-muted">
                {formatDuration(inspected.duration_ms)}
                {inspected.token_usage ? ` · ${inspected.token_usage.total_tokens} tokens` : ""}
                {inspected.cost_usd !== null ? ` · ${formatCost(inspected.cost_usd)}` : ""}
              </div>
            </div>
          )}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <WorkflowLegend />
            <span className="text-[11px] text-muted">Click any node to inspect</span>
          </div>
        </>
      ) : (
        <div className="flex h-64 flex-col items-center justify-center gap-1.5 rounded-xl border border-dashed border-line bg-canvas px-4 text-center">
          <span className="text-sm font-medium text-zinc-300">No active workflow</span>
          <span className="max-w-sm text-xs text-muted">
            Submit a query on the left to inspect the runtime DAG, parallel tool execution, and
            verification pathway.
          </span>
        </div>
      )}
    </section>
  );
}
