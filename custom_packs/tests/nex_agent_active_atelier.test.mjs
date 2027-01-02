const { atelierIds, normalizeActiveAtelier } =
  await import("../nex/web/nex_agent/shared/active-atelier.js");

if (normalizeActiveAtelier(null, "chat") !== "chat") throw new Error("bootstrap must accept chat");
if (normalizeActiveAtelier(null, "") !== "prompt") throw new Error("blank must fall back to prompt");
if (normalizeActiveAtelier(null, "nope") !== "prompt") throw new Error("unknown must fall back to prompt");

const providers = { ateliers: [{ id: "chat" }, { id: "prompt" }, { id: "code" }] };
if (atelierIds(providers).join(",") !== "chat,prompt,code") throw new Error("payload order lost");
if (normalizeActiveAtelier(providers, "code") !== "code") throw new Error("explicit code must be kept");
if (normalizeActiveAtelier(providers, "chat") !== "chat") throw new Error("explicit chat must be kept");
if (normalizeActiveAtelier({ ateliers: [{ id: "prompt" }] }, "chat") !== "prompt") {
  throw new Error("atelier absent from payload must fall back to prompt");
}
console.log("active atelier helper tests OK");
