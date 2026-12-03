/** Display helpers. Unknown values render as a dash, never as zero. */

const DASH = "—";

export function formatCost(usd: number | null): string {
  return usd === null ? DASH : `$${usd.toFixed(usd < 0.01 ? 5 : 3)}`;
}

export function formatDuration(ms: number | null): string {
  if (ms === null) return DASH;
  if (ms < 1) return "<1 ms";
  return ms < 1000 ? `${Math.round(ms)} ms` : `${(ms / 1000).toFixed(2)} s`;
}

export function formatCount(value: number | null | undefined): string {
  return value === null || value === undefined ? DASH : value.toLocaleString("en-US");
}

export function formatLabel(value: string): string {
  const text = value.replaceAll("_", " ").replace(/\bllm\b/, "LLM");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong.";
}
