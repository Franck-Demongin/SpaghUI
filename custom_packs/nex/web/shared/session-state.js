// Active session reference owned by one atelier (workspace persistence).
// The session record itself lives in the backend; this only stores its id
// per (node, atelier), never in workflow node params.

export function sessionStorageKey(nodeId, atelier) {
  return `spaghui.nex-agent.session.${String(atelier || "prompt")}.${String(nodeId || "")}`;
}

function localStorageOrNull() {
  try { return window.localStorage; } catch { return null; }
}

export function getActiveSession(nodeId, atelier) {
  const storage = localStorageOrNull();
  if (!storage) return "";
  try { return storage.getItem(sessionStorageKey(nodeId, atelier)) || ""; } catch { return ""; }
}

export function setActiveSession(nodeId, atelier, sessionId) {
  const storage = localStorageOrNull();
  if (!storage) return;
  try {
    const key = sessionStorageKey(nodeId, atelier);
    if (sessionId) storage.setItem(key, String(sessionId));
    else storage.removeItem(key);
  } catch {}
}
