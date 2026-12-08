import type { ExecutionSummary } from "../types/execution";
import { formatLabel } from "./formatters";

export interface HistoryGroup {
  label: "Today" | "Yesterday" | "Previous 7 Days" | "Older";
  items: ExecutionSummary[];
}

const BUCKET_ORDER: HistoryGroup["label"][] = ["Today", "Yesterday", "Previous 7 Days", "Older"];

/** Filters execution history rows by query text or task category label. */
export function filterHistoryItems(items: ExecutionSummary[], search: string): ExecutionSummary[] {
  const q = search.trim().toLowerCase();
  if (!q) return items;
  return items.filter(
    (item) =>
      item.query.toLowerCase().includes(q) ||
      formatLabel(item.task_category).toLowerCase().includes(q),
  );
}

/** Groups execution summaries into Gemini-style relative date sections. */
export function groupHistoryByTime(items: ExecutionSummary[], now: Date = new Date()): HistoryGroup[] {
  const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  const oneDayMs = 86_400_000;
  const startOfYesterday = startOfToday - oneDayMs;
  const startOfWeek = startOfToday - 7 * oneDayMs;

  const buckets = new Map<HistoryGroup["label"], ExecutionSummary[]>();
  for (const label of BUCKET_ORDER) buckets.set(label, []);

  for (const item of items) {
    const ts = Date.parse(item.created_at);
    let label: HistoryGroup["label"] = "Older";
    if (!Number.isNaN(ts)) {
      if (ts >= startOfToday) label = "Today";
      else if (ts >= startOfYesterday) label = "Yesterday";
      else if (ts >= startOfWeek) label = "Previous 7 Days";
    }
    buckets.get(label)!.push(item);
  }

  return BUCKET_ORDER.map((label) => ({ label, items: buckets.get(label)! })).filter(
    (group) => group.items.length > 0,
  );
}
