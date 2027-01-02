// Shared message rendering primitives for nexAgent ateliers (PRD-040 T04).
// Thinking accordions, compaction markers and history signatures are identical
// across Prompt, Code and Chat; ateliers keep only their own DOM specifics.
import { createThinkingAccordion, updateThinkingAccordion } from "./thinking.js";
import { compactionMarkerText } from "./compaction.js";

export function appendThinkingAccordion(container, key, text, openThinking) {
  if (!text) return null;
  const details = createThinkingAccordion({
    key,
    text,
    open: openThinking.has(key),
    onToggle: (open) => {
      if (open) openThinking.add(key);
      else openThinking.delete(key);
    },
  });
  container.appendChild(details);
  if (details.open) updateThinkingAccordion(details, text);
  return details;
}

export function appendCompactionMarker(container, compaction) {
  const line = compactionMarkerText(compaction);
  if (!line) return null;
  const marker = document.createElement("div");
  marker.className = "nxa-compaction-marker";
  marker.dataset.compactionId = String(compaction?.id || "");
  marker.textContent = line;
  container.appendChild(marker);
  return marker;
}

export function messagesSignature(messages, {
  includeEntryId = false,
  includeAttachments = false,
} = {}) {
  return (Array.isArray(messages) ? messages : []).map(message => {
    const fields = [message?.role || ""];
    if (includeEntryId) fields.push(message?.entry_id || "");
    fields.push(
      String(message?.content || "").length,
      String(message?.reasoning || "").length,
      Array.isArray(message?.segments) ? message.segments.length : 0,
      message?.stats ? 1 : 0,
    );
    if (includeAttachments) {
      fields.push(Array.isArray(message?.attachments) ? message.attachments.length : 0);
    }
    return fields.join(":");
  });
}

export function compactionsSignature(compactions) {
  return (Array.isArray(compactions) ? compactions : []).map(compaction => [
    "cmp", compaction?.id || "", Number(compaction?.tokens_before || 0),
    Number(compaction?.tokens_after_est || 0), Number(compaction?.display_index || 0),
  ].join(":"));
}
