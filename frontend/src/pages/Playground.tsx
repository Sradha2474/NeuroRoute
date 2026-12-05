import { useEffect, useRef, useState } from "react";
import ChatInput from "../components/chat/ChatInput";
import ChatMessage from "../components/chat/ChatMessage";
import ErrorState from "../components/common/ErrorState";
import LoadingState from "../components/common/LoadingState";
import Header from "../components/layout/Header";
import HeroSection from "../components/layout/HeroSection";
import WorkflowGraph from "../components/workflow/WorkflowGraph";
import { useExecution } from "../hooks/useExecution";
import { useWorkflowStream } from "../hooks/useWorkflowStream";
import { listModels } from "../services/executionService";
import type { ModelInfo } from "../types/models";
import { formatCost, formatLabel } from "../utils/formatters";

export default function Playground() {
  const { execution, loading, error, run, refresh } = useExecution();
  const stream = useWorkflowStream(
    execution?.execution_id ?? null,
    execution?.workflow ?? null,
    refresh,
  );
  const [models, setModels] = useState<ModelInfo[]>([]);
  const workspaceRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    listModels()
      .then((res) => setModels(res.items))
      .catch(() => setModels([]));
  }, []);

  function focusWorkspace() {
    workspaceRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    setTimeout(() => inputRef.current?.focus(), 250);
  }

  return (
    <div className="min-h-screen bg-canvas">
      <HeroSection onStartQuery={focusWorkspace} />
      <div className="border-t border-line">
        <Header showNav />
        <main className="mx-auto w-full max-w-7xl space-y-6 p-4 md:p-8">
          <div
            ref={workspaceRef}
            id="playground-workspace"
            className="flex flex-wrap items-end justify-between gap-2"
          >
            <div>
              <h1 className="text-2xl font-semibold tracking-tight text-ink">
                AI Playground
              </h1>
              <p className="mt-1 text-sm text-muted">
                Send a prompt to dynamically plan, execute, and verify an inference DAG.
              </p>
            </div>
          </div>

          <div className="grid items-start gap-6 lg:grid-cols-12">
            <div className="space-y-4 lg:col-span-5">
              <ChatInput disabled={loading} onSubmit={run} inputRef={inputRef} />

              {models.length > 0 && (
                <section className="panel space-y-3">
                  <div className="flex items-center justify-between">
                    <h2 className="text-xs font-medium text-muted">Registered models</h2>
                    <span className="text-xs text-muted">{models.length} active</span>
                  </div>
                  <div className="space-y-2">
                    {models.map((m) => (
                      <div
                        key={m.model_id}
                        className="flex items-center justify-between rounded-lg border border-line bg-canvas px-3 py-2 text-xs"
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
                        <span
                          className={`shrink-0 rounded-full border px-2 py-0.5 text-[11px] font-medium ${
                            m.is_mock
                              ? "border-warn/30 bg-warn/10 text-warn"
                              : m.available
                                ? "border-good/30 bg-good/10 text-good"
                                : "border-bad/30 bg-bad/10 text-bad"
                          }`}
                        >
                          {m.is_mock ? "Mock" : m.available ? "Ready" : "Offline"}
                        </span>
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
              {execution && <ChatMessage execution={execution} />}
              <WorkflowGraph graph={stream.graph} />
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
