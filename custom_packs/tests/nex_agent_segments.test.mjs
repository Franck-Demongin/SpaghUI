import assert from "node:assert/strict";
import {
  displaySegments,
  hasExplicitSegments,
  segmentThinkingKey,
  segmentsSignature,
  lastContentIndex,
  reconcileSegmentNodes,
} from "../nex/web/nex_agent/shared/segments.js";

// Explicit segments keep order and ignore invalid/empty entries.
{
  const source = {
    segments: [
      { type: "reasoning", text: "think A" },
      { type: "content", text: "partial A" },
      { type: "tool", text: "ignored" },
      { type: "content", text: "" },
      { type: "reasoning", text: "think B" },
      { type: "content", text: "final B" },
    ],
  };
  assert.equal(hasExplicitSegments(source), true);
  assert.deepEqual(displaySegments(source, { fallbackContent: "fallback" }), [
    { type: "reasoning", text: "think A" },
    { type: "content", text: "partial A" },
    { type: "reasoning", text: "think B" },
    { type: "content", text: "final B" },
  ]);
  assert.equal(lastContentIndex(displaySegments(source)), 3);
}

// Legacy messages without segments fall back to one reasoning + one content.
{
  const legacy = { role: "assistant", reasoning: "old think", content: "old answer" };
  assert.equal(hasExplicitSegments(legacy), false);
  assert.deepEqual(displaySegments(legacy, { fallbackContent: "old answer" }), [
    { type: "reasoning", text: "old think" },
    { type: "content", text: "old answer" },
  ]);
  // Empty legacy content still yields a content block (preserves old footer/stats).
  assert.deepEqual(displaySegments({ content: "" }, { fallbackContent: "" }), [
    { type: "content", text: "" },
  ]);
  // Live fallback uses the provided placeholder.
  assert.deepEqual(displaySegments({ reasoning: "" }, { fallbackContent: "…" }), [
    { type: "content", text: "…" },
  ]);
}

// Segment keys keep legacy keys stable and index explicit segments.
{
  assert.equal(segmentThinkingKey("history:s:0", 0, false), "history:s:0");
  assert.equal(segmentThinkingKey("history:s:0", 2, true), "history:s:0:s2");
  assert.equal(segmentThinkingKey("live:t1", 1, true), "live:t1:s1");
}

// Signature changes when segment order/content changes; last content works.
{
  const a = [{ type: "reasoning", text: "a" }, { type: "content", text: "b" }];
  const b = [{ type: "content", text: "b" }, { type: "reasoning", text: "a" }];
  assert.notEqual(segmentsSignature(a), segmentsSignature(b));
  assert.equal(lastContentIndex([{ type: "reasoning", text: "only" }]), -1);
}

console.log("segments helper tests OK");

// Live reconciliation keeps same-type nodes in place and appends new segments.
{
  const parent = { removed: [], children: [] };
  const makeNode = (label) => ({
    label,
    remove() { parent.removed.push(label); },
  });
  const calls = [];
  const nodes = [{ type: "reasoning", el: makeNode("r0"), text: "a" }];
  const next = reconcileSegmentNodes(nodes, [
    { type: "reasoning", text: "ab" },
    { type: "content", text: "c" },
  ], {
    create(segment) {
      calls.push(`create:${segment.type}:${segment.text}`);
      return { type: segment.type, el: makeNode(`${segment.type}:${segment.text}`), text: segment.text };
    },
    update(entry, segment) {
      calls.push(`update:${entry.type}:${segment.text}`);
      entry.text = segment.text;
    },
  });
  assert.equal(next.length, 2);
  assert.equal(next[0].el.label, "r0");
  assert.equal(next[0].text, "ab");
  assert.deepEqual(calls, ["update:reasoning:ab", "create:content:c"]);
  // Type change removes trailing stale nodes and creates new ones.
  const shrunk = reconcileSegmentNodes(next, [{ type: "content", text: "new" }], {
    create(segment) {
      return { type: segment.type, el: makeNode(segment.text), text: segment.text };
    },
    update() { throw new Error("must not update mismatched type"); },
  });
  assert.equal(shrunk.length, 1);
  assert.equal(shrunk[0].type, "content");
  assert.deepEqual(parent.removed, ["content:c", "r0"]);
}
