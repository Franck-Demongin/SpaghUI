// Ordered display segments for nexAgent turns (PRD-021).
// Pure normalization helpers shared by the Prompt and Code ateliers.

const SEGMENT_TYPES = new Set(["reasoning", "content"]);

export function hasExplicitSegments(source) {
  return Array.isArray(source?.segments) && source.segments.some(item =>
    item && SEGMENT_TYPES.has(item.type) && String(item.text ?? "") !== "");
}

export function displaySegments(source, { fallbackContent = undefined } = {}) {
  const explicit = [];
  if (Array.isArray(source?.segments)) {
    for (const item of source.segments) {
      if (!item || !SEGMENT_TYPES.has(item.type)) continue;
      const text = String(item.text ?? "");
      if (!text) continue;
      explicit.push({ type: item.type, text });
    }
  }
  if (explicit.length) return explicit;
  const legacy = [];
  if (source?.reasoning) {
    legacy.push({ type: "reasoning", text: String(source.reasoning) });
  }
  const content = fallbackContent !== undefined
    ? String(fallbackContent ?? "")
    : String(source?.content ?? "");
  if (content !== "" || fallbackContent !== undefined) {
    legacy.push({ type: "content", text: content });
  }
  return legacy;
}

export function segmentThinkingKey(baseKey, index, explicit = true) {
  return explicit ? `${baseKey}:s${index}` : baseKey;
}

export function segmentsSignature(segments) {
  return (segments || []).map(segment => {
    const text = String(segment?.text || "");
    return `${segment?.type || ""}:${text.length}:${text.slice(-24)}`;
  }).join("|");
}

export function lastContentIndex(segments) {
  const list = segments || [];
  for (let index = list.length - 1; index >= 0; index -= 1) {
    if (list[index]?.type === "content") return index;
  }
  return -1;
}
