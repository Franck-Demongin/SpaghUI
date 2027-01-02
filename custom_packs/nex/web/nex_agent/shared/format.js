// Shared formatting/status helpers for nexAgent ateliers (PRD-040).
// Label sets preserve the current per-atelier language (FR Prompt/Code, EN Chat).

export const FR_STATS_LABELS = {
  duration: "durée",
  io: "E/S",
  estimated: "estimé",
};

export const EN_STATS_LABELS = {
  duration: "duration",
  io: "I/O",
  estimated: "estimated",
};

export const FR_CODE_TURN_LABELS = {
  prefill: "Prefill…",
  compaction: "Compactage du contexte…",
  stopping: "Arrêt…",
  awaiting: "Confirmation requise.",
  thinking: "Réflexion…",
  tool: "Exécution d'outil…",
  toolNamed: name => `Outil : ${name}…`,
  generating: "Génération…",
  loadingLocal: "Chargement du modèle…",
  loadingRemote: "En attente de réponse…",
  startingServer: "Chargement du modèle…",
  loadingModel: "Chargement du modèle…",
  fallback: "En attente de réponse…",
};

export const FR_PROMPT_TURN_LABELS = {
  prefill: "Prefill…",
  compaction: "Compactage du contexte…",
  stopping: "Stopping…",
  awaiting: "Confirmation requise.",
  thinking: "Thinking…",
  tool: "Exécution d'outil…",
  toolNamed: name => `Outil : ${name}…`,
  generating: "Generating…",
  loadingLocal: "Loading model…",
  loadingRemote: "Waiting for response…",
  startingServer: "Loading model…",
  loadingModel: "Loading model…",
  fallback: "Waiting for response…",
};

export const EN_TURN_LABELS = {
  prefill: "Prefill…",
  compaction: "Compacting context…",
  stopping: "Stopping…",
  awaiting: "Confirmation required.",
  thinking: "Thinking…",
  tool: "Running tool…",
  toolNamed: name => `Tool: ${name}…`,
  generating: "Generating…",
  loadingLocal: "Loading model…",
  loadingRemote: "Waiting for response…",
  startingServer: "Starting server…",
  loadingModel: "Loading model…",
  fallback: "Waiting for response…",
};

export function esc(value) {
  return String(value ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;")
    .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

export function formatDuration(seconds) {
  if (!Number.isFinite(seconds) || seconds < 0) return "";
  const totalMs = Math.round(seconds * 1000);
  const ms = String(totalMs % 1000).padStart(3, "0");
  const totalS = Math.floor(totalMs / 1000);
  const s = totalS % 60;
  const m = Math.floor(totalS / 60) % 60;
  const h = Math.floor(totalS / 3600);
  if (h > 0) return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}.${ms}`;
  if (m > 0) return `${m}:${String(s).padStart(2, "0")}.${ms}`;
  return `${s}.${ms} s`;
}

export function statsLine(stats, labels = FR_STATS_LABELS) {
  if (!stats || typeof stats !== "object") return "";
  const parts = [];
  if (typeof labels.contextLine === "function") {
    const contextLine = labels.contextLine(stats);
    if (contextLine) parts.push(contextLine);
  }
  if (Number.isFinite(stats.duration_s)) parts.push(`${labels.duration} ${formatDuration(stats.duration_s)}`);
  const input = stats.prompt_tokens;
  const output = stats.completion_tokens;
  let tokens = `${labels.io} ${input === null || input === undefined ? "—" : input}/${output === null || output === undefined ? "—" : output} tokens`;
  if (stats.completion_estimated) tokens += ` (${labels.estimated})`;
  parts.push(tokens);
  const rate = Number.isFinite(stats.tokens_per_s) ? Number(stats.tokens_per_s).toFixed(1) : "—";
  parts.push(`${rate} tok/s`);
  return parts.join(" · ");
}

export function appendStats(container, stats, labels = FR_STATS_LABELS) {
  const line = statsLine(stats, labels);
  if (!line) return null;
  const div = document.createElement("div");
  div.className = "nxa-stats";
  div.textContent = line;
  container.appendChild(div);
  return div;
}

export function turnStatusText(turn, { localModel = false, labels = EN_TURN_LABELS } = {}) {
  if (!turn) return "";
  if (turn.compaction?.status === "running") return labels.compaction;
  if (turn.status === "stopping") return labels.stopping;
  if (turn.status === "awaiting_confirmation") return labels.awaiting;
  const phase = turn.phase || "loading";
  if (phase === "thinking") return labels.thinking;
  if (phase === "tool") {
    return turn.current_tool ? labels.toolNamed(turn.current_tool) : labels.tool;
  }
  if (phase === "generating") return labels.generating;
  if (phase === "prefill") return labels.prefill || "Prefill…";
  if (phase === "loading") {
    const stage = String(turn.load_stage || "");
    if (stage === "starting_server") return labels.startingServer;
    if (stage === "loading_model") return labels.loadingModel;
    return localModel ? labels.loadingLocal : labels.loadingRemote;
  }
  return labels.fallback;
}
