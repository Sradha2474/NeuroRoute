import { useEffect, useRef, useState } from "react";
import ChatMessage from "../components/chat/ChatMessage";
import ErrorState from "../components/common/ErrorState";
import LoadingState from "../components/common/LoadingState";
import WorkflowGraph from "../components/workflow/WorkflowGraph";
import { getExecution, listExecutions } from "../services/executionService";
import type { ExecutionResponse, ExecutionSummary } from "../types/execution";
import { errorMessage, formatCost, formatDuration, formatLabel } from "../utils/formatters";

export default function ExecutionHistory() {
  const [items, setItems] = useState<ExecutionSummary[] | null>(null);
  const [selected, setSelected] = useState<ExecutionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const latestRequest = useRef("");

  useEffect(() => {
    listExecutions()
      .then((list) => setItems(list.items))
      .catch((cause) => setError(errorMessage(cause)));
  }, []);

  function open(id: string) {
    latestRequest.current = id;
    setError(null);
    getExecution(id)
      .then((execution) => {
        if (latestRequest.current === id) setSelected(execution);
      })
      .catch((cause) => setError(errorMessage(cause)));
  }

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Execution History</h1>
      {error && <ErrorState message={error} />}
      {!items && !error && <LoadingState />}
      {items?.length === 0 && <p className="text-sm text-muted">No executions yet.</p>}
      {items && items.length > 0 && (
        <div className="panel overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-xs text-muted">
              <tr>
                {["Query", "Category", "Mode", "Verification", "Cost", "Latency"].map((h) => (
                  <th key={h} className="py-1 pr-3 font-normal">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.execution_id} className="border-t border-line">
                  <td className="max-w-64 truncate py-2 pr-3">
                    <button
                      type="button"
                      className="text-accent hover:underline"
                      onClick={() => open(item.execution_id)}
                    >
                      {item.query}
                    </button>
                    {item.execution_mode === "mock" && (
                      <span className="ml-2 text-xs text-warn">MOCK</span>
                    )}
                  </td>
                  <td className="pr-3">{formatLabel(item.task_category)}</td>
                  <td className="pr-3">{formatLabel(item.optimization_mode)}</td>
                  <td className="pr-3">{formatLabel(item.verification_status)}</td>
                  <td className="pr-3">{formatCost(item.cost_usd)}</td>
                  <td>{formatDuration(item.execution_time_ms)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {selected && (
        <>
          <ChatMessage execution={selected} />
          <WorkflowGraph graph={selected.workflow} />
        </>
      )}
    </div>
  );
}
