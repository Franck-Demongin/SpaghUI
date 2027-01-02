import assert from "node:assert/strict";
import {
  DEFAULT_BOTTOM_THRESHOLD,
  distanceFromBottom,
  isNearBottom,
  shouldShowBadge,
  scrollMetrics,
  createAutoScrollController,
} from "../nex/web/nex_agent/shared/autoscroll.js";

class FakeTarget {
  constructor() {
    this.listeners = new Map();
  }
  addEventListener(type, listener) {
    if (!this.listeners.has(type)) this.listeners.set(type, new Set());
    this.listeners.get(type).add(listener);
  }
  removeEventListener(type, listener) {
    this.listeners.get(type)?.delete(listener);
  }
  dispatch(type, event = {}) {
    for (const listener of [...(this.listeners.get(type) || [])]) listener(event);
  }
  listenerCount() {
    let total = 0;
    for (const set of this.listeners.values()) total += set.size;
    return total;
  }
}

class FakeScroller extends FakeTarget {
  constructor({ scrollHeight = 1000, clientHeight = 300, scrollTop = 0 } = {}) {
    super();
    this.scrollHeight = scrollHeight;
    this.clientHeight = clientHeight;
    this.scrollTop = scrollTop;
  }
}

function fakeButton() {
  const button = new FakeTarget();
  button.hidden = true;
  return button;
}

// Pure geometry helpers.
{
  const metrics = { scrollTop: 680, scrollHeight: 1000, clientHeight: 300 };
  assert.equal(distanceFromBottom(metrics), 20);
  assert.equal(isNearBottom(metrics), true);
  assert.equal(isNearBottom(metrics, 8), false);
  assert.equal(shouldShowBadge(true, metrics), false);
  assert.equal(shouldShowBadge(false, metrics), false);
  assert.equal(shouldShowBadge(false, { ...metrics, scrollTop: 200 }), true);
  assert.equal(shouldShowBadge(false, { scrollTop: 0, scrollHeight: 200, clientHeight: 300 }), false);
  assert.equal(scrollMetrics({ scrollTop: "10", scrollHeight: 50, clientHeight: 20 }).scrollTop, 10);
  assert.equal(DEFAULT_BOTTOM_THRESHOLD, 28);
}

// Sticky follows bottom by default; programmatic scroll events do not disable it.
{
  const scroller = new FakeScroller();
  const button = fakeButton();
  const ctrl = createAutoScrollController({ scroller, button });
  assert.equal(ctrl.isSticky(), true);
  ctrl.afterRender();
  assert.equal(scroller.scrollTop, 700);
  assert.equal(button.hidden, true);
  scroller.dispatch("scroll");
  assert.equal(ctrl.isSticky(), true);
  // New content grows: sticky keeps following the bottom.
  scroller.scrollHeight = 1300;
  ctrl.afterRender();
  assert.equal(scroller.scrollTop, 1000);
  assert.equal(ctrl.isSticky(), true);
  ctrl.dispose();
  assert.equal(scroller.listenerCount(), 0);
  assert.equal(button.listenerCount(), 0);
}

// User scroll up disables sticky and shows badge; updates preserve position.
{
  const scroller = new FakeScroller();
  const button = fakeButton();
  const ctrl = createAutoScrollController({ scroller, button });
  ctrl.afterRender();
  assert.equal(scroller.scrollTop, 700);
  scroller.scrollTop = 300;
  scroller.dispatch("scroll");
  assert.equal(ctrl.isSticky(), false);
  assert.equal(button.hidden, false);
  const snapshot = ctrl.capture();
  assert.equal(snapshot.sticky, false);
  scroller.scrollHeight = 1400; // stream grows below the viewport
  ctrl.afterRender(snapshot);
  assert.equal(scroller.scrollTop, 300);
  assert.equal(button.hidden, false);
  scroller.dispatch("scroll"); // restore scroll event at same position
  assert.equal(ctrl.isSticky(), false);
  ctrl.dispose();
}

// Wheel up / touch move up immediately pause, even before the scroll event.
{
  const scroller = new FakeScroller();
  const button = fakeButton();
  const ctrl = createAutoScrollController({ scroller, button });
  ctrl.afterRender();
  scroller.dispatch("wheel", { deltaY: -120 });
  assert.equal(ctrl.isSticky(), false);
  ctrl.setSticky(true);
  scroller.dispatch("touchstart", { touches: [{ clientY: 100 }] });
  scroller.dispatch("touchmove", { touches: [{ clientY: 140 }] });
  assert.equal(ctrl.isSticky(), false);
  scroller.dispatch("touchend");
  ctrl.dispose();
}

// Clicking the badge jumps to bottom, re-enables sticky and hides it.
{
  const scroller = new FakeScroller();
  const button = fakeButton();
  const ctrl = createAutoScrollController({ scroller, button });
  ctrl.afterRender();
  scroller.scrollTop = 100;
  scroller.dispatch("scroll");
  assert.equal(button.hidden, false);
  button.dispatch("click");
  assert.equal(scroller.scrollTop, 700);
  assert.equal(ctrl.isSticky(), true);
  assert.equal(button.hidden, true);
  // Manual scroll back to bottom also re-enables sticky.
  scroller.scrollTop = 100;
  scroller.dispatch("scroll");
  assert.equal(ctrl.isSticky(), false);
  scroller.scrollTop = 700;
  scroller.dispatch("scroll");
  assert.equal(ctrl.isSticky(), true);
  assert.equal(button.hidden, true);
  ctrl.dispose();
}

