import { ChevronDown } from "lucide-react";
import { useState } from "react";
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
  const [open, setOpen] = useState(false);
  const hasCustomLimits =
    value.max_cost_usd !== null ||
    value.timeout_seconds !== null ||
    value.max_escalations !== null;

  return (
    <fieldset className="space-y-3">
      <div className="flex items-center justify-between">
        <legend className="text-xs font-medium text-muted">Optimization mode</legend>
        <button
          type="button"
          onClick={() => setOpen((prev) => !prev)}
          className="flex cursor-pointer items-center gap-1 text-xs text-muted transition-colors hover:text-ink"
        >
          <span>{hasCustomLimits ? "Custom limits active" : "Budget limits"}</span>
          <ChevronDown className={`size-3.5 transition-transform ${open ? "rotate-180" : ""}`} />
        </button>
      </div>

      <div className="grid grid-cols-3 gap-1 rounded-lg border border-line bg-canvas p-1">
        {MODES.map((mode) => {
          const active = value.optimization_mode === mode;
          return (
            <button
              key={mode}
              type="button"
              aria-pressed={active}
              onClick={() => onChange({ ...value, optimization_mode: mode })}
              className={`cursor-pointer rounded-md px-3 py-1.5 text-xs font-medium transition-all ${
                active
                  ? "bg-raised text-ink shadow-sm ring-1 ring-accent/40"
                  : "text-muted hover:text-ink"
              }`}
            >
              {formatLabel(mode)}
            </button>
          );
        })}
      </div>

      {open && (
        <div className="grid gap-2.5 rounded-lg border border-line bg-canvas/60 p-3 sm:grid-cols-3">
          {LIMITS.map(({ key, label, ...range }) => (
            <label key={key} className="text-xs text-muted">
              {label}
              <input
                type="number"
                className="field mt-1 py-1.5 font-mono text-xs"
                placeholder="Default"
                {...range}
                value={value[key] ?? ""}
                onChange={(e) =>
                  onChange({
                    ...value,
                    [key]: e.target.value === "" ? null : Number(e.target.value),
                  })
                }
              />
            </label>
          ))}
        </div>
      )}
    </fieldset>
  );
}
