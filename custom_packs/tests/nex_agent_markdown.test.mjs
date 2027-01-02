import assert from "node:assert/strict";
import { parseMarkdown, parseInline, renderMarkdown, renderAssistantMarkdown, shouldRenderAsJson, isSafeLink } from "../nex/web/nex_agent/shared/markdown.js";

function textOf(tokens) {
  return (tokens || []).map(token => {
    if (token.type === "text") return token.text;
    if (token.type === "code") return token.text;
    if (token.type === "br") return "\n";
    if (token.children) return textOf(token.children);
    return "";
  }).join("");
}

// --- Complete blocks ---
{
  const blocks = parseMarkdown("# Title\n\n## Sub\n\nParagraph line 1\nline 2\n");
  assert.equal(blocks[0].type, "heading");
  assert.equal(blocks[0].level, 1);
  assert.equal(blocks[1].level, 2);
  assert.equal(blocks[2].type, "paragraph");
  assert.equal(blocks[2].inline.filter(t => t.type === "br").length, 1);
  const paragraphs = parseMarkdown("First paragraph.\n\nSecond paragraph.\n", { final: true });
  assert.deepEqual(paragraphs.map(block => block.type), ["paragraph", "paragraph"]);
  assert.equal(textOf(paragraphs[0].inline), "First paragraph.");
  assert.equal(textOf(paragraphs[1].inline), "Second paragraph.");
}

// --- Inline formatting ---
{
  const tokens = parseInline("**bold** *em* _alt_ ~~del~~ `code` escaped \\*star\\*");
  const types = tokens.map(t => t.type);
  assert.ok(types.includes("strong"));
  assert.ok(types.includes("em"));
  assert.ok(types.includes("del"));
  assert.ok(types.includes("code"));
  assert.equal(textOf(tokens), "bold em alt del code escaped *star*");
}

// --- Lists, nested list, quote, hr ---
{
  const blocks = parseMarkdown("- one\n  - nested\n- two\n\n1. first\n2. second\n\n> quote\n\n---\n");
  assert.equal(blocks[0].type, "list");
  assert.equal(blocks[0].ordered, false);
  assert.equal(blocks[0].items.length, 2);
  assert.equal(blocks[0].items[0].children[0].type, "list");
  assert.equal(blocks[1].ordered, true);
  assert.equal(blocks[2].type, "blockquote");
  assert.equal(blocks[3].type, "hr");
}

