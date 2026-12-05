import { RefreshCw } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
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
  const [filterCategory, setFilterCategory] = useState<string>("all");
  const [search, setSearch] = useState<string>("");
  const [error, setError] = useState<string | null>(null);
  const latestRequest = useRef("");

  const load = useCallback(() => {
    setError(null);
    listExecutions()
      .then((list) => setItems(list.items))
      .catch((cause) => setError(errorMessage(cause)));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  function open(id: string) {
    latestRequest.current = id;
    setError(null);
    getExecution(id)
      .then((execution) => {
        if (latestRequest.current === id) setSelected(execution);
      })
      .catch((cause) => setError(errorMessage(cause)));
  }

  const filtered = (items ?? []).filter((item) => {
    if (filterCategory !== "all" && item.task_category !== filterCategory) return false;
    if (search.trim() && !item.query.toLowerCase().includes(search.toLowerCase())) return false;
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-ink">Execution History</h1>
          <p className="mt-1 text-sm text-muted">
            Inspect past routing decisions, verification outcomes, escalations, and cost telemetry.
          </p>
        </div>
        <button
          type="button"
          onClick={load}
          className="flex cursor-pointer items-center gap-2 rounded-lg border border-line bg-panel px-3.5 py-2 text-xs font-medium text-muted transition-colors hover:border-white/20 hover:text-ink"
        >
          <RefreshCw className="size-3.5" /> Refresh
        </button>
      </div>

      <div className="flex flex-wrap gap-3">
        <input
          type="search"
          className="field max-w-xs"
          placeholder="Search queries…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select
          className="field max-w-52"
          value={filterCategory}
          onChange={(e) => setFilterCategory(e.target.value)}
        >
          <option value="all">All categories</option>
          <option value="general_knowledge">General knowledge</option>
          <option value="math">Math</option>
          <option value="document_qa">Document QA</option>
          <option value="complex_reasoning">Complex reasoning</option>
          <option value="multimodal">Multimodal</option>
        </select>
      </div>

      {error && <ErrorState message={error} />}
      {!items && !error && <LoadingState />}
      {items && filtered.length === 0 && (
        <div className="panel text-sm text-muted">No matching executions logged yet.</div>
      )}
      {items && filtered.length > 0 && (
        <div className="panel overflow-x-auto p-0">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-line bg-canvas/60 text-xs text-muted">
              <tr>
                {["Query", "Category", "Mode", "Verification", "Escalations", "Cost", "Latency"].map(
                  (h) => (
                    <th key={h} className="px-4 py-3 font-medium">
                      {h}
                    </th>
                  ),
                )}
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {filtered.map((item) => (
                <tr key={item.execution_id} className="transition-colors hover:bg-raised/50">
                  <td className="max-w-72 truncate px-4 py-3">
                    <button
                      type="button"
                      className="cursor-pointer font-medium text-accent hover:underline"
                      onClick={() => open(item.execution_id)}
                    >
                      {item.query}
                    </button>
                    {item.execution_mode === "mock" && (
                      <span className="ml-2 rounded-full border border-warn/30 bg-warn/10 px-2 py-0.5 text-[10px] text-warn">
                        Mock
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-muted">{formatLabel(item.task_category)}</td>
                  <td className="px-4 py-3 text-muted">{formatLabel(item.optimization_mode)}</td>
                  <td className="px-4 py-3 text-muted">{formatLabel(item.verification_status)}</td>
                  <td className="px-4 py-3 font-mono tabular-nums text-muted">
                    {item.escalation_count}
                  </td>
                  <td className="px-4 py-3 font-mono tabular-nums text-ink">
                    {formatCost(item.cost_usd)}
                  </td>
                  <td className="px-4 py-3 font-mono tabular-nums text-ink">
                    {formatDuration(item.execution_time_ms)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {selected && (
        <div className="space-y-4">
          <ChatMessage execution={selected} />
          <WorkflowGraph graph={selected.workflow} />
        </div>
      )}
    </div>
  );
}
