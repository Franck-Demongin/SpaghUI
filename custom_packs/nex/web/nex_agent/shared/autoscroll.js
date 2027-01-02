// Smart chat auto-scroll shared by the Prompt and Code ateliers (PRD-020).
// Sticky only while the user is near the bottom; scrolling up pauses it and
// exposes a button to jump back and re-enable auto-scroll.

export const DEFAULT_BOTTOM_THRESHOLD = 28;

export function scrollMetrics(scroller) {
  return {
    scrollTop: Number(scroller?.scrollTop) || 0,
    scrollHeight: Number(scroller?.scrollHeight) || 0,
    clientHeight: Number(scroller?.clientHeight) || 0,
  };
}

export function distanceFromBottom({ scrollTop = 0, scrollHeight = 0, clientHeight = 0 } = {}) {
  return Math.max(0, scrollHeight - scrollTop - clientHeight);
}

export function isNearBottom(metrics, threshold = DEFAULT_BOTTOM_THRESHOLD) {
  return distanceFromBottom(metrics) <= threshold;
}

export function shouldShowBadge(sticky, metrics, threshold = DEFAULT_BOTTOM_THRESHOLD) {
  return !sticky && metrics.scrollHeight > metrics.clientHeight + 1
    && distanceFromBottom(metrics) > threshold;
}

