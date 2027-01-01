const { atelierZones, createSlotRegistry, ATELIER_SLOT_NAMES } =
  await import("../nex/web/nex_agent/atelier-template.js");

const zones = atelierZones({
  sidebar: true,
  sessions: true,
  "attachments.images": true,
  "attachments.text": true,
});
if (!zones.sidebar || !zones.attachments || !zones.attachmentsImages || !zones.attachmentsText) {
  throw new Error("zones mismatch");
}
const minimal = atelierZones({ sessions: true, sidebar: false });
if (minimal.sidebar || minimal.attachments) throw new Error("capabilities must gate zones");
if (ATELIER_SLOT_NAMES.join(",") !==
    "toolbar,sidebar-extra,message-extensions,composer-extra,actions,notifications") {
  throw new Error("slot names changed");
}
const slots = createSlotRegistry();
slots.register("toolbar", (container, ctx) => {});
slots.register("toolbar", { render: (container, ctx) => {} });
if (slots.list("toolbar").length !== 2) throw new Error("slot register failed");
if (typeof slots.attachHost !== "function") throw new Error("slot host API missing");
if (slots.mountSlot("toolbar", { value: 42 }).length !== 0) throw new Error("unattached slot must mount nothing");
let threw = false;
try { slots.register("nope", () => {}); } catch (error) { threw = true; }
if (!threw) throw new Error("unknown slot must throw");
console.log("atelier template helper tests OK");
