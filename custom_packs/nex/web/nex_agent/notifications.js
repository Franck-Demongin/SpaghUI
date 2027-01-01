// Pack-level notification service for nexAgent ateliers (PRD-029 T04).
// The pure service has no DOM dependency; the toast renderer and the
// window.notice fallback are thin adapters around it. The SpaghUI core
// (spaghui_app/web/app.js) is never modified.

export const NOTIFICATION_LEVELS = ["info", "success", "warning", "error"];

const DEFAULT_TTL_MS = { info: 4000, success: 4000, warning: 6000, error: 0 };

export function normalizeNotificationLevel(level) {
  const value = String(level || "").trim().toLowerCase();
  if (value === "alert" || value === "danger") return "error";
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
    const notification = {
      id: `n_${sequence}`,
      level: normalized,
      text: message,
      source: String(options.source || "nexAgent"),
      persistent: options.persistent === true || normalized === "error",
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

function ensureToastStyle(documentRef) {
  if (!documentRef?.head || !documentRef.createElement) return;
  if (documentRef.getElementById?.("nxa-toast-style")) return;
  const style = documentRef.createElement("style");
  style.id = "nxa-toast-style";
  style.textContent = `
.nxa-toast-stack { position:fixed; right:16px; bottom:16px; z-index:10050; display:flex; flex-direction:column; gap:8px; max-width:min(420px, calc(100vw - 32px)); pointer-events:none; }
.nxa-toast { pointer-events:auto; display:flex; gap:10px; align-items:flex-start; padding:10px 12px; border-radius:8px; border:1px solid #2b3a4e; background:#16202d; color:#e8eef6; font:12px/1.4 system-ui, sans-serif; box-shadow:0 6px 20px rgba(0,0,0,.35); }
.nxa-toast-info { border-color:#35526f; }
.nxa-toast-success { border-color:#2f6b4a; }
.nxa-toast-warning { border-color:#7a6128; }
.nxa-toast-error { border-color:#8a3b3b; }
.nxa-toast-text { flex:1; white-space:pre-wrap; overflow-wrap:anywhere; }
.nxa-toast-close { border:0; background:transparent; color:#a9bacd; cursor:pointer; font-size:14px; line-height:1; padding:0 2px; }
.nxa-toast-close:hover, .nxa-toast-close:focus-visible { color:#fff; }
`;
  documentRef.head.appendChild(style);
}

export function createToastRenderer(service, {
  document: documentRef = globalThis.document,
  autoDismissMs = DEFAULT_TTL_MS,
} = {}) {
  if (!documentRef?.createElement || !documentRef?.body) {
    return { destroy: () => {}, _elements: () => new Map() };
  }
  ensureToastStyle(documentRef);
  const stack = documentRef.createElement("div");
  stack.className = "nxa-toast-stack";
  documentRef.body.appendChild(stack);
  const elements = new Map();
  const timers = new Map();

  function remove(id) {
    const timer = timers.get(id);
    if (timer) { globalThis.clearTimeout?.(timer); timers.delete(id); }
    const element = elements.get(id);
    if (element) { element.remove?.(); elements.delete(id); }
  }

  const unsubscribe = service.subscribe(event => {
    if (event.type === "dismiss") { remove(event.id); return; }
    if (event.type !== "emit") return;
    const item = event.notification;
    const element = documentRef.createElement("div");
    const isError = item.level === "error";
    element.className = `nxa-toast nxa-toast-${item.level}`;
    element.setAttribute("role", isError ? "alert" : "status");
    element.setAttribute("aria-live", isError ? "assertive" : "polite");
    element.dataset.notificationId = item.id;
    const text = documentRef.createElement("span");
    text.className = "nxa-toast-text";
    text.textContent = item.text;
    const close = documentRef.createElement("button");
    close.type = "button";
    close.className = "nxa-toast-close";
    close.setAttribute("aria-label", "Dismiss notification");
    close.textContent = "×";
    close.addEventListener("click", () => service.dismiss(item.id));
    element.appendChild(text);
    element.appendChild(close);
    stack.appendChild(element);
    elements.set(item.id, element);
    const ttl = item.persistent ? 0 : Number(autoDismissMs[item.level] ?? 0);
    if (ttl > 0) {
      const timer = globalThis.setTimeout?.(() => service.dismiss(item.id), ttl);
      if (timer) timers.set(item.id, timer);
    }
  });

  return {
    destroy: () => {
      unsubscribe();
      for (const id of [...timers.keys()]) remove(id);
      for (const element of elements.values()) element.remove?.();
      elements.clear();
      stack.remove?.();
    },
    _elements: () => new Map(elements),
  };
}

export function createNotifier({ document: documentRef = globalThis.document,
  window: windowRef = globalThis.window, now, historyLimit } = {}) {
  const service = createNotificationService({ now, historyLimit });
  const toasts = createToastRenderer(service, { document: documentRef });
  const hasDom = Boolean(documentRef?.createElement && documentRef?.body);
  function notify(level, text, options = {}) {
    const record = service.emit(level, text, options);
    if (!record) return null;
    if (!hasDom && typeof windowRef?.notice === "function") {
      try { windowRef.notice(record.text, record.level === "error" || record.level === "warning"); }
      catch (error) { console.warn("nexAgent notice fallback failed", error); }
    }
    return record;
  }
  return {
    ...service,
    notify,
    info: (text, options) => notify("info", text, options),
    success: (text, options) => notify("success", text, options),
    warning: (text, options) => notify("warning", text, options),
    error: (text, options) => notify("error", text, options),
    destroy: () => toasts.destroy(),
  };
}
