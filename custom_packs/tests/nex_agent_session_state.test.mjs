const store = new Map();
globalThis.window = {
  localStorage: {
    getItem: key => (store.has(key) ? store.get(key) : null),
    setItem: (key, value) => store.set(key, String(value)),
    removeItem: key => store.delete(key),
  },
};
const { sessionStorageKey, atelierStorageKey, getActiveSession, setActiveSession,
  getActiveAtelier, setActiveAtelier } = await import("../nex/web/shared/session-state.js");

const promptKey = sessionStorageKey("node-1", "prompt");
const codeKey = sessionStorageKey("node-1", "code");
if (promptKey === codeKey) throw new Error("keys must be isolated per atelier");
if (!promptKey.includes("node-1") || !codeKey.includes("node-1")) throw new Error("missing node id");
if (getActiveSession("node-1", "prompt") !== "") throw new Error("default must be empty");
setActiveSession("node-1", "prompt", "s_prompt");
if (getActiveSession("node-1", "prompt") !== "s_prompt") throw new Error("prompt session not stored");
if (getActiveSession("node-1", "code") !== "") throw new Error("ateliers must be isolated");
setActiveSession("node-1", "code", "s_code");
setActiveSession("node-1", "prompt", "");
if (getActiveSession("node-1", "prompt") !== "") throw new Error("clear failed");
if (getActiveSession("node-1", "code") !== "s_code") throw new Error("other atelier cleared");
if (!atelierStorageKey("node-1").includes("node-1")) throw new Error("atelier key missing node");
if (getActiveAtelier("node-1") !== "") throw new Error("atelier default must be empty");
setActiveAtelier("node-1", "code");
if (getActiveAtelier("node-1") !== "code") throw new Error("active atelier not stored");
if (getActiveAtelier("node-2") !== "") throw new Error("ateliers must be isolated per node");
setActiveAtelier("node-1", "prompt");
if (getActiveAtelier("node-1") !== "prompt") throw new Error("active atelier not updated");
setActiveAtelier("node-1", "invalid");
if (getActiveAtelier("node-1") !== "prompt") throw new Error("invalid atelier must normalize to prompt");
console.log("session state helper tests OK");
