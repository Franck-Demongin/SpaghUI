// Shared vertical message navigation rail for chat ateliers (PRD-034).
// Collects rendered user-message anchors from a scroll container (assistant
// replies stay attached below their question), exposes first/prev/next/last
// actions and keeps button states in sync with scroll.

export const MESSAGE_ANCHOR_SELECTOR = ".nxa-user-turn";
export const DEFAULT_NAV_MARGIN = 8;

export function collectMessageAnchors(scroller) {
  if (!scroller || typeof scroller.querySelectorAll !== "function") return [];
  return [...scroller.querySelectorAll(MESSAGE_ANCHOR_SELECTOR)].filter(anchor => {
    if (!anchor || anchor.isConnected === false) return false;
    if (typeof anchor.getClientRects === "function" && anchor.getClientRects().length === 0) {
      return false;
    }
    return true;
  });
}

export function messageNavState(anchors, scroller, margin = DEFAULT_NAV_MARGIN) {
  const list = Array.isArray(anchors) ? anchors : [];
  const scrollTop = Number(scroller?.scrollTop) || 0;
  const scrollHeight = Number(scroller?.scrollHeight) || 0;
  const clientHeight = Number(scroller?.clientHeight) || 0;
  const maxScroll = Math.max(0, scrollHeight - clientHeight);
  const atBottom = maxScroll <= 0 ? true : scrollHeight - scrollTop - clientHeight <= 2;
  const atTop = scrollTop <= 1;
  let index = 0;
  let atFirst = true;
  if (list.length) {
    const scrollerTop = Number(scroller?.getBoundingClientRect?.().top) || 0;
    const firstTop = (Number(list[0]?.getBoundingClientRect?.().top) || 0) - scrollerTop + scrollTop;
    atFirst = atTop || firstTop >= scrollTop - 1;
    index = 0;
    for (let i = 0; i < list.length; i += 1) {
      const anchorTop = Number(list[i]?.getBoundingClientRect?.().top) || 0;
      const absoluteTop = anchorTop - scrollerTop + scrollTop;
      if (absoluteTop <= scrollTop + margin + 1) index = i;
      else break;
    }
    if (atBottom) index = list.length - 1;
  }
  const scrollable = scrollHeight > clientHeight + 1;
  return {
    count: list.length,
    index,
    atTop,
    atBottom,
    scrollable,
    visible: list.length >= 2 && scrollable,
    firstDisabled: list.length < 2 || atFirst,
    prevDisabled: list.length < 2 || index <= 0,
    nextDisabled: list.length < 2 || index >= list.length - 1,
    lastDisabled: list.length < 2 || atBottom,
  };
}

export function messageAnchorScrollTop(scroller, anchor, margin = DEFAULT_NAV_MARGIN) {
  const scrollTop = Number(scroller?.scrollTop) || 0;
  const scrollHeight = Number(scroller?.scrollHeight) || 0;
  const clientHeight = Number(scroller?.clientHeight) || 0;
  const maxScroll = Math.max(0, scrollHeight - clientHeight);
  const scrollerTop = Number(scroller?.getBoundingClientRect?.().top) || 0;
  const anchorTop = Number(anchor?.getBoundingClientRect?.().top) || 0;
  const absoluteTop = anchorTop - scrollerTop + scrollTop;
  return Math.max(0, Math.min(maxScroll, absoluteTop - margin));
}

export function messageBottomScrollTop(scroller) {
  const scrollHeight = Number(scroller?.scrollHeight) || 0;
  const clientHeight = Number(scroller?.clientHeight) || 0;
  return Math.max(0, scrollHeight - clientHeight);
}

export function createMessageNav({
  scroller,
  root,
  buttons = {},
  margin = DEFAULT_NAV_MARGIN,
  onNavigate = null,
} = {}) {
  if (!scroller) throw new Error("message-nav: scroller is required");
  let disposed = false;
  let state = messageNavState([], scroller, margin);
  const controls = {
    first: buttons.first || null,
    prev: buttons.prev || null,
    next: buttons.next || null,
    last: buttons.last || null,
  };
  const listeners = [];

  function listen(target, type, handler, options = undefined) {
    if (!target?.addEventListener) return;
    target.addEventListener(type, handler, options);
    listeners.push([target, type, handler, options]);
  }

  function applyState(next) {
    state = next;
    if (root) {
      root.hidden = !state.visible;
      root.setAttribute("aria-hidden", state.visible ? "false" : "true");
    }
    for (const [action, button] of Object.entries(controls)) {
      if (!button) continue;
      const disabled = Boolean(state[`${action}Disabled`]);
      button.disabled = disabled;
      button.setAttribute("aria-disabled", disabled ? "true" : "false");
    }
    return state;
  }

  function refresh() {
    if (disposed) return state;
    return applyState(messageNavState(collectMessageAnchors(scroller), scroller, margin));
  }

  function navigate(action) {
    if (disposed) return null;
    const anchors = collectMessageAnchors(scroller);
    const current = messageNavState(anchors, scroller, margin);
    applyState(current);
    if (!anchors.length || !["first", "prev", "next", "last"].includes(action)) return null;
    if (current[`${action}Disabled`] && action !== "first" && action !== "last") return null;
    if (action === "last" && current.atBottom) return null;
    if (action === "first" && current.atTop) return null;
    let anchor = null;
    let target = 0;
    if (action === "first") {
      anchor = anchors[0];
      target = messageAnchorScrollTop(scroller, anchor, margin);
    } else if (action === "prev") {
      anchor = anchors[Math.max(0, current.index - 1)];
      target = messageAnchorScrollTop(scroller, anchor, margin);
    } else if (action === "next") {
      anchor = anchors[Math.min(anchors.length - 1, current.index + 1)];
      target = messageAnchorScrollTop(scroller, anchor, margin);
    } else {
      anchor = anchors[anchors.length - 1];
      target = messageBottomScrollTop(scroller);
    }
    onNavigate?.(action, { target, anchor, anchors, state: current });
    return { action, target, anchor };
  }

  for (const [action, button] of Object.entries(controls)) {
    listen(button, "click", event => {
      event.stopPropagation();
      navigate(action);
    });
  }
  listen(scroller, "scroll", () => refresh(), { passive: true });
  let resizeObserver = null;
  if (typeof ResizeObserver === "function") {
    resizeObserver = new ResizeObserver(() => refresh());
    try { resizeObserver.observe(scroller); } catch {}
  }
  let mutationObserver = null;
  if (typeof MutationObserver === "function") {
    mutationObserver = new MutationObserver(() => refresh());
    try {
      mutationObserver.observe(scroller, { childList: true, subtree: true });
    } catch {}
  }
  listen(window, "resize", () => refresh());

  refresh();
  return {
    root,
    buttons: controls,
    refresh,
    navigate,
    state: () => ({ ...state }),
    dispose: () => {
      if (disposed) return;
      disposed = true;
      for (const [target, type, handler, options] of listeners) {
        target?.removeEventListener?.(type, handler, options);
      }
      listeners.length = 0;
      resizeObserver?.disconnect?.();
      mutationObserver?.disconnect?.();
      resizeObserver = null;
      mutationObserver = null;
    },
  };
}
