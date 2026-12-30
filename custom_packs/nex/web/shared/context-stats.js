// Read-only context usage formatting shared by nexAgent Prompt and Code UIs.
// Pure text helpers: no DOM, no interactive control, no model content.

function validCount(value) {
  return Number.isInteger(value) && value >= 0 ? value : null;
}

function validWindow(value) {
  return Number.isInteger(value) && value > 0 ? value : null;
}

export function contextStatsLine(stats) {
  if (!stats || typeof stats !== "object") return "";
  const context = stats.context && typeof stats.context === "object" ? stats.context : null;
  const window = validWindow(context?.window);
  const calls = Array.isArray(stats.calls) ? stats.calls : [];
  const last = calls.length ? calls[calls.length - 1] : null;
  let tokens = null;
  let source = "";
  if (last && typeof last === "object") {
    const provider = validCount(last.provider_prompt_tokens);
    const estimated = validCount(last.estimated_prompt_tokens);
    if (provider !== null) {
      tokens = provider;
      source = "provider";
    } else if (estimated !== null) {
      tokens = estimated;
      source = "estimated";
    }
  }
  if (tokens === null) {
    const provider = validCount(stats.prompt_tokens);
    const estimated = validCount(stats.estimated_prompt_tokens);
    if (provider !== null) {
      tokens = provider;
      source = "provider";
    } else if (estimated !== null) {
      tokens = estimated;
      source = "estimated";
    }
  }
  if (tokens === null || window === null) return "";
  const percent = Math.round((tokens / window) * 100);
  const prefix = source === "estimated" ? "≈ " : "";
  const suffix = source === "estimated" ? " (estimé)" : "";
  let line = `contexte : ${prefix}${tokens} / ${window} (${percent} %)${suffix}`;
  if (context?.source === "default") line += " · max par défaut";
  return line;
}