// --- Fenced code + streaming pending fence ---
{
  const closed = parseMarkdown("```js\nconst x = 1;\n```\n", { final: true });
  assert.equal(closed[0].type, "code_block");
  assert.equal(closed[0].lang, "js");
  assert.equal(closed[0].text, "const x = 1;");
  const pending = parseMarkdown("```js\nconst x = 1;", { final: false });
  assert.equal(pending[0].type, "pending");
  assert.match(pending[0].text, /```js/);
  const flushed = parseMarkdown("```js\nconst x = 1;", { final: true });
  assert.equal(flushed[0].type, "code_block");
  assert.equal(flushed[0].text, "const x = 1;");
}

// --- Tables ---
{
  const blocks = parseMarkdown("| A | B |\n| --- | :---: |\n| 1 | **2** |\n");
  assert.equal(blocks[0].type, "table");
  assert.equal(blocks[0].headers.length, 2);
  assert.equal(blocks[0].rows.length, 1);
  assert.equal(blocks[0].rows[0][1][0].type, "strong");
}

// --- Links and unsafe input ---
{
  assert.equal(isSafeLink("https://example.com/x"), true);
  assert.equal(isSafeLink("mailto:a@b.c"), true);
  assert.equal(isSafeLink("javascript:alert(1)"), false);
  assert.equal(isSafeLink("data:text/html,x"), false);
  const safe = parseInline("[site](https://example.com) <https://example.org> https://example.net/path.");
  assert.equal(safe.filter(t => t.type === "link").length, 3);
  const unsafe = parseInline("[bad](javascript:alert(1)) <script>alert(1)</script>");
  assert.equal(unsafe.some(t => t.type === "link"), false);
  assert.match(textOf(unsafe), /javascript:alert\(1\)/);
  assert.match(textOf(unsafe), /<script>/);
}

// --- Streaming inline buffer ---
{
  const open = parseMarkdown("Hello **wor", { final: false });
  assert.equal(open[0].type, "paragraph");
  assert.equal(open[0].inline.some(t => t.type === "strong"), false);
  assert.match(textOf(open[0].inline), /\*\*wor/);
  const done = parseMarkdown("Hello **world**", { final: false });
  assert.equal(done[0].inline.some(t => t.type === "strong"), true);
  const headingPending = parseMarkdown("# Titre", { final: false });
  assert.equal(headingPending[0].type, "pending");
  const headingComplete = parseMarkdown("# Titre\n", { final: false });
  assert.equal(headingComplete[0].type, "heading");
  const incompleteLink = parseMarkdown("See [doc](https://exa", { final: false });
  assert.equal(incompleteLink[0].inline.some(t => t.type === "link"), false);
}

// --- Fake DOM renderer + XSS safety ---
class FakeNode {
  constructor(tag, text = null) {
    this.tagName = tag;
    this.children = [];
    this.attributes = {};
    this.className = "";
    this._text = text;
  }
  appendChild(node) { this.children.push(node); return node; }
  append(...nodes) { for (const node of nodes) this.appendChild(node); }
  replaceChildren(...nodes) { this.children = [...nodes]; }
  setAttribute(key, value) { this.attributes[key] = String(value); }
  get textContent() {
    if (this._text !== null) return this._text;
    return this.children.map(child => child.textContent).join("");
  }
  set textContent(value) { this._text = String(value); this.children = []; }
}
const fakeDocument = {
  createElement: tag => new FakeNode(tag),
  createTextNode: text => new FakeNode("#text", String(text)),
};
function all(nodes, tag) {
  const out = [];
  for (const node of nodes) {
    if (node.tagName === tag) out.push(node);
    if (node.children) out.push(...all(node.children, tag));
  }
  return out;
}
{
  const root = new FakeNode("div");
  renderMarkdown(root, "# Hi\n\n**bold** [ok](https://example.com) [bad](javascript:alert(1))\n\n<script>alert(1)</script>\n\n```js\nalert(1)\n```\n", { final: true, document: fakeDocument });
  assert.equal(all(root.children, "h1").length, 1);
  assert.equal(all(root.children, "strong").length, 1);
  assert.equal(all(root.children, "script").length, 0);
  assert.equal(all(root.children, "code").some(node => node.className === "language-js"), true);
  const anchors = all(root.children, "a");
  assert.equal(anchors.length, 1);
  assert.equal(anchors[0].attributes.href, "https://example.com");
  assert.equal(anchors[0].attributes.rel, "noopener noreferrer");
  assert.equal(anchors[0].attributes.target, "_blank");
  assert.match(root.textContent, /<script>/);
  assert.match(root.textContent, /javascript:alert\(1\)/);
}

// --- Raw JSON responses (Ideogram / FIBO / raw object) ---
{
  assert.equal(shouldRenderAsJson('{"a": 1}', "text"), true);
  assert.equal(shouldRenderAsJson('  [1, 2]', "text"), true);
  assert.equal(shouldRenderAsJson('```json\n{"a": 1}\n```', "ideogram46_json"), false);
  assert.equal(shouldRenderAsJson('Here is the prompt', "ideogram46_json"), false);
  assert.equal(shouldRenderAsJson('{"a": 1}', "ideogram46_json"), true);
  assert.equal(shouldRenderAsJson('{\n  "short_description": "chat",\n  "text_render": "x"\n}', "fibo2_vgl"), true);
  assert.equal(shouldRenderAsJson('[link](https://example.com)', "text"), false);
  assert.equal(shouldRenderAsJson('{"a": 1} trailing prose', "fibo2_vgl"), false);
  assert.equal(shouldRenderAsJson('Explication :\n\n```json\n{"a": 1}\n```', "ideogram46_json"), false);
  assert.equal(shouldRenderAsJson('{"incomplete": ', "fibo2_vgl", false), true);
  assert.equal(shouldRenderAsJson('{"incomplete": ', "fibo2_vgl", true), false);
  const raw = '{\n  "high_level_description": "a_b * c",\n  "nested": {"k_1": true}\n}';
  const root = new FakeNode("div");
  renderAssistantMarkdown(root, raw, { final: true, profile: "ideogram46_json", document: fakeDocument });
  assert.equal(all(root.children, "pre").length, 1);
  assert.equal(all(root.children, "pre")[0].children[0].className, "language-json");
  assert.equal(all(root.children, "em").length, 0);
  assert.equal(all(root.children, "strong").length, 0);
  assert.equal(all(root.children, "a").length, 0);
  assert.equal(root.children[0].children[0].textContent, raw);
  const partial = new FakeNode("div");
  renderAssistantMarkdown(partial, '{"high_level_description": "a_b', { final: false, profile: "fibo2_vgl", document: fakeDocument });
  assert.equal(all(partial.children, "pre").length, 1);
  assert.equal(partial.children[0].children[0].textContent, '{"high_level_description": "a_b');
  const fenced = new FakeNode("div");
  renderAssistantMarkdown(fenced, '```json\n{"a": 1}\n```', { final: true, profile: "ideogram46_json", document: fakeDocument });
  assert.equal(all(fenced.children, "pre").length, 1);
  assert.equal(fenced.children[0].children[0].textContent, '{"a": 1}');
  // JSON profile: conversational answer with a nested JSON code block stays Markdown.
  const mixed = new FakeNode("div");
  const mixedText = 'Voici une réponse conversationnelle.\n\n```json\n{"a": 1}\n```';
  renderAssistantMarkdown(mixed, mixedText, { final: true, profile: "fibo2_vgl", document: fakeDocument });
  assert.equal(all(mixed.children, "pre").length, 1);
  assert.equal(all(mixed.children, "pre")[0].children[0].textContent, '{"a": 1}');
  assert.match(mixed.textContent, /Voici une réponse conversationnelle\./);
  // JSON profile: a real JSON payload keeps the raw JSON code block.
  const payload = new FakeNode("div");
  renderAssistantMarkdown(payload, '{"short_description": "chat"}', { final: true, profile: "fibo2_vgl", document: fakeDocument });
  assert.equal(all(payload.children, "pre").length, 1);
  assert.equal(payload.children[0].children[0].textContent, '{"short_description": "chat"}');
}

console.log("markdown parser tests OK");
