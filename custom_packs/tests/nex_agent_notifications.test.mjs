const {
  DEFAULT_TTL_MS, NOTIFICATION_LEVELS, createNotificationService,
  normalizeNotificationLevel, createNotifier,
} = await import("../nex/web/nex_agent/notifications.js");

if (NOTIFICATION_LEVELS.join(",") !== "info,success,warning,alert") throw new Error("levels changed");
if (normalizeNotificationLevel("error") !== "alert" || normalizeNotificationLevel("danger") !== "alert" || normalizeNotificationLevel("alert") !== "alert") throw new Error("alert aliases wrong");
if (normalizeNotificationLevel("nope") !== "info") throw new Error("unknown level must map to info");
if (normalizeNotificationLevel("success") !== "success") throw new Error("success preserved");
if (Object.values(DEFAULT_TTL_MS).some(ms => ms !== 5000)) throw new Error("default ttl must be 5000ms for all levels");

let clock = 1000;
const service = createNotificationService({ now: () => clock, historyLimit: 3 });
const events = [];
const stop = service.subscribe(event => events.push(event));
const first = service.emit("info", "hello");
if (!first || first.id !== "n_1" || first.level !== "info" || first.durationMs !== null) throw new Error("emit failed");
if (first.createdAt !== 1000) throw new Error("now not used");
if (service.emit("info", "   ")) throw new Error("blank must be ignored");
const warning = service.emit("warning", "careful", { source: "chat", durationMs: 1200 });
if (warning.level !== "warning" || warning.source !== "chat" || warning.durationMs !== 1200) throw new Error("options lost");
const alert = service.emit("error", "boom");
if (alert.level !== "alert" || alert.persistent) throw new Error("error alias must map to non-persistent alert");
const forced = service.emit("alert", "stay", { persistent: true });
if (!forced.persistent) throw new Error("explicit persistent lost");
if (service.list().length !== 4) throw new Error("active list mismatch");
if (!service.dismiss(first.id)) throw new Error("dismiss failed");
if (service.dismiss(first.id)) throw new Error("second dismiss must be false");
if (!events.some(e => e.type === "emit") || !events.some(e => e.type === "dismiss")) throw new Error("events missing");
if (service.list().length !== 3) throw new Error("dismiss did not remove");
stop();
clock = 2000;
service.emit("success", "extra 1");
service.emit("success", "extra 2");
if (service.history().length !== 3) throw new Error("history limit not enforced");
if (events.filter(e => e.type === "emit").length !== 4) throw new Error("unsubscribe failed");
if (service._listenerCount() !== 0) throw new Error("listener leak");

// No DOM: service still works and does not fall back to window.notice.
const calls = [];
const center = createNotifier({
  document: null,
  window: { notice: (text, isError) => calls.push([text, isError]) },
  now: () => 42,
});
center.warning("watch out");
center.error("failed");
if (calls.length !== 0) throw new Error("window.notice fallback must be removed");
if (center.history().map(item => item.level).join(",") !== "warning,alert") throw new Error("notifier normalization wrong");
center.destroy();
console.log("notification service tests OK");
