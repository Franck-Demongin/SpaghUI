// Collapsible chain-of-thought accordion shared by the Prompt and Code ateliers.
// The body is plain text rendered through textContent (never innerHTML).

function resolveDocument(doc) {
  if (doc) return doc;
  if (typeof document !== "undefined") return document;
  return null;
}

function thinkingBody(details) {
  if (!details) return null;
  if (typeof details.querySelector === "function") {
    const found = details.querySelector(".nxa-cot-body");
    if (found) return found;
  }
  return (details.children || [])[1] || null;
}

export function createThinkingAccordion({
  key = "",
  text = "",
  open = false,
  onToggle = null,
  document: doc = null,
} = {}) {
  const d = resolveDocument(doc);
  if (!d) throw new Error("thinking: document is required");
  const details = d.createElement("details");
  details.className = "nxa-cot";
  if (key) details.dataset.thinkingKey = String(key);
  const summary = d.createElement("summary");
  summary.className = "nxa-cot-summary";
  summary.textContent = "Thinking";
  summary.title = "Afficher/masquer le raisonnement";
  const body = d.createElement("div");
  body.className = "nxa-cot-body";
  body.textContent = String(text ?? "");
  details.append(summary, body);
  details.open = Boolean(open);
  if (typeof details.addEventListener === "function" && typeof onToggle === "function") {
    details.addEventListener("toggle", () => onToggle(Boolean(details.open), details));
    if (typeof summary.addEventListener === "function") {
      // Record the intended state synchronously on activation so an in-flight
      // live re-render cannot race the asynchronous toggle event.
      summary.addEventListener("click", () => onToggle(!details.open, details));
    }
  }
  return details;
}

export function updateThinkingAccordion(details, text) {
  const body = thinkingBody(details);
  if (!body) return;
  const next = String(text ?? "");
  if (body.textContent !== next) body.textContent = next;
  if (details.open && typeof body.scrollHeight === "number") {
    body.scrollTop = body.scrollHeight;
  }
}
