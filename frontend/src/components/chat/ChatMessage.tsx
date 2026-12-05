import {
  Check,
  CheckCircle2,
  ChevronDown,
  Copy,
  Download,
  ThumbsDown,
  ThumbsUp,
  XCircle,
} from "lucide-react";
import { useState } from "react";
import { submitFeedback } from "../../services/executionService";
import type { ExecutionResponse } from "../../types/execution";
import {
  errorMessage,
  formatCost,
  formatCount,
  formatDuration,
  formatLabel,
} from "../../utils/formatters";
import MetricCard from "../analytics/MetricCard";
import MarkdownText from "../common/MarkdownText";

/** Renders one execution. Model output is rendered safely as React Markdown nodes. */
export default function ChatMessage({ execution }: { execution: ExecutionResponse }) {
  const [feedbackState, setFeedbackState] = useState<"idle" | "saving" | "saved" | "error">("idle");
  const [feedbackError, setFeedbackError] = useState<string | null>(null);
  const [ratingGiven, setRatingGiven] = useState<number | null>(null);
  const [copied, setCopied] = useState(false);

  const hasFailuresOrCitations =
    execution.citations.length > 0 ||
    execution.verification.checks.some((c) => c.status !== "passed") ||
    execution.status === "failed";
  const [showDetails, setShowDetails] = useState(hasFailuresOrCitations);

  async function sendFeedback(rating: 1 | -1, knownCorrect: boolean) {
    setFeedbackState("saving");
    setFeedbackError(null);
    try {
      await submitFeedback(execution.execution_id, {
        rating,
        known_correct: knownCorrect,
        comment: null,
      });
      setRatingGiven(rating);
      setFeedbackState("saved");
    } catch (cause) {
      setFeedbackError(errorMessage(cause));
      setFeedbackState("error");
    }
  }

  function copyAnswer() {
    if (!execution.answer) return;
    navigator.clipboard?.writeText(execution.answer).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    });
  }

  function exportTrace() {
    const blob = new Blob([JSON.stringify(execution, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `neuroroute-${execution.execution_id.slice(0, 8)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const isFinished = execution.status !== "queued" && execution.status !== "running";

  return (
    <article className="panel space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line pb-3">
        <p className="text-sm font-medium text-ink">{execution.query}</p>
        <div className="flex flex-wrap items-center gap-1.5 text-xs">
          <span className="rounded-full border border-line bg-canvas px-2.5 py-0.5 text-muted">
            {formatLabel(execution.task_category)}
          </span>
          {execution.complexity_score !== null && (
            <span className="rounded-full border border-line bg-canvas px-2.5 py-0.5 font-mono text-muted">
              {(execution.complexity_score * 100).toFixed(0)}% complexity
            </span>
          )}
          {execution.tools_used.includes("response_cache") && (
            <span className="rounded-full border border-good/30 bg-good/10 px-2.5 py-0.5 text-good">
              Cache hit
            </span>
          )}
          {execution.escalation_count > 0 && (
            <span className="rounded-full border border-warn/30 bg-warn/10 px-2.5 py-0.5 text-warn">
              Escalated ×{execution.escalation_count}
            </span>
          )}
          {execution.execution_mode === "mock" && (
            <span className="rounded-full border border-warn/30 bg-warn/10 px-2.5 py-0.5 text-warn">
              Mock
            </span>
          )}
        </div>
      </div>

      {execution.answer ? (
        <MarkdownText text={execution.answer} />
      ) : (
        <p className="text-sm text-muted">
          {isFinished ? "No answer was produced." : "Running planned workflow…"}
        </p>
      )}

      <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
        <MetricCard label="Verification" value={formatLabel(execution.verification.status)} />
        <MetricCard label="Tokens" value={formatCount(execution.token_usage?.total_tokens)} />
        <MetricCard
          label={execution.cost_is_estimate ? "Est. cost" : "Cost"}
          value={formatCost(execution.cost_usd)}
        />
        <MetricCard label="Latency" value={formatDuration(execution.execution_time_ms)} />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-line pt-3">
        <button
          type="button"
          onClick={() => setShowDetails((v) => !v)}
          className="flex cursor-pointer items-center gap-1.5 text-xs font-medium text-muted transition-colors hover:text-ink"
        >
          <ChevronDown className={`size-3.5 transition-transform ${showDetails ? "rotate-180" : ""}`} />
          <span>
            Verification &amp; evidence ({execution.verification.checks.length} checks ·{" "}
            {execution.citations.length} citations)
          </span>
        </button>

        {isFinished && (
          <div className="flex items-center gap-2 text-xs">
            {execution.answer && (
              <button
                type="button"
                onClick={copyAnswer}
                className="flex cursor-pointer items-center gap-1.5 rounded-lg border border-line bg-canvas px-2.5 py-1 text-muted transition-colors hover:text-ink"
              >
                {copied ? <Check className="size-3 text-good" /> : <Copy className="size-3" />}
                {copied ? "Copied" : "Copy"}
              </button>
            )}
            <button
              type="button"
              onClick={exportTrace}
              className="flex cursor-pointer items-center gap-1.5 rounded-lg border border-line bg-canvas px-2.5 py-1 text-muted transition-colors hover:text-ink"
            >
              <Download className="size-3" /> Export JSON
            </button>
          </div>
        )}
      </div>

      {showDetails && (
        <div className="space-y-3 text-xs">
          {(execution.models_used.length > 0 || execution.tools_used.length > 0) && (
            <div className="flex flex-wrap gap-4 text-muted">
              {execution.models_used.length > 0 && (
                <span>
                  Models:{" "}
                  <strong className="font-mono font-medium text-ink">
                    {execution.models_used.join(", ")}
                  </strong>
                </span>
              )}
              {execution.tools_used.length > 0 && (
                <span>
                  Tools:{" "}
                  <strong className="font-mono font-medium text-ink">
                    {execution.tools_used.join(", ")}
                  </strong>
                </span>
              )}
              {execution.termination_reason && (
                <span>
                  Outcome:{" "}
                  <strong className="font-medium text-ink">
                    {formatLabel(execution.termination_reason)}
                  </strong>
                </span>
              )}
            </div>
          )}

          {execution.verification.checks.length > 0 && (
            <ul className="space-y-1.5">
              {execution.verification.checks.map((check) => (
                <li
                  key={check.name}
                  className="flex items-start gap-2 rounded-lg border border-line bg-canvas px-3 py-2"
                >
                  {check.status === "passed" ? (
                    <CheckCircle2 className="mt-0.5 size-3.5 shrink-0 text-good" />
                  ) : (
                    <XCircle className="mt-0.5 size-3.5 shrink-0 text-bad" />
                  )}
                  <div>
                    <span className="font-medium text-ink">{formatLabel(check.name)}: </span>
                    <span className="text-muted">{check.detail}</span>
                  </div>
                </li>
              ))}
            </ul>
          )}

          {execution.citations.length > 0 && (
            <ul className="space-y-1.5 text-muted">
              {execution.citations.map((c, i) => (
                <li key={`${c.source_id}-${i}`} className="rounded-lg border border-line bg-canvas p-2.5">
                  <span className="font-medium text-ink">
                    {c.filename}
                    {c.page !== null && `, p. ${c.page}`}
                  </span>
                  <p className="mt-1">{c.snippet}</p>
                </li>
              ))}
            </ul>
          )}

          {execution.warnings.length > 0 && (
            <ul className="space-y-1 text-warn">
              {execution.warnings.map((warning) => (
                <li key={warning}>{warning}</li>
              ))}
            </ul>
          )}
        </div>
      )}

      {isFinished && (
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-line pt-3 text-xs">
          <span className="text-muted">
            {feedbackState === "saved"
              ? `Feedback saved (${ratingGiven === 1 ? "Accurate" : "Incorrect"}).`
              : "Rate accuracy to improve future routing"}
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={feedbackState === "saving"}
              onClick={() => sendFeedback(1, true)}
              className={`flex cursor-pointer items-center gap-1.5 rounded-lg border px-2.5 py-1 transition-colors ${
                ratingGiven === 1
                  ? "border-good/50 bg-good/10 text-good"
                  : "border-line bg-canvas text-muted hover:text-ink"
              }`}
            >
              <ThumbsUp className="size-3.5" /> Accurate
            </button>
            <button
              type="button"
              disabled={feedbackState === "saving"}
              onClick={() => sendFeedback(-1, false)}
              className={`flex cursor-pointer items-center gap-1.5 rounded-lg border px-2.5 py-1 transition-colors ${
                ratingGiven === -1
                  ? "border-bad/50 bg-bad/10 text-bad"
                  : "border-line bg-canvas text-muted hover:text-ink"
              }`}
            >
              <ThumbsDown className="size-3.5" /> Incorrect
            </button>
          </div>
          {feedbackError && <span className="w-full text-bad">{feedbackError}</span>}
        </div>
      )}
    </article>
  );
}
