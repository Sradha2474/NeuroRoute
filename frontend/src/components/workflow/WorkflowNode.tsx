import { Handle, Position, type Node, type NodeProps } from "@xyflow/react";
import type { WorkflowNode as WorkflowNodeData } from "../../types/workflow";
import { formatDuration, formatLabel } from "../../utils/formatters";
import { STATUS_STYLES } from "./WorkflowLegend";

export type FlowNode = Node<{ node: WorkflowNodeData }, "workflow">;

export default function WorkflowNode({ data: { node } }: NodeProps<FlowNode>) {
  const style = STATUS_STYLES[node.status];
  return (
    <div className={`w-48 rounded-md border bg-raised px-3 py-2 text-xs ${style.border}`}>
      <Handle type="target" position={Position.Left} />
      <div className="flex items-center gap-1.5 text-sm font-medium">
        <span className={`size-2 rounded-full ${style.dot}`} />
        {formatLabel(node.node_type)}
      </div>
      <div className="truncate text-muted">{node.component_id}</div>
      <div className="text-muted">
        {formatLabel(node.status)} · {formatDuration(node.duration_ms)}
      </div>
      {node.error && <div className="truncate text-bad">{node.error}</div>}
      <Handle type="source" position={Position.Right} />
    </div>
  );
}
