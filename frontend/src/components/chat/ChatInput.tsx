import { SendHorizontal } from "lucide-react";
import { useState, type FormEvent, type KeyboardEvent, type RefObject } from "react";
import type { AttachmentRef, QueryRequest } from "../../types/execution";
import BudgetSelector, { type BudgetSettings } from "./BudgetSelector";
import FileUpload from "./FileUpload";

interface Props {
  disabled: boolean;
  onSubmit: (request: QueryRequest) => Promise<boolean>;
  inputRef?: RefObject<HTMLTextAreaElement | null>;
  recentFiles?: AttachmentRef[];
  onUploaded?: (attachment: AttachmentRef) => void;
  hasThread?: boolean;
  useThreadContext?: boolean;
  onToggleThreadContext?: (enabled: boolean) => void;
}

const SAMPLE_PROMPTS = [
  { label: "17 × 24 + 9", text: "What is 17 * 24 + 9?" },
  {
    label: "Compound interest",
    text: "What is the compound amount on 10000 at 5% per year for 3 years, compounded annually?",
  },
  {
    label: "Syllogism logic",
    text: "All bloops are razzies and all razzies are lazzies. Are all bloops necessarily lazzies? Answer yes or no.",
  },
  { label: "Capital of India", text: "What is the capital of India?" },
];

export default function ChatInput({
  disabled,
  onSubmit,
  inputRef,
  recentFiles = [],
  onUploaded,
  hasThread = false,
  useThreadContext = false,
  onToggleThreadContext,
}: Props) {
  const [query, setQuery] = useState("");
  const [attachments, setAttachments] = useState<AttachmentRef[]>([]);
  const [budget, setBudget] = useState<BudgetSettings>({
    optimization_mode: "balanced",
    max_cost_usd: null,
    timeout_seconds: null,
    max_escalations: null,
  });

  async function submit() {
    if (disabled || !query.trim()) return;
    if (await onSubmit({ query, attachments, ...budget })) {
      setQuery("");
      setAttachments([]);
    }
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    await submit();
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
      event.preventDefault();
      void submit();
    }
  }

  return (
    <form onSubmit={handleSubmit} className="panel space-y-4">
      <div className="space-y-1.5">
        <span className="text-xs font-medium text-muted">Try a sample prompt</span>
        <div className="flex flex-wrap gap-1.5">
          {SAMPLE_PROMPTS.map((sample) => (
            <button
              key={sample.label}
              type="button"
              disabled={disabled}
              onClick={() => {
                setQuery(sample.text);
                inputRef?.current?.focus();
              }}
              className="cursor-pointer rounded-full border border-line bg-canvas px-3 py-1 text-xs text-muted transition-colors hover:border-accent/50 hover:text-ink disabled:opacity-40"
            >
              {sample.label}
            </button>
          ))}
        </div>
      </div>

      <textarea
        id="query-textarea"
        ref={inputRef}
        className="field min-h-28 resize-y text-sm leading-relaxed"
        aria-label="Query"
        placeholder="Ask anything, test math expressions, or attach a PDF / image…"
        maxLength={8000}
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        onKeyDown={handleKeyDown}
      />

      <FileUpload
        attachments={attachments}
        recentFiles={recentFiles}
        onChange={setAttachments}
        onUploaded={onUploaded}
      />
      <BudgetSelector value={budget} onChange={setBudget} />

      {hasThread && onToggleThreadContext && (
        <label className="flex cursor-pointer items-center justify-between rounded-lg border border-line bg-canvas px-3 py-2 text-xs">
          <span className="text-muted">Include previous thread turns as follow-up context</span>
          <input
            type="checkbox"
            className="accent-sky-400"
            checked={useThreadContext}
            onChange={(e) => onToggleThreadContext(e.target.checked)}
          />
        </label>
      )}

      <div className="flex items-center justify-between border-t border-line pt-4">
        <span className="text-xs text-muted">Press Ctrl + Enter to run</span>
        <button
          type="submit"
          disabled={disabled || !query.trim()}
          className="flex cursor-pointer items-center gap-2 rounded-lg bg-accent px-4 py-2 text-sm font-medium text-black transition-colors hover:bg-sky-300 disabled:opacity-40"
        >
          <SendHorizontal className="size-4" /> Run Query
        </button>
      </div>
    </form>
  );
}
