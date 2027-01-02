// Shared chat-zone flow status (PRD-050): neutral lifecycle indicator used by
// atelier templates. Displays only flow phases (never success/error alerts).

export const FLOW_PHASES = [
  "idle", "loading", "prefill", "thinking", "tool", "generating",
  "compacting", "stopping", "awaiting", "reconnecting", "done", "stopped",
];

export function createFlowStatus(host) {
  const root = host || null;
  if (!root) return { set: () => {}, clear: () => {}, element: null };
  root.classList.add("nxa-flow-status");
  root.setAttribute("role", "status");
  root.setAttribute("aria-live", "polite");
  root.removeAttribute("aria-busy");
  delete root.dataset.phase;
  let current = { label: "", phase: "idle", detail: "", busy: false };
  function render() {
    const label = String(current.label || "");
    const detail = String(current.detail || "");
    const text = [label, detail].filter(Boolean).join(" · ");
    if (root.textContent !== text) root.textContent = text;
    root.dataset.phase = String(current.phase || "idle");
    root.classList.toggle("busy", Boolean(current.busy));
    root.toggleAttribute("aria-busy", Boolean(current.busy));
  }
  function set(next = {}) {
    current = {
      label: String(next.label ?? ""),
      phase: String(next.phase || "idle"),
      detail: String(next.detail ?? ""),
      busy: Boolean(next.busy),
    };
    render();
  }
  function clear() {
    set({ label: "", phase: "idle", detail: "", busy: false });
  }
  render();
  return { set, clear, element: root, state: () => ({ ...current }) };
}
