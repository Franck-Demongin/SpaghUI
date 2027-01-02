// Shared session/turn API + helpers for nexAgent ateliers (PRD-040 T03).
// All atelier-scoped endpoints (/api/nex_agent/<atelier>/...) go through this
// client so session/turn flows stay consistent across Prompt, Code and Chat.
import { fetchJSON, postJSON } from "./http.js";

export function turnBusy(turn, { awaiting = false } = {}) {
  if (!turn) return false;
  const busy = turn.status === "running" || turn.status === "stopping";
  return busy || (awaiting && turn.status === "awaiting_confirmation");
}

export function createSessionApi(atelier) {
  return {
    sessions(query = null) {
      let qs = "";
      if (query instanceof URLSearchParams) qs = query.toString();
      else if (query && typeof query === "object") {
        const params = new URLSearchParams();
        for (const [key, value] of Object.entries(query)) {
          if (value !== undefined && value !== null && value !== "") params.set(key, String(value));
        }
        qs = params.toString();
      }
      return fetchJSON(`/api/nex_agent/${atelier}/sessions${qs ? `?${qs}` : ""}`);
    },
    session(id) {
      return fetchJSON(`/api/nex_agent/${atelier}/session?id=${encodeURIComponent(id)}`);
    },
    createSession(body) {
      return postJSON(`/api/nex_agent/${atelier}/session/new`, body);
    },
    updateConfig(body) {
      return postJSON(`/api/nex_agent/${atelier}/session/config`, body);
    },
    renameSession(body) {
      return postJSON(`/api/nex_agent/${atelier}/session/rename`, body);
    },
    deleteSession(body) {
      return postJSON(`/api/nex_agent/${atelier}/session/delete`, body);
    },
    editSession(body) {
      return postJSON(`/api/nex_agent/${atelier}/session/edit`, body);
    },
    hitl(body) {
      return postJSON(`/api/nex_agent/${atelier}/session/hitl`, body);
    },
    chat(body) {
      return postJSON(`/api/nex_agent/${atelier}/chat`, body);
    },
    poll(turnId) {
      return fetchJSON(`/api/nex_agent/${atelier}/poll?turn_id=${encodeURIComponent(turnId)}`);
    },
    stop(body) {
      return postJSON(`/api/nex_agent/${atelier}/stop`, body);
    },
    compact(body) {
      return postJSON(`/api/nex_agent/${atelier}/compact`, body);
    },
    approval(body) {
      return postJSON(`/api/nex_agent/${atelier}/approval`, body);
    },
  };
}
