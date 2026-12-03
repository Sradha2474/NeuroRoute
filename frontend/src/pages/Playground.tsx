import ChatInput from "../components/chat/ChatInput";
import ChatMessage from "../components/chat/ChatMessage";
import ErrorState from "../components/common/ErrorState";
import LoadingState from "../components/common/LoadingState";
import WorkflowGraph from "../components/workflow/WorkflowGraph";
import { useExecution } from "../hooks/useExecution";
import { useWorkflowStream } from "../hooks/useWorkflowStream";

export default function Playground() {
  const { execution, loading, error, run } = useExecution();
  const stream = useWorkflowStream(
    execution?.execution_id ?? null,
    execution?.workflow ?? null,
  );

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">AI Playground</h1>
      <ChatInput disabled={loading} onSubmit={run} />
      {loading && <LoadingState label="Running…" />}
      {error && <ErrorState message={error} />}
      {execution && <ChatMessage execution={execution} />}
      {stream.state === "error" && <ErrorState message="Workflow stream disconnected." />}
      <WorkflowGraph graph={stream.graph} />
    </div>
  );
}
