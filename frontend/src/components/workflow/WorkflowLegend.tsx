import type { NodeStatus } from "../../types/workflow";
import { formatLabel } from "../../utils/formatters";

export const STATUS_STYLES: Record<NodeStatus, { border: string; dot: string }> = {
  pending: { border: "border-line", dot: "bg-muted" },
  running: { border: "border-accent", dot: "bg-accent animate-pulse" },
  completed: { border: "border-good/50", dot: "bg-good" },
  failed: { border: "border-bad/70", dot: "bg-bad" },
  skipped: { border: "border-line border-dashed", dot: "bg-zinc-600" },
  escalated: { border: "border-warn/60", dot: "bg-warn" },
};

export default function WorkflowLegend() {
  return (
    <ul className="flex flex-wrap gap-3 text-xs text-muted">
      {(Object.keys(STATUS_STYLES) as NodeStatus[]).map((status) => (
        <li key={status} className="flex items-center gap-1.5">
          <span className={`size-2 rounded-full ${STATUS_STYLES[status].dot}`} />
          {formatLabel(status)}
        </li>
      ))}
    </ul>
  );
}
