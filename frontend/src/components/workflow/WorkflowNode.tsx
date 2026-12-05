import { Handle, Position, type Node, type NodeProps } from "@xyflow/react";
import type { WorkflowNode as WorkflowNodeData } from "../../types/workflow";
import { formatCost, formatDuration, formatLabel } from "../../utils/formatters";
import { STATUS_STYLES } from "./WorkflowLegend";

export type FlowNode = Node<{ node: WorkflowNodeData }, "workflow">;

export default function WorkflowNode({ data: { node } }: NodeProps<FlowNode>) {
  const style = STATUS_STYLES[node.status];
  return (
    <div
      className={`w-52 rounded-xl border bg-raised px-3.5 py-2.5 text-xs shadow-sm transition-colors ${style.border}`}
    >
      <Handle type="target" position={Position.Left} className="!bg-accent" />
      <div className="flex items-center justify-between gap-2">
        <span className="flex items-center gap-1.5 font-medium text-ink">
          <span className={`size-2 rounded-full ${style.dot}`} />
          {formatLabel(node.node_type)}
        </span>
        <span className="font-mono text-[11px] text-muted">{formatDuration(node.duration_ms)}</span>
      </div>
      <div className="mt-1 truncate font-mono text-[11px] text-accent">{node.component_id}</div>
      {(node.token_usage || node.cost_usd !== null) && (
        <div className="mt-1 font-mono text-[11px] text-muted">
          {node.token_usage ? `${node.token_usage.total_tokens} tok` : ""}
          {node.token_usage && node.cost_usd !== null ? " · " : ""}
          {node.cost_usd !== null ? formatCost(node.cost_usd) : ""}
        </div>
      )}
      {node.error && <div className="mt-1 truncate text-[11px] text-bad">{node.error}</div>}
      <Handle type="source" position={Position.Right} className="!bg-accent" />
    </div>
  );
}
