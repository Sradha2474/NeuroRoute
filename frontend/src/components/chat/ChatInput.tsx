import { SendHorizontal } from "lucide-react";
import { useState, type FormEvent } from "react";
import type { AttachmentRef, QueryRequest } from "../../types/execution";
import BudgetSelector, { type BudgetSettings } from "./BudgetSelector";
import FileUpload from "./FileUpload";

interface Props {
  disabled: boolean;
  onSubmit: (request: QueryRequest) => Promise<boolean>;
}

export default function ChatInput({ disabled, onSubmit }: Props) {
  const [query, setQuery] = useState("");
  const [attachments, setAttachments] = useState<AttachmentRef[]>([]);
  const [budget, setBudget] = useState<BudgetSettings>({
    optimization_mode: "balanced",
    max_cost_usd: null,
    timeout_seconds: null,
    max_escalations: null,
  });

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!query.trim()) return;
    // Keep the draft if the request fails.
    if (await onSubmit({ query, attachments, ...budget })) {
      setQuery("");
      setAttachments([]);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="panel space-y-3">
      <textarea
        className="field min-h-24 resize-y"
        aria-label="Query"
        placeholder="Ask a question…"
        maxLength={8000}
        value={query}
        onChange={(e) => setQuery(e.target.value)}
      />
      <FileUpload attachments={attachments} onChange={setAttachments} />
      <BudgetSelector value={budget} onChange={setBudget} />
      <button
        type="submit"
        disabled={disabled || !query.trim()}
        className="flex items-center gap-2 rounded-md bg-accent-strong px-4 py-2 text-sm font-medium disabled:opacity-40"
      >
        <SendHorizontal className="size-4" /> Run
      </button>
    </form>
  );
}
