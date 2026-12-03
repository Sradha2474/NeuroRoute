import { Background, Controls, ReactFlow, type Edge } from "@xyflow/react";
import { useMemo } from "react";
import type { WorkflowGraph as Graph } from "../../types/workflow";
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
      position: { x: column * 250, y: row * 100 },
      data: { node },
    };
  });
}

export default function WorkflowGraph({ graph }: { graph: Graph | null }) {
  const nodes = useMemo(() => (graph ? layout(graph) : []), [graph]);
  const edges: Edge[] = (graph?.edges ?? []).map(({ source, target }) => ({
    id: `${source}->${target}`,
    source,
    target,
  }));

  return (
    <section className="panel space-y-3">
      <h2 className="text-sm font-medium">Execution graph</h2>
      {graph ? (
        <>
          <p className="text-xs text-muted">{graph.planning_explanation}</p>
          <div className="h-72 rounded-md border border-line bg-canvas">
            <ReactFlow
              key={graph.workflow_id}
              nodes={nodes}
              edges={edges}
              nodeTypes={nodeTypes}
              colorMode="dark"
              fitView
              fitViewOptions={{ maxZoom: 1 }}
              nodesDraggable={false}
              nodesConnectable={false}
            >
              <Background />
              <Controls showInteractive={false} />
            </ReactFlow>
          </div>
          <WorkflowLegend />
        </>
      ) : (
        <p className="text-sm text-muted">Run a query to see its workflow.</p>
      )}
    </section>
  );
}
