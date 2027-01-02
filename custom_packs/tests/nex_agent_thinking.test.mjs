import assert from "node:assert/strict";
import { createThinkingAccordion, updateThinkingAccordion } from "../nex/web/nex_agent/shared/thinking.js";

class FakeNode {
  constructor(tag) {
    this.tagName = tag;
    this.children = [];
    this.className = "";
    this.dataset = {};
    this.attributes = {};
    this.listeners = {};
    this.open = false;
    this._text = "";
    this.scrollTop = 0;
    this.scrollHeight = 120;
  }
  append(...nodes) { this.children.push(...nodes); }
  appendChild(node) { this.children.push(node); return node; }
  addEventListener(type, listener) { (this.listeners[type] ||= []).push(listener); }
  dispatch(type) { for (const listener of this.listeners[type] || []) listener({ type }); }
  setAttribute(key, value) { this.attributes[key] = String(value); }
  querySelector(selector) {
    const className = selector.startsWith(".") ? selector.slice(1) : "";
    const visit = node => {
      if (!node) return null;
      if (className && String(node.className || "").split(/\s+/).includes(className)) return node;
      for (const child of node.children || []) {
        const found = visit(child);
        if (found) return found;
      }
      return null;
    };
    return visit(this);
  }
  get textContent() {
    if (this._text) return this._text;
    return this.children.map(child => child.textContent).join("");
  }
  set textContent(value) {
    this._text = String(value);
    this.children = [];
  }
}
const fakeDocument = {
  createElement: tag => new FakeNode(tag),
};

{
  const details = createThinkingAccordion({
    key: "history:s1:0",
    text: "<script>alert(1)</script>",
    document: fakeDocument,
  });
  assert.equal(details.tagName, "details");
  assert.equal(details.className, "nxa-cot");
  assert.equal(details.dataset.thinkingKey, "history:s1:0");
  assert.equal(details.open, false);
  assert.equal(details.children.length, 2);
  assert.equal(details.children[0].tagName, "summary");
  assert.equal(details.children[0].textContent, "Thinking");
  assert.equal(details.children[1].tagName, "div");
  assert.equal(details.children[1].className, "nxa-cot-body");
  assert.equal(details.children[1].textContent, "<script>alert(1)</script>");
  assert.equal(details.querySelector(".nxa-cot-body"), details.children[1]);
}

{
  const openKeys = new Set(["live:t1"]);
  const details = createThinkingAccordion({
    key: "live:t1",
    text: "step 1",
    open: openKeys.has("live:t1"),
    onToggle: open => {
      if (open) openKeys.add("live:t1");
      else openKeys.delete("live:t1");
    },
    document: fakeDocument,
  });
  assert.equal(details.open, true);
  details.open = false;
  details.dispatch("toggle");
  assert.equal(openKeys.has("live:t1"), false);
  details.open = true;
  details.dispatch("toggle");
  assert.equal(openKeys.has("live:t1"), true);
  // Summary click records the intended state synchronously (before toggle event).
  details.open = false;
  details.children[0].dispatch("click");
  assert.equal(openKeys.has("live:t1"), true);
  details.open = true; // browser default activation toggles details after click handler
  details.dispatch("toggle"); // toggle event arrives late and stays idempotent
  assert.equal(openKeys.has("live:t1"), true);
  updateThinkingAccordion(details, "step 1\nstep 2");
  assert.equal(details.querySelector(".nxa-cot-body").textContent, "step 1\nstep 2");
  assert.equal(details.open, true);
  assert.equal(details.querySelector(".nxa-cot-body").scrollTop, 120);
}

console.log("thinking accordion tests OK");
