// Shared helpers for nexAgent manual compaction UI (/compact command + markers).

export function parseCompactCommand(text) {
  const trimmed = String(text ?? "").trim();
  const match = /^\/compact(?:\s+([\s\S]*))?$/i.exec(trimmed);
  if (!match) return null;
  return { instructions: String(match[1] || "").trim() };
}

export function compactionMarkerText(entry) {
  if (!entry || typeof entry !== "object") return "";
  const before = Number.isFinite(entry.tokens_before) ? entry.tokens_before : null;
  const after = Number.isFinite(entry.tokens_after_est) ? entry.tokens_after_est : null;
  const reduction = Number.isFinite(entry.reduction) ? entry.reduction : null;
  let text = "Contexte compacté";
  if (before !== null && after !== null) text += ` : ${before} → ${after} tokens`;
  if (reduction !== null) text += ` (≈ −${reduction} %)`;
  return text;
}
