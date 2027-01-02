// Pack-level notification service for nexAgent ateliers (PRD-029 T04,
// PRD-050): pure service plus the shared Toast stack component adapter.
// No core SpaghUI modification and no window.notice fallback: the core status
// bar stays reserved to workflow messages.

import { ensurePackStyles } from "../shared/styles.js";
import { createToastStack } from "./shared/toast.js";

export const NOTIFICATION_LEVELS = ["info", "success", "warning", "alert"];

export const DEFAULT_TTL_MS = {
  info: 5000,
  success: 5000,
  warning: 5000,
  alert: 5000,
};

export function normalizeNotificationLevel(level) {
  const value = String(level || "").trim().toLowerCase();
  if (value === "error" || value === "danger") return "alert";
  return NOTIFICATION_LEVELS.includes(value) ? value : "info";
}

export function createNotificationService({ now = () => Date.now(), historyLimit = 50 } = {}) {
  const listeners = new Set();
  const active = new Map();
  const history = [];
  let sequence = 0;

  function notifyListeners(event) {
    for (const listener of [...listeners]) {
      try { listener(event); } catch (error) { console.warn("nexAgent notification listener failed", error); }
    }
  }

  function emit(level, text, options = {}) {
    const normalized = normalizeNotificationLevel(level);
    const message = String(text ?? "").trim();
    if (!message) return null;
    sequence += 1;
    const rawDuration = Number(options.durationMs);
    const notification = {
      id: `n_${sequence}`,
      level: normalized,
      text: message,
      title: String(options.title || "").trim(),
      source: String(options.source || "nexAgent"),
      persistent: options.persistent === true,
      durationMs: Number.isFinite(rawDuration) && rawDuration > 0 ? rawDuration : null,
      createdAt: now(),
    };
    active.set(notification.id, notification);
    history.push(notification);
    while (history.length > historyLimit) history.shift();
    notifyListeners({ type: "emit", notification: { ...notification } });
    return { ...notification };
  }

  function dismiss(id) {
    const key = String(id || "");
    if (!active.has(key)) return false;
    active.delete(key);
    notifyListeners({ type: "dismiss", id: key });
    return true;
  }

  function subscribe(listener) {
    if (typeof listener !== "function") throw new TypeError("Notification listener must be a function.");
    listeners.add(listener);
    return () => listeners.delete(listener);
  }

  return {
    levels: [...NOTIFICATION_LEVELS],
    emit,
    dismiss,
    subscribe,
    list: () => [...active.values()].map(item => ({ ...item })),
    history: () => history.map(item => ({ ...item })),
    clear: () => {
      for (const id of [...active.keys()]) dismiss(id);
    },
    _listenerCount: () => listeners.size,
  };
}

export function createToastRenderer(service, {
  document: documentRef = globalThis.document,
  container = null,
  position = "top-right",
  autoDismissMs = DEFAULT_TTL_MS,
  reducedMotion = null,
} = {}) {
  if (!documentRef?.createElement || !documentRef?.body) {
    return { destroy: () => {}, _elements: () => new Map(), _stack: null };
  }
  ensurePackStyles(documentRef);
  const stack = createToastStack({
    document: documentRef,
    container: container || documentRef.body,
    position,
    reducedMotion,
    onDismiss: id => service.dismiss(id),
  });
  const unsubscribe = service.subscribe(event => {
    if (event.type === "dismiss") {
      stack.remove(event.id);
      return;
    }
    if (event.type !== "emit") return;
    const item = event.notification;
    const ttl = item.persistent
      ? 0
      : Number(item.durationMs ?? autoDismissMs[item.level] ?? DEFAULT_TTL_MS[item.level] ?? 5000);
    stack.add({
      id: item.id,
      level: item.level,
      text: item.text,
      title: item.title || "",
      durationMs: ttl,
      persistent: item.persistent,
    });
  });

  return {
    destroy: () => {
      unsubscribe();
      stack.destroy();
    },
    _elements: () => stack.elements(),
    _stack: stack,
  };
}

export function createNotifier({
  document: documentRef = globalThis.document,
  container = null,
  position = "top-right",
  autoDismissMs = DEFAULT_TTL_MS,
  reducedMotion = null,
  now,
  historyLimit,
} = {}) {
  const service = createNotificationService({ now, historyLimit });
  const toasts = createToastRenderer(service, {
    document: documentRef,
    container,
    position,
    autoDismissMs,
    reducedMotion,
  });
  function notify(level, text, options = {}) {
    return service.emit(level, text, options);
  }
  return {
    ...service,
    notify,
    info: (text, options) => notify("info", text, options),
    success: (text, options) => notify("success", text, options),
    warning: (text, options) => notify("warning", text, options),
    alert: (text, options) => notify("alert", text, options),
    error: (text, options) => notify("alert", text, options),
    destroy: () => toasts.destroy(),
  };
}
