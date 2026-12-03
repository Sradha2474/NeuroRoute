import type { ExecutionResponse } from "../../types/execution";
import { formatCost, formatCount, formatDuration, formatLabel } from "../../utils/formatters";
import MetricCard from "../analytics/MetricCard";

/** Renders one execution. Model output is rendered as plain text, never as HTML. */
export default function ChatMessage({ execution }: { execution: ExecutionResponse }) {
  return (
    <article className="panel space-y-3">
      <p className="text-sm text-muted">{execution.query}</p>
      {execution.execution_mode === "mock" && (
        <span className="inline-block rounded border border-warn/40 px-2 py-0.5 text-xs text-warn">
          MOCK EXECUTION
        </span>
      )}
      <p className="whitespace-pre-wrap">{execution.answer ?? "No answer was produced."}</p>

      <div className="grid grid-cols-2 gap-2 lg:grid-cols-4">
        <MetricCard label="Verification" value={formatLabel(execution.verification.status)} />
        <MetricCard label="Tokens" value={formatCount(execution.token_usage?.total_tokens)} />
        <MetricCard
          label={execution.cost_is_estimate ? "Estimated cost" : "Cost"}
          value={formatCost(execution.cost_usd)}
        />
        <MetricCard label="Latency" value={formatDuration(execution.execution_time_ms)} />
      </div>

      <section className="text-sm">
        <h3 className="font-medium">Evidence and citations</h3>
        {execution.citations.length === 0 ? (
          <p className="text-muted">No citations.</p>
        ) : (
          <ul className="list-disc pl-5 text-muted">
            {execution.citations.map((c, i) => (
              <li key={`${c.source_id}-${i}`}>
                {c.filename}
                {c.page !== null && `, p. ${c.page}`}: {c.snippet}
              </li>
            ))}
          </ul>
        )}
      </section>

      {execution.warnings.length > 0 && (
        <ul className="space-y-1 text-xs text-warn">
          {execution.warnings.map((warning) => (
            <li key={warning}>{warning}</li>
          ))}
        </ul>
      )}
    </article>
  );
}
