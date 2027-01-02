const store = new Map();
globalThis.window = {
  localStorage: {
    getItem: key => (store.has(key) ? store.get(key) : null),
    setItem: (key, value) => store.set(key, String(value)),
    removeItem: key => store.delete(key),
  },
};
const { sessionStorageKey, getActiveSession, setActiveSession } =
  await import("../nex/web/nex_agent/shared/session-state.js");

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
console.log("session state helper tests OK");