// History rebuild restoration and reset.
{
  const scroller = new FakeScroller();
  const button = fakeButton();
  const ctrl = createAutoScrollController({ scroller, button });
  ctrl.afterRender();
  scroller.scrollTop = 250;
  scroller.dispatch("scroll");
  const snapshot = ctrl.capture();
  // Simulate replaceChildren resetting scrollTop to zero.
  scroller.scrollTop = 0;
  ctrl.afterRender(snapshot);
  assert.equal(scroller.scrollTop, 250);
  assert.equal(ctrl.isSticky(), false);
  ctrl.reset();
  assert.equal(ctrl.isSticky(), true);
  assert.equal(button.hidden, true);
  ctrl.afterRender();
  assert.equal(scroller.scrollTop, 700);
  ctrl.dispose();
}

// PRD-034: programmatic offset scroll preserves requested sticky state.
{
  const scroller = new FakeScroller({ scrollHeight: 1000, clientHeight: 300, scrollTop: 700 });
  const button = fakeButton();
  const ctrl = createAutoScrollController({ scroller, button });
  ctrl.scrollToOffset(200, { stick: false });
  assert.equal(scroller.scrollTop, 200);
  assert.equal(ctrl.isSticky(), false);
  scroller.dispatch("scroll");
  assert.equal(ctrl.isSticky(), false);
  ctrl.scrollToOffset(700, { stick: true });
  assert.equal(scroller.scrollTop, 700);
  assert.equal(ctrl.isSticky(), true);
  scroller.dispatch("scroll");
  assert.equal(ctrl.isSticky(), true);
  ctrl.dispose();
}

// Hidden scroller (display:none): keep sticky state and snap back on return.
{
  const scroller = new FakeScroller({ scrollHeight: 1000, clientHeight: 300, scrollTop: 700 });
  const button = fakeButton();
  const ctrl = createAutoScrollController({ scroller, button });
  ctrl.afterRender();
  scroller.clientHeight = 0;
  scroller.scrollHeight = 0;
  scroller.scrollTop = 0;
  scroller.dispatch("scroll");
  ctrl.afterRender();
  assert.equal(ctrl.isSticky(), true);
  assert.equal(scroller.scrollTop, 0);
  // Re-show with content grown while hidden: stale scroll event must not pause sticky.
  scroller.clientHeight = 300;
  scroller.scrollHeight = 1600;
  scroller.scrollTop = 700;
  scroller.dispatch("scroll");
  assert.equal(ctrl.isSticky(), true);
  assert.equal(scroller.scrollTop, 1300);
  assert.equal(button.hidden, true);
  ctrl.dispose();
}

// Hidden scroller while paused: keep absolute scroll position and badge state.
{
  const scroller = new FakeScroller({ scrollHeight: 1000, clientHeight: 300, scrollTop: 700 });
  const button = fakeButton();
  const ctrl = createAutoScrollController({ scroller, button });
  ctrl.afterRender();
  scroller.scrollTop = 250;
  scroller.dispatch("scroll");
  assert.equal(ctrl.isSticky(), false);
  scroller.clientHeight = 0;
  scroller.scrollHeight = 0;
  scroller.scrollTop = 0;
  ctrl.afterRender();
  assert.equal(ctrl.isSticky(), false);
  scroller.clientHeight = 300;
  scroller.scrollHeight = 1400;
  scroller.scrollTop = 250;
  scroller.dispatch("scroll");
  assert.equal(ctrl.isSticky(), false);
  assert.equal(scroller.scrollTop, 250);
  assert.equal(button.hidden, false);
  ctrl.dispose();
}

// Chat badge gating: only show when explicitly enabled (active generation).
{
  const scroller = new FakeScroller({ scrollHeight: 1000, clientHeight: 300, scrollTop: 700 });
  const button = fakeButton();
  const ctrl = createAutoScrollController({ scroller, button });
  ctrl.afterRender();
  scroller.scrollTop = 100;
  scroller.dispatch("scroll");
  assert.equal(ctrl.isSticky(), false);
  assert.equal(button.hidden, false);
  ctrl.setBadgeEnabled(false);
  assert.equal(button.hidden, true);
  scroller.scrollTop = 700;
  scroller.dispatch("scroll");
  scroller.scrollTop = 100;
  scroller.dispatch("scroll");
  assert.equal(ctrl.isSticky(), false);
  assert.equal(button.hidden, true);
  ctrl.setBadgeEnabled(true);
  assert.equal(button.hidden, false);
  ctrl.setBadgeEnabled(false);
  assert.equal(button.hidden, true);
  ctrl.dispose();
}

console.log("autoscroll helper tests OK");
