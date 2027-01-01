const { createNotificationService, normalizeNotificationLevel, createNotifier } =
  await import("../nex/web/nex_agent/notifications.js");

if (normalizeNotificationLevel("alert") !== "error") throw new Error("alert must map to error");
if (normalizeNotificationLevel("nope") !== "info") throw new Error("unknown level must map to info");
if (normalizeNotificationLevel("success") !== "success") throw new Error("success preserved");

let clock = 1000;
const service = createNotificationService({ now: () => clock, historyLimit: 3 });
const events = [];
const stop = service.subscribe(event => events.push(event));
const first = service.emit("info", "hello");
if (!first || first.id !== "n_1" || first.level !== "info") throw new Error("emit failed");
if (first.createdAt !== 1000) throw new Error("now not used");
if (service.emit("info", "   ")) throw new Error("blank must be ignored");
const error = service.emit("warning", "careful", { source: "chat" });
if (error.level !== "warning" || error.source !== "chat") throw new Error("options lost");
const persistent = service.emit("error", "boom");
if (!persistent.persistent) throw new Error("errors must be persistent");
if (service.list().length !== 3) throw new Error("active list mismatch");
if (!service.dismiss(first.id)) throw new Error("dismiss failed");
if (service.dismiss(first.id)) throw new Error("second dismiss must be false");
if (!events.some(e => e.type === "emit") || !events.some(e => e.type === "dismiss")) {
  throw new Error("events missing");
}
if (service.list().length !== 2) throw new Error("dismiss did not remove");
stop();
clock = 2000;
service.emit("success", "extra 1");
service.emit("success", "extra 2");
if (service.history().length !== 3) throw new Error("history limit not enforced");
if (events.filter(e => e.type === "emit").length !== 3) throw new Error("unsubscribe failed");
if (service._listenerCount() !== 0) throw new Error("listener leak");

// No DOM: window.notice is used as a read-only fallback.
const calls = [];
const center = createNotifier({
  document: null,
  window: { notice: (text, isError) => calls.push([text, isError]) },
  now: () => 42,
});
center.warning("watch out");
center.error("failed");
if (calls.length !== 2 || calls[0][1] !== true || calls[1][1] !== true) {
  throw new Error("notice fallback mismatch");
}
if (center.history().length !== 2) throw new Error("notifier did not keep history");
center.destroy();
console.log("notification service tests OK");
