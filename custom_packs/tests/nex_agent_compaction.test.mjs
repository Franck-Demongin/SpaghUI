// PRD-024 T06: shared compaction command/marker helper tests.
import { compactionMarkerText, parseCompactCommand } from "../nex/web/nex_agent/shared/compaction.js";

function assertEqual(actual, expected, label) {
  if (actual !== expected) {
    throw new Error(`${label}: expected ${JSON.stringify(expected)}, got ${JSON.stringify(actual)}`);
  }
}
function assertOk(value, label) {
  if (!value) throw new Error(label);
}

assertEqual(JSON.stringify(parseCompactCommand("/compact")), JSON.stringify({ instructions: "" }), "bare command");
assertEqual(JSON.stringify(parseCompactCommand("  /COMPACT  focus files  ")), JSON.stringify({ instructions: "focus files" }), "with instructions");
assertEqual(JSON.stringify(parseCompactCommand("/compact\nligne 1\nligne 2")), JSON.stringify({ instructions: "ligne 1\nligne 2" }), "multiline instructions");
assertEqual(parseCompactCommand("/compactfoo"), null, "not the command");
assertEqual(parseCompactCommand("hello /compact"), null, "not at start");
assertEqual(parseCompactCommand(""), null, "empty");

assertEqual(compactionMarkerText({ tokens_before: 28000, tokens_after_est: 9000, reduction: 67.9 }),
  "Contexte compacté : 28000 → 9000 tokens (≈ −67.9 %)", "full marker");
assertEqual(compactionMarkerText({ tokens_before: 1000, tokens_after_est: 800 }),
  "Contexte compacté : 1000 → 800 tokens", "marker without reduction");
assertOk(compactionMarkerText({ tokens_before: 100 }), "partial marker");
assertEqual(compactionMarkerText(null), "", "null marker");

console.log("compaction helper tests OK");
