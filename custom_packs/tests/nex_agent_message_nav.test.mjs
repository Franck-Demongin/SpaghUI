// Node helper tests for shared/message-nav.js (PRD-034 T01).
import assert from "node:assert/strict";
import {
  MESSAGE_ANCHOR_SELECTOR,
  collectMessageAnchors,
  messageNavState,
  messageAnchorScrollTop,
  messageBottomScrollTop,
} from "../nex/web/nex_agent/shared/message-nav.js";

const rect = (top) => ({ top });
const anchor = top => ({ isConnected: true, getClientRects: () => [{ top }], getBoundingClientRect: () => rect(top) });
const scroller = ({ scrollTop = 0, scrollHeight = 1000, clientHeight = 300, top = 100 } = {}) => ({
  scrollTop, scrollHeight, clientHeight,
  querySelectorAll: () => [anchor(top + 0 - scrollTop), anchor(top + 200 - scrollTop), anchor(top + 500 - scrollTop)],
  getBoundingClientRect: () => rect(100),
});
// Anchor tops in content coordinates = 0, 200, 500.

const anchors = [anchor(100), anchor(300), anchor(600)];
// top viewport = 100; current scrollTop 0 -> anchor top offsets 0,200,500.
const base = { scrollTop: 0, scrollHeight: 1200, clientHeight: 300, getBoundingClientRect: () => rect(100) };
let state = messageNavState(anchors, base, 8);
assert.equal(state.count, 3);
assert.equal(state.index, 0);
assert.equal(state.visible, true);
assert.equal(state.atTop, true);
assert.equal(state.firstDisabled, true);
assert.equal(state.prevDisabled, true);
assert.equal(state.nextDisabled, false);
assert.equal(state.lastDisabled, false);

const anchorsAt220 = [anchor(-120), anchor(-20), anchor(380)];
state = messageNavState(anchorsAt220, { ...base, scrollTop: 220 }, 8);
assert.equal(state.index, 1);
assert.equal(state.prevDisabled, false);
assert.equal(state.nextDisabled, false);
assert.equal(state.firstDisabled, false);

state = messageNavState(anchors, { ...base, scrollTop: 900, scrollHeight: 1200, clientHeight: 300 }, 8);
assert.equal(state.atBottom, true);
assert.equal(state.index, 2);
assert.equal(state.nextDisabled, true);
assert.equal(state.lastDisabled, true);

state = messageNavState(anchors, { ...base, scrollHeight: 300, clientHeight: 300 }, 8);
assert.equal(state.visible, false);
assert.equal(state.scrollable, false);
assert.equal(state.lastDisabled, true);
assert.equal(messageNavState([anchors[0]], base).visible, false);

assert.equal(messageAnchorScrollTop({ ...base, scrollTop: 100 }, anchors[1], 8), 292);
assert.equal(messageAnchorScrollTop({ ...base, scrollTop: 100 }, anchors[0], 8), 92);
assert.equal(messageAnchorScrollTop({ ...base, scrollTop: 900 }, anchors[2], 8), 900);
assert.equal(messageBottomScrollTop(base), 900);

let seenSelector = "";
const collected = collectMessageAnchors({ querySelectorAll: selector => {
  seenSelector = selector;
  return [
    { isConnected: true, getClientRects: () => [{}] },
    { isConnected: false, getClientRects: () => [{}] },
    { isConnected: true, getClientRects: () => [] },
  ];
} });
assert.equal(collected.length, 1);
assert.equal(seenSelector, ".nxa-user-turn");
assert.equal(MESSAGE_ANCHOR_SELECTOR, ".nxa-user-turn");
console.log("message nav helper tests OK");
