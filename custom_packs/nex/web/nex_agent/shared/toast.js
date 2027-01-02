// Shared nexAgent toast stack component (PRD-050): configurable placement,
// levels, timed lifetime, manual close, newest-at-anchor stacking and smooth
// enter/exit/reflow animations. Kept independent from Chat/ateliers.

export const TOAST_POSITIONS = [
  "top-right", "top-left", "bottom-right", "bottom-left",
  "top-center", "bottom-center",
];

const LEVEL_GLYPHS = {
  info: "i",
  success: "✓",
  warning: "!",
  alert: "×",
};

function prefersReducedMotion(windowRef) {
  try {
    return Boolean(windowRef?.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches);
  } catch {
    return false;
  }
}

export function createToastStack({
  document: documentRef = globalThis.document,
  container = documentRef?.body || null,
  position = "top-right",
  reducedMotion = null,
  onDismiss = null,
} = {}) {
  if (!documentRef?.createElement || !container) {
    return {
      root: null,
      position,
      add: () => null,
      remove: () => false,
      clear: () => {},
      destroy: () => {},
      elements: () => new Map(),
      _timers: () => new Map(),
    };
  }
  const chosenPosition = TOAST_POSITIONS.includes(position) ? position : "top-right";
  const anchoredTop = chosenPosition.startsWith("top");
  const root = documentRef.createElement("div");
  root.className = `nxa-toast-stack nxa-toast-stack-${chosenPosition}`
    + (container === documentRef.body ? " nxa-toast-stack-fixed" : "");
  root.dataset.position = chosenPosition;
  root.setAttribute("aria-label", "Notifications");
  container.appendChild(root);

  const elements = new Map();
  const timers = new Map();
  const removeTimers = new Map();
  let destroyed = false;

  function reduceMotion() {
    if (typeof reducedMotion === "boolean") return reducedMotion;
    return prefersReducedMotion(globalThis.window);
  }

  function cancelTimer(id) {
    const timer = timers.get(id);
    if (timer !== undefined) {
      globalThis.clearTimeout?.(timer);
      timers.delete(id);
    }
  }

  function cancelRemoveTimer(id) {
    const timer = removeTimers.get(id);
    if (timer !== undefined) {
      globalThis.clearTimeout?.(timer);
      removeTimers.delete(id);
    }
  }

  function rectMap() {
    const map = new Map();
    for (const [id, element] of elements) {
      if (!element.isConnected) continue;
      map.set(id, element.getBoundingClientRect());
    }
    return map;
  }

  function animateReflow(before) {
    if (reduceMotion()) return;
    for (const [id, element] of elements) {
      const previous = before.get(id);
      if (!previous || !element.isConnected) continue;
      const next = element.getBoundingClientRect();
      const dy = previous.top - next.top;
      if (Math.abs(dy) < 0.5 || typeof element.animate !== "function") continue;
      element.animate(
        [{ transform: `translateY(${dy}px)` }, { transform: "translateY(0)" }],
        { duration: 180, easing: "cubic-bezier(.2,.7,.2,1)" },
      );
    }
  }

  function scheduleExpiry(id, durationMs) {
    cancelTimer(id);
    const ttl = Number(durationMs);
    if (!Number.isFinite(ttl) || ttl <= 0) return;
    const timer = globalThis.setTimeout?.(() => {
      timers.delete(id);
      if (!destroyed && elements.has(id)) onDismiss?.(id);
    }, ttl);
    if (timer !== undefined) timers.set(id, timer);
  }

  function add({
    id,
    level = "info",
    text = "",
    title = "",
    durationMs = 0,
    persistent = false,
  } = {}) {
    if (destroyed || !id) return null;
    const key = String(id);
    if (elements.has(key)) return elements.get(key);
    const normalizedLevel = Object.prototype.hasOwnProperty.call(LEVEL_GLYPHS, level) ? level : "info";
    const before = rectMap();
    const element = documentRef.createElement("div");
    element.className = `nxa-toast nxa-toast-${normalizedLevel} nxa-toast-entering`;
    const isAlert = normalizedLevel === "alert";
    element.setAttribute("role", isAlert ? "alert" : "status");
    element.setAttribute("aria-live", isAlert ? "assertive" : "polite");
    element.dataset.notificationId = key;
    element.dataset.level = normalizedLevel;
    const glyph = documentRef.createElement("span");
    glyph.className = "nxa-toast-icon";
    glyph.setAttribute("aria-hidden", "true");
    glyph.textContent = LEVEL_GLYPHS[normalizedLevel];
    const body = documentRef.createElement("div");
    body.className = "nxa-toast-body";
    if (title) {
      const heading = documentRef.createElement("span");
      heading.className = "nxa-toast-title";
      heading.textContent = String(title);
      body.appendChild(heading);
    }
    const label = documentRef.createElement("span");
    label.className = "nxa-toast-text";
    label.textContent = String(text ?? "");
    body.appendChild(label);
    const close = documentRef.createElement("button");
    close.type = "button";
    close.className = "nxa-toast-close";
    close.setAttribute("aria-label", "Dismiss notification");
    close.title = "Dismiss notification";
    close.textContent = "×";
    close.addEventListener("click", event => {
      event.stopPropagation();
      onDismiss?.(key);
    });
    element.append(glyph, body, close);
    if (anchoredTop) root.prepend(element);
    else root.appendChild(element);
    elements.set(key, element);
    animateReflow(before);
    if (!persistent) scheduleExpiry(key, durationMs);
    return element;
  }

  function remove(id, { immediate = false } = {}) {
    const key = String(id);
    cancelTimer(key);
    cancelRemoveTimer(key);
    const element = elements.get(key);
    if (!element) return false;
    elements.delete(key);
    const before = rectMap();
    if (immediate || reduceMotion()) {
      element.remove?.();
      animateReflow(before);
      return true;
    }
    element.classList.remove("nxa-toast-entering");
    element.classList.add("nxa-toast-leaving");
    animateReflow(before);
    const timer = globalThis.setTimeout?.(() => {
      removeTimers.delete(key);
      element.remove?.();
    }, 140);
    if (timer !== undefined) removeTimers.set(key, timer);
    return true;
  }

  function clear() {
    for (const id of [...elements.keys()]) remove(id, { immediate: true });
  }

  function destroy() {
    if (destroyed) return;
    destroyed = true;
    for (const id of [...timers.keys()]) cancelTimer(id);
    for (const id of [...removeTimers.keys()]) cancelRemoveTimer(id);
    for (const element of elements.values()) element.remove?.();
    elements.clear();
    root.remove?.();
  }

  return {
    root,
    position: chosenPosition,
    add,
    remove,
    clear,
    destroy,
    elements: () => new Map(elements),
    _timers: () => new Map(timers),
  };
}
