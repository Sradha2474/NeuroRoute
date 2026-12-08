import { History, Power, Trash2, ZapOff } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import MetricCard from "../components/analytics/MetricCard";
import ChatInput from "../components/chat/ChatInput";
import ChatMessage from "../components/chat/ChatMessage";
import HistorySidebar from "../components/chat/HistorySidebar";
import ErrorState from "../components/common/ErrorState";
import LoadingState from "../components/common/LoadingState";
import Header from "../components/layout/Header";
import HeroSection from "../components/layout/HeroSection";
import WorkflowGraph from "../components/workflow/WorkflowGraph";
import { useExecution } from "../hooks/useExecution";
import { useWorkflowStream } from "../hooks/useWorkflowStream";
import {
  getExecutionStats,
  injectModelFaultOnce,
  listExecutions,
  listModels,
  listUploads,
  setModelAvailability,
  type ExecutionStats,
} from "../services/executionService";
import type {
  AttachmentRef,
  ExecutionResponse,
  ExecutionSummary,
  QueryRequest,
} from "../types/execution";
import type { ModelInfo } from "../types/models";
import { formatCost, formatDuration, formatLabel } from "../utils/formatters";

export default function Playground() {
  const { execution, loading, error, run, refresh, selectExecution, clearExecution } =
    useExecution();
  const [thread, setThread] = useState<ExecutionResponse[]>([]);
  const [useThreadContext, setUseThreadContext] = useState(true);
  const [recentFiles, setRecentFiles] = useState<AttachmentRef[]>([]);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [armedFaults, setArmedFaults] = useState<Record<string, boolean>>({});
  const [stats, setStats] = useState<ExecutionStats | null>(null);
  const [historyItems, setHistoryItems] = useState<ExecutionSummary[]>([]);
  const [historyTotal, setHistoryTotal] = useState(0);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileHistoryOpen, setMobileHistoryOpen] = useState(false);

  const workspaceRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const loadedExecIds = useRef<Set<string>>(new Set());

  const loadMeta = useCallback(() => {
    listModels()
      .then((res) => setModels(res.items))
      .catch(() => setModels([]));
    listUploads()
      .then((res) =>
        setRecentFiles(
          res.items.map((u) => ({ file_id: u.file_id, kind: u.kind, filename: u.filename })),
        ),
      )
      .catch(() => {});
    getExecutionStats()
      .then(setStats)
      .catch(() => setStats(null));
    listExecutions(60, 0)
      .then((res) => {
        setHistoryItems(res.items);
        setHistoryTotal(res.total);
      })
      .catch(() => {})
      .finally(() => setLoadingHistory(false));
  }, []);

  useEffect(() => {
    loadMeta();
  }, [loadMeta]);

  const handleCompleted = useCallback(
    async (executionId: string) => {
      await refresh(executionId);
      setArmedFaults({});
      loadMeta();
    },
    [refresh, loadMeta],
  );

  const stream = useWorkflowStream(
    execution?.execution_id ?? null,
    execution?.workflow ?? null,
    handleCompleted,
  );

  // Append completed executions into the visible session thread without duplicating IDs.
  useEffect(() => {
    if (!execution || execution.status === "queued" || execution.status === "running") return;
    setThread((prev) => {
      const exists = prev.some((item) => item.execution_id === execution.execution_id);
      return exists
        ? prev.map((item) => (item.execution_id === execution.execution_id ? execution : item))
        : [execution, ...prev];
    });
    if (!loadedExecIds.current.has(execution.execution_id)) {
      loadedExecIds.current.add(execution.execution_id);
      loadMeta();
    }
  }, [execution, loadMeta]);

  async function handleRun(req: QueryRequest): Promise<boolean> {
    let contextStr: string | null = null;
    if (useThreadContext && thread.length > 0) {
      const recent = [...thread].slice(0, 3).reverse();
      contextStr = recent
        .filter((t) => t.answer)
        .map((t) => `User: ${t.query}\nAssistant: ${t.answer}`)
        .join("\n\n")
        .slice(0, 3800);
    }
    return run({ ...req, conversation_context: contextStr });
  }

  async function handleSelectHistory(executionId: string) {
    loadedExecIds.current.add(executionId);
    const loaded = await selectExecution(executionId);
    if (loaded) {
      setThread([loaded]);
    }
  }

  function handleNewQuery() {
    clearExecution();
    setThread([]);
    setTimeout(() => inputRef.current?.focus(), 60);
  }

  async function toggleModel(model: ModelInfo) {
    await setModelAvailability(model.model_id, !model.available);
    loadMeta();
  }

  async function armFault(modelId: string) {
    await injectModelFaultOnce(modelId);
    setArmedFaults((prev) => ({ ...prev, [modelId]: true }));
  }

  function focusWorkspace() {
    workspaceRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    setTimeout(() => inputRef.current?.focus(), 250);
  }

  const displayed = execution ?? thread[0] ?? null;

  return (
    <div className="min-h-screen bg-canvas">
      <HeroSection onStartQuery={focusWorkspace} />
      <div className="border-t border-line">
        <Header showNav />
        <div className="flex min-h-[calc(100vh-57px)]">
          <HistorySidebar
            items={historyItems}
            total={historyTotal}
            activeId={displayed?.execution_id ?? null}
            collapsed={sidebarCollapsed}
            mobileOpen={mobileHistoryOpen}
            loadingHistory={loadingHistory}
            onToggleCollapse={() => setSidebarCollapsed((c) => !c)}
            onCloseMobile={() => setMobileHistoryOpen(false)}
            onNewQuery={handleNewQuery}
            onSelect={handleSelectHistory}
          />
          <main className="mx-auto w-full min-w-0 max-w-7xl flex-1 space-y-6 p-4 md:p-8">
            <div
              ref={workspaceRef}
              id="playground-workspace"
              className="flex flex-wrap items-end justify-between gap-4"
            >
              <div className="flex items-start gap-3">
                <button
                  type="button"
                  onClick={() => setMobileHistoryOpen(true)}
                  aria-label="Open search history"
                  className="mt-1 flex size-8 cursor-pointer items-center justify-center rounded-lg border border-line bg-panel text-muted hover:text-ink lg:hidden"
                >
                  <History className="size-4" />
                </button>
                <div>
                  <h1 className="text-2xl font-semibold tracking-tight text-ink">AI Playground</h1>
                  <p className="mt-1 text-sm text-muted">
                    Send a prompt to dynamically plan, execute, verify, and cache an inference DAG.
                  </p>
                </div>
              </div>
              {thread.length > 0 && (
                <button
                  type="button"
                  onClick={handleNewQuery}
                  className="flex cursor-pointer items-center gap-1.5 rounded-lg border border-line bg-panel px-3 py-1.5 text-xs text-muted hover:text-ink"
                >
                  <Trash2 className="size-3.5" /> Clear thread ({thread.length})
                </button>
              )}
            </div>

          {stats && stats.total_executions > 0 && (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <MetricCard label="Total runs" value={String(stats.total_executions)} />
              <MetricCard
                label="Verified passed"
                value={`${stats.verified_passed}/${stats.total_executions}`}
              />
              <MetricCard
                label="Est. savings vs Large"
                value={formatCost(stats.estimated_savings_usd)}
              />
              <MetricCard label="Avg latency" value={formatDuration(stats.mean_latency_ms)} />
            </div>
          )}

          <div className="grid items-start gap-6 lg:grid-cols-12">
            <div className="space-y-4 lg:col-span-5">
              <ChatInput
                disabled={loading}
                onSubmit={handleRun}
                inputRef={inputRef}
                recentFiles={recentFiles}
                onUploaded={(ref) =>
                  setRecentFiles((prev) =>
                    [ref, ...prev.filter((p) => p.file_id !== ref.file_id)].slice(0, 5),
                  )
                }
                hasThread={thread.length > 0}
                useThreadContext={useThreadContext}
                onToggleThreadContext={setUseThreadContext}
              />

              {models.length > 0 && (
                <section className="panel space-y-3">
                  <div className="flex items-center justify-between">
                    <h2 className="text-xs font-medium text-muted">
                      Registered models &amp; fault testing
                    </h2>
                    <span className="text-xs text-muted">{models.length} configured</span>
                  </div>
                  <div className="space-y-2">
                    {models.map((m) => (
                      <div
                        key={m.model_id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-line bg-canvas px-3 py-2 text-xs"
                      >
                        <div className="min-w-0">
                          <div className="truncate font-mono font-medium text-ink">
                            {m.model_id}
                          </div>
                          <div className="text-muted">
                            {formatLabel(m.tier)} · {m.provider}
                            {m.input_cost_per_1k_usd !== null &&
                              ` · ${formatCost(m.input_cost_per_1k_usd)}/1K`}
                          </div>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            title="Trigger a 1-time mid-flight failure on next call to test auto-escalation"
                            disabled={!m.available || armedFaults[m.model_id]}
                            onClick={() => armFault(m.model_id)}
                            className={`flex cursor-pointer items-center gap-1 rounded-md border px-2 py-1 text-[11px] transition-colors disabled:opacity-50 ${
                              armedFaults[m.model_id]
                                ? "border-warn/40 bg-warn/10 text-warn"
                                : "border-line text-muted hover:text-ink"
                            }`}
                          >
                            <ZapOff className="size-3" />
                            {armedFaults[m.model_id] ? "Armed" : "Fault next"}
                          </button>
                          <button
                            type="button"
                            onClick={() => toggleModel(m)}
                            className={`flex cursor-pointer items-center gap-1 rounded-md border px-2 py-1 text-[11px] font-medium transition-colors ${
                              m.available
                                ? "border-good/30 bg-good/10 text-good hover:border-bad/40 hover:text-bad"
                                : "border-bad/40 bg-bad/10 text-bad hover:border-good/40 hover:text-good"
                            }`}
                          >
                            <Power className="size-3" />
                            {m.is_mock ? "Mock" : m.available ? "Ready" : "Offline"}
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </section>
              )}
            </div>

            <div id="workflow-graph" className="space-y-4 lg:col-span-7">
              {loading && <LoadingState label="Planning and executing workflow…" />}
              {error && <ErrorState message={error} />}
              {stream.state === "error" && <ErrorState message="Workflow stream disconnected." />}
              {displayed && <ChatMessage execution={displayed} />}
              <WorkflowGraph graph={stream.graph ?? displayed?.workflow ?? null} />
              {thread.length > 1 && (
                <section className="space-y-3">
                  <h2 className="text-xs font-medium text-muted">
                    Earlier in this thread ({thread.length - 1})
                  </h2>
                  {thread.slice(1).map((item) => (
                    <ChatMessage key={item.execution_id} execution={item} />
                  ))}
                </section>
              )}
            </div>
          </div>
        </main>
        </div>
      </div>
    </div>
  );
}
