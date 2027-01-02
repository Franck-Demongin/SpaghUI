// Active atelier normalization shared by the nexAgent UI (PRD-029).
// The backend exposes the ordered atelier list in the providers payload; the
// bootstrap list only covers the window before that payload is loaded.

export const BOOTSTRAP_ATELIER_IDS = ["chat", "prompt", "code"];

export function atelierIds(providers) {
  const items = Array.isArray(providers?.ateliers) ? providers.ateliers : [];
  const ids = items
    .map(item => (typeof item === "string" ? item : item?.id))
    .map(value => String(value ?? "").trim())
    .filter(Boolean);
  return ids.length ? [...new Set(ids)] : [...BOOTSTRAP_ATELIER_IDS];
}

export function normalizeActiveAtelier(providers, value) {
  const ids = atelierIds(providers);
  const candidate = String(value ?? "").trim();
  if (ids.includes(candidate)) return candidate;
  return ids.includes("prompt") ? "prompt" : (ids[0] || "prompt");
}