export function createAutoScrollController({
  scroller,
  button = null,
  threshold = DEFAULT_BOTTOM_THRESHOLD,
} = {}) {
  if (!scroller) throw new Error("autoscroll: scroller is required");
  let sticky = true;
  let programmaticTarget = null;
  let programmaticUntil = 0;
  let disposed = false;
  let touchY = null;
  let badgeEnabled = true;
  let wasHidden = false;
  let resizeObserver = null;
  const listeners = [];

  function metrics() {
    return scrollMetrics(scroller);
  }

  function isScrollerVisible() {
    if (scroller.isConnected === false) return false;
    if (typeof scroller.getClientRects === "function" && scroller.getClientRects().length === 0) {
      return false;
    }
    return (Number(scroller.clientHeight) || 0) > 0;
  }

  function updateBadge() {
    if (!button) return;
    const show = badgeEnabled && shouldShowBadge(sticky, metrics(), threshold);
    button.hidden = !show;
  }

  function setBadgeEnabled(enabled) {
    if (disposed) return;
    badgeEnabled = Boolean(enabled);
    updateBadge();
  }

  function nowMs() {
    return typeof performance !== "undefined" && typeof performance.now === "function"
      ? performance.now() : Date.now();
  }

  function markProgrammatic(target, duration = 0) {
    programmaticTarget = Number.isFinite(target) ? target : 0;
    programmaticUntil = duration > 0 ? nowMs() + duration : 0;
  }

  function clearProgrammatic() {
    programmaticTarget = null;
    programmaticUntil = 0;
  }

  function scrollToOffset(target, { stick = null, smooth = false } = {}) {
    if (disposed) return;
    if (stick !== null) sticky = Boolean(stick);
    if (!isScrollerVisible()) {
      wasHidden = true;
      updateBadge();
      return;
    }
    const m = metrics();
    const max = Math.max(0, m.scrollHeight - m.clientHeight);
    const top = Math.max(0, Math.min(Number(target) || 0, max));
    if (smooth && typeof scroller.scrollTo === "function") {
      markProgrammatic(top, 500);
      scroller.scrollTo({ top, behavior: "smooth" });
    } else {
      markProgrammatic(top, 0);
      scroller.scrollTop = top;
      markProgrammatic(Number(scroller.scrollTop) || top, 0);
    }
    updateBadge();
  }

  function scrollToBottom({ stick = true } = {}) {
    if (disposed) return;
    if (stick) sticky = true;
    if (!isScrollerVisible()) {
      wasHidden = true;
      updateBadge();
      return;
    }
    const target = Math.max(0, (Number(scroller.scrollHeight) || 0) - (Number(scroller.clientHeight) || 0));
    markProgrammatic(target);
    scroller.scrollTop = target;
    markProgrammatic(Number(scroller.scrollTop) || target);
    updateBadge();
  }

  function handleVisibilityChange() {
    if (!isScrollerVisible()) {
      wasHidden = true;
      clearProgrammatic();
      updateBadge();
      return false;
    }
    if (!wasHidden) return true;
    wasHidden = false;
    clearProgrammatic();
    if (sticky) {
      scrollToBottom({ stick: true });
      return false;
    }
    return true;
  }

  function handleScroll() {
    if (disposed) return;
    if (!isScrollerVisible()) {
      wasHidden = true;
      clearProgrammatic();
      updateBadge();
      return;
    }
    if (wasHidden) {
      wasHidden = false;
      clearProgrammatic();
      if (sticky) {
        scrollToBottom({ stick: true });
        return;
      }
    }
    const top = Number(scroller.scrollTop) || 0;
    if (programmaticTarget !== null
        && (Math.abs(top - programmaticTarget) <= 2
            || (programmaticUntil && nowMs() < programmaticUntil))) {
      if (Math.abs(top - programmaticTarget) <= 2) clearProgrammatic();
      updateBadge();
      return;
    }
    clearProgrammatic();
    const near = isNearBottom(metrics(), threshold);
    if (sticky && !near) sticky = false;
    else if (!sticky && near) sticky = true;
    updateBadge();
  }

  function canScroll() {
    const m = metrics();
    return m.scrollHeight > m.clientHeight + 1;
  }

  function handleWheel(event) {
    if (disposed) return;
    if ((Number(event?.deltaY) || 0) < 0 && canScroll()) {
      clearProgrammatic();
      sticky = false;
      updateBadge();
    }
  }

  function handleTouchStart(event) {
    const touch = event?.touches?.[0];
    touchY = touch ? Number(touch.clientY) : null;
  }

  function handleTouchMove(event) {
    if (disposed) return;
    const touch = event?.touches?.[0];
    if (!touch) return;
    const nextY = Number(touch.clientY);
    if (touchY !== null && nextY > touchY && canScroll()) {
      clearProgrammatic();
      sticky = false;
      updateBadge();
    }
    touchY = nextY;
  }

  function handleTouchEnd() {
    touchY = null;
  }

  function handleClick() {
    scrollToBottom({ stick: true });
  }

  function listen(target, type, listener, options = undefined) {
    if (!target?.addEventListener) return;
    target.addEventListener(type, listener, options);
    listeners.push([target, type, listener, options]);
  }

  listen(scroller, "scroll", handleScroll);
  listen(scroller, "wheel", handleWheel, { passive: true });
  listen(scroller, "touchstart", handleTouchStart, { passive: true });
  listen(scroller, "touchmove", handleTouchMove, { passive: true });
  listen(scroller, "touchend", handleTouchEnd, { passive: true });
  listen(scroller, "touchcancel", handleTouchEnd, { passive: true });
  if (button) listen(button, "click", handleClick);

  function capture() {
    return { sticky, scrollTop: Number(scroller.scrollTop) || 0 };
  }

  function afterRender(snapshot = null) {
    if (disposed) return;
    if (!isScrollerVisible()) {
      wasHidden = true;
      updateBadge();
      return;
    }
    if (wasHidden) {
      wasHidden = false;
      clearProgrammatic();
      if (sticky) {
        scrollToBottom({ stick: true });
        return;
      }
    }
    if (snapshot && !snapshot.sticky) {
      const target = Math.max(0, Number(snapshot.scrollTop) || 0);
      markProgrammatic(target);
      scroller.scrollTop = target;
      markProgrammatic(Number(scroller.scrollTop) || target);
      updateBadge();
      return;
    }
    if (sticky) {
      scrollToBottom({ stick: true });
      return;
    }
    updateBadge();
  }

  function reset() {
    sticky = true;
    clearProgrammatic();
    touchY = null;
    wasHidden = !isScrollerVisible();
    updateBadge();
    if (button) button.hidden = true;
  }

  function setSticky(next) {
    if (disposed) return;
    sticky = Boolean(next);
    if (sticky) scrollToBottom({ stick: true });
    else updateBadge();
  }

  function dispose() {
    if (disposed) return;
    disposed = true;
    if (resizeObserver) {
      resizeObserver.disconnect();
      resizeObserver = null;
    }
    for (const [target, type, listener, options] of listeners) {
      if (target?.removeEventListener) target.removeEventListener(type, listener, options);
    }
    listeners.length = 0;
  }

  if (typeof ResizeObserver === "function") {
    resizeObserver = new ResizeObserver(() => {
      if (disposed) return;
      if (!handleVisibilityChange()) return;
      if (sticky) scrollToBottom({ stick: true });
      else updateBadge();
    });
    try { resizeObserver.observe(scroller); } catch { resizeObserver = null; }
  }

  updateBadge();
  return {
    threshold,
    capture,
    afterRender,
    reset,
    dispose,
    isSticky: () => sticky,
    setBadgeEnabled,
    setSticky,
    scrollToBottom,
    scrollToOffset,
    updateBadge,
  };
}
