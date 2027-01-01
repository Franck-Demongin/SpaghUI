// Frontend atelier registry (PRD-029 T07).
// Each atelier registers a declarative descriptor: id, label, order,
// capabilities, optional slots and a mount(container, api) function.

export const ATELIER_SLOTS = [
  "toolbar",
  "sidebar-extra",
  "message-extensions",
  "composer-extra",
  "actions",
  "notifications",
];

const modules = new Map();

function validateDescriptor(descriptor) {
  if (!descriptor || typeof descriptor !== "object") {
    throw new TypeError("Atelier descriptor must be an object.");
  }
  const id = String(descriptor.id || "").trim();
  if (!/^[a-z][a-z0-9_-]{0,31}$/.test(id)) {
    throw new TypeError(`Invalid atelier id: ${descriptor.id}`);
  }
  const label = String(descriptor.label || id).trim() || id;
  const slots = Array.isArray(descriptor.slots)
    ? [...new Set(descriptor.slots.map(String))]
    : [];
  for (const slot of slots) {
    if (!ATELIER_SLOTS.includes(slot)) {
      throw new TypeError(`Unknown atelier slot: ${slot}`);
    }
  }
  return {
    ...descriptor,
    id,
    label,
    order: Number.isFinite(descriptor.order) ? descriptor.order : 0,
    capabilities: descriptor.capabilities && typeof descriptor.capabilities === "object"
      ? { ...descriptor.capabilities }
      : {},
    slots,
  };
}

export function registerAtelier(descriptor) {
  const entry = validateDescriptor(descriptor);
  modules.set(entry.id, entry);
  return entry;
}

export function unregisterAtelier(id) {
  return modules.delete(String(id || ""));
}

export function getAtelierModule(id) {
  return modules.get(String(id || "")) || null;
}

export function listAtelierModules() {
  return [...modules.values()]
    .sort((a, b) => (a.order || 0) - (b.order || 0) || a.id.localeCompare(b.id))
    .map(item => ({ ...item, capabilities: { ...item.capabilities }, slots: [...item.slots] }));
}
