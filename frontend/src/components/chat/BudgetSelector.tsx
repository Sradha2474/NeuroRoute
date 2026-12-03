import type { OptimizationMode } from "../../types/workflow";
import { formatLabel } from "../../utils/formatters";

export interface BudgetSettings {
  optimization_mode: OptimizationMode;
  max_cost_usd: number | null;
  timeout_seconds: number | null;
  max_escalations: number | null;
}

const MODES: OptimizationMode[] = ["low_cost", "balanced", "high_accuracy"];

const LIMITS = [
  { key: "max_cost_usd", label: "Max cost (USD)", min: 0.001, max: 5, step: 0.001 },
  { key: "timeout_seconds", label: "Timeout (s)", min: 1, max: 300, step: 1 },
  { key: "max_escalations", label: "Max escalations", min: 0, max: 3, step: 1 },
] as const;

interface Props {
  value: BudgetSettings;
  onChange: (value: BudgetSettings) => void;
}

export default function BudgetSelector({ value, onChange }: Props) {
  return (
    <fieldset className="space-y-3">
      <legend className="mb-2 text-sm font-medium">Optimization mode</legend>
      <div className="flex flex-wrap gap-1">
        {MODES.map((mode) => (
          <button
            key={mode}
            type="button"
            aria-pressed={value.optimization_mode === mode}
            onClick={() => onChange({ ...value, optimization_mode: mode })}
            className={`rounded-md border px-3 py-1.5 text-sm ${
              value.optimization_mode === mode
                ? "border-accent bg-accent/15 text-ink"
                : "border-line text-muted"
            }`}
          >
            {formatLabel(mode)}
          </button>
        ))}
      </div>
      <div className="grid gap-2 sm:grid-cols-3">
        {LIMITS.map(({ key, label, ...range }) => (
          <label key={key} className="text-xs text-muted">
            {label}
            <input
              type="number"
              className="field mt-1"
              placeholder="Server default"
              {...range}
              value={value[key] ?? ""}
              onChange={(e) =>
                onChange({ ...value, [key]: e.target.value === "" ? null : Number(e.target.value) })
              }
            />
          </label>
        ))}
      </div>
    </fieldset>
  );
}
