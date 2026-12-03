import { describe, expect, it } from "vitest";
import { formatCost, formatDuration, formatLabel } from "./formatters";

describe("formatters", () => {
  it("shows unknown values as a dash rather than zero", () => {
    expect(formatCost(null)).toBe("—");
    expect(formatDuration(null)).toBe("—");
    expect(formatCost(0)).toBe("$0.00000");
  });

  it("humanizes enum values", () => {
    expect(formatLabel("high_accuracy")).toBe("High accuracy");
    expect(formatLabel("small_llm")).toBe("Small LLM");
  });
});
