import { describe, expect, it } from "vitest";
import type { ExecutionSummary } from "../types/execution";
import { filterHistoryItems, groupHistoryByTime } from "./historyGrouping";

function makeItem(id: string, query: string, createdAt: string, category: ExecutionSummary["task_category"] = "math"): ExecutionSummary {
  return {
    execution_id: id,
    execution_mode: "live",
    status: "completed",
    query,
    task_category: category,
    optimization_mode: "balanced",
    verification_status: "passed",
    cost_usd: 0.0001,
    execution_time_ms: 250,
    escalation_count: 0,
    created_at: createdAt,
  };
}

describe("historyGrouping", () => {
  it("groups history items into relative time sections", () => {
    const now = new Date(2026, 11, 6, 15, 0, 0);
    const items = [
      makeItem("1", "What is 2+2?", new Date(2026, 11, 6, 10, 0, 0).toISOString()),
      makeItem("2", "Yesterday run", new Date(2026, 11, 5, 18, 0, 0).toISOString()),
      makeItem("3", "Earlier this week", new Date(2026, 11, 2, 12, 0, 0).toISOString()),
      makeItem("4", "Last month", new Date(2026, 10, 10, 12, 0, 0).toISOString()),
    ];

    const groups = groupHistoryByTime(items, now);
    expect(groups.map((g) => g.label)).toEqual(["Today", "Yesterday", "Previous 7 Days", "Older"]);
    expect(groups[0].items.map((i) => i.execution_id)).toEqual(["1"]);
  });

  it("filters history items by query text or task category", () => {
    const items = [
      makeItem("1", "What is 17 * 24?", "2026-12-06T10:00:00Z", "math"),
      makeItem("2", "Compare monolith vs microservices", "2026-12-06T09:00:00Z", "complex_reasoning"),
    ];

    expect(filterHistoryItems(items, "monolith").map((i) => i.execution_id)).toEqual(["2"]);
    expect(filterHistoryItems(items, "math").map((i) => i.execution_id)).toEqual(["1"]);
    expect(filterHistoryItems(items, "   ")).toHaveLength(2);
  });
});
