// PRD-023 T04: shared read-only context stats formatter tests.
import { contextStatsLine } from "../nex/web/nex_agent/shared/context-stats.js";

function assertEqual(actual, expected, label) {
  if (actual !== expected) {
    throw new Error(`${label}: expected ${JSON.stringify(expected)}, got ${JSON.stringify(actual)}`);
  }
}

const context = { window: 32768, source: "probe", architecture_context: 131072, provider_context: 32768 };

// Provider usage wins over estimation; last call of the turn is shown.
assertEqual(contextStatsLine({
  context,
  prompt_tokens: 999,
  estimated_prompt_tokens: 1000,
  calls: [
    { provider_prompt_tokens: 100, estimated_prompt_tokens: 120 },
    { provider_prompt_tokens: 812, estimated_prompt_tokens: 900 },
  ],
}), "contexte : 812 / 32768 (2 %)", "provider last call");

// Fallback to estimation with explicit marker.
assertEqual(contextStatsLine({
  context,
  calls: [{ provider_prompt_tokens: null, estimated_prompt_tokens: 8240 }],
}), "contexte : ≈ 8240 / 32768 (25 %) (estimé)", "estimated fallback");

// Legacy stats without calls still format from top-level fields.
assertEqual(contextStatsLine({
  context: { window: 32768, source: "default" },
  prompt_tokens: null,
  estimated_prompt_tokens: 16384,
}), "contexte : ≈ 16384 / 32768 (50 %) (estimé) · max par défaut", "default window marker");

// Missing window or tokens yields no line (no invented capacity).
assertEqual(contextStatsLine({ context: null, prompt_tokens: 10 }), "", "no window");
assertEqual(contextStatsLine({ context, prompt_tokens: null, calls: [] }), "", "no tokens");
assertEqual(contextStatsLine(null), "", "null stats");

console.log("context stats helper tests OK");
