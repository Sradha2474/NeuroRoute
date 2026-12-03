/** Mirrors backend/app/schemas/model.py. */

export type ModelTier = "small" | "large" | "vision";

export interface ModelInfo {
  model_id: string;
  provider: string;
  tier: ModelTier;
  capabilities: string[];
  input_cost_per_1k_usd: number | null;
  output_cost_per_1k_usd: number | null;
  available: boolean;
  is_mock: boolean;
}

export interface ModelList {
  items: ModelInfo[];
}
