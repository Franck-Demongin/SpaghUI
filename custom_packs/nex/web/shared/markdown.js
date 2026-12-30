// Incremental, dependency-free Markdown parser/renderer for nexAgent messages.
// Rendering uses DOM APIs (textContent / createElement), never innerHTML of
// model content; raw HTML is displayed as literal text. Incomplete constructs
// stay in a pending buffer (rendered as escaped text) until closed, or are
// flushed as literal/code text when `final` is true.

const UNSAFE_CONTROL = /[\u0000-\u001f\u007f]/;
const SAFE_SCHEME = /^(https?:|mailto:)/i;

export function isSafeLink(raw) {
  const value = String(raw ?? "").trim();
  if (!value || UNSAFE_CONTROL.test(value) || /[\s<>]/.test(value)) return false;
  return SAFE_SCHEME.test(value);
}

function pushText(tokens, text) {
  if (!text) return;
  const last = tokens[tokens.length - 1];
  if (last && last.type === "text") last.text += text;
  else tokens.push({ type: "text", text });
}

function findClose(text, delimiter, from) {
  let index = text.indexOf(delimiter, from);
  while (index !== -1) {
    if (delimiter === "*" || delimiter === "_") {
      // Do not close on a longer run of the same delimiter.
      const before = text[index - 1];
      const after = text[index + 1];
      if (before === delimiter || after === delimiter) {
        index = text.indexOf(delimiter, index + 1);
        continue;
      }
    }
    return index;
  }
  return -1;
}

const ESCAPABLE = new Set("\\`*_{}[]()#+-.!>|~".split(""));

export function parseInline(input) {
  const text = String(input ?? "");
  const tokens = [];
  let i = 0;
  while (i < text.length) {
    const ch = text[i];
    if (ch === "\n") {
      tokens.push({ type: "br" });
      i += 1;
      continue;
    }
    if (ch === "\\" && i + 1 < text.length && ESCAPABLE.has(text[i + 1])) {
      pushText(tokens, text[i + 1]);
      i += 2;
      continue;
    }
    if (ch === "`") {
      let run = 1;
      while (text[i + run] === "`") run += 1;
      const fence = "`".repeat(run);
      const close = text.indexOf(fence, i + run);
      if (close !== -1) {
        let code = text.slice(i + run, close).replace(/\n/g, " ");
        if (code.length >= 2 && code.startsWith(" ") && code.endsWith(" ") && code.trim()) {
          code = code.slice(1, -1);
        }
        tokens.push({ type: "code", text: code });
        i = close + run;
        continue;
      }
      pushText(tokens, fence);
      i += run;
      continue;
    }
    if (ch === "[" || ch === "!") {
      const start = ch === "!" && text[i + 1] === "[" ? i + 1 : i;
      const slice = text.slice(start);
      const link = /^\[([^\]]+)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)/.exec(slice);
      if (link) {
        const [raw, label, href, title] = link;
        if (ch !== "!" && isSafeLink(href)) {
          tokens.push({
            type: "link",
            href: href.trim(),
            title: title || "",
            children: parseInline(label),
          });
          i = start + raw.length;
          continue;
        }
        if (ch === "!" && isSafeLink(href)) {
          // Images are intentionally not loaded: render as a safe link to the image.
          tokens.push({
            type: "link",
            href: href.trim(),
            title: title || "",
            children: [{ type: "text", text: label || "image" }],
          });
          i = start + raw.length;
          continue;
        }
        if (/^\[[^\]]*\]\([^)]*$/.test(text.slice(start))) {
          pushText(tokens, text.slice(i));
          break;
        }
        pushText(tokens, ch);
        i += 1;
        continue;
      }
      if (/^\[[^\]]*\]\([^)]*$/.test(text.slice(start))) {
        pushText(tokens, text.slice(i));
        break;
      }
      pushText(tokens, ch);
      i += 1;
      continue;
    }
    if (ch === "<") {
      const auto = /^<((?:https?:\/\/|mailto:)[^>\s]+)>/i.exec(text.slice(i));
      if (auto && isSafeLink(auto[1])) {
        tokens.push({
          type: "link",
          href: auto[1].trim(),
          title: "",
          children: [{ type: "text", text: auto[1] }],
        });
        i += auto[0].length;
        continue;
      }
      pushText(tokens, ch);
      i += 1;
      continue;
    }
    if (ch === "h" || ch === "H") {
      const bare = /^https?:\/\/[^\s<>()]+/i.exec(text.slice(i));
      if (bare) {
        let raw = bare[0];
        let trailing = "";
        while (/[.,;:!?]$/.test(raw)) {
          trailing = raw.slice(-1) + trailing;
          raw = raw.slice(0, -1);
        }
        if (isSafeLink(raw)) {
          tokens.push({
            type: "link",
            href: raw,
            title: "",
            children: [{ type: "text", text: raw }],
          });
          if (trailing) pushText(tokens, trailing);
          i += bare[0].length;
          continue;
        }
      }
    }
    const delimiters = [
      ["**", "strong"], ["__", "strong"], ["~~", "del"],
      ["*", "em"], ["_", "em"],
    ];
    let matched = false;
    for (const [delimiter, type] of delimiters) {
      if (!text.startsWith(delimiter, i)) continue;
      // Avoid single * / _ consuming part of a ** / __ / ~~ run.
      if (delimiter.length === 1 && text.startsWith(delimiter + delimiter, i)) continue;
      const close = findClose(text, delimiter, i + delimiter.length);
      if (close !== -1 && close > i + delimiter.length) {
        const inner = text.slice(i + delimiter.length, close);
        if (inner && !/^\s+$/.test(inner)) {
          tokens.push({ type, children: parseInline(inner) });
          i = close + delimiter.length;
          matched = true;
          break;
        }
      }
      // Incomplete/no closing delimiter: keep literal (streaming-safe).
      pushText(tokens, delimiter);
      i += delimiter.length;
      matched = true;
      break;
    }
    if (matched) continue;
    pushText(tokens, ch);
    i += 1;
  }
  return tokens;
}

function matchFence(line) {
  return /^ {0,3}(`{3,}|~{3,})[ \t]*([A-Za-z0-9_+.#-]*)[ \t]*$/.exec(line);
}

function isFenceClose(line, markerChar, minLength) {
  const m = /^ {0,3}(`{3,}|~{3,})[ \t]*$/.exec(line);
  return Boolean(m && m[1][0] === markerChar && m[1].length >= minLength);
}

function matchList(line) {
  const m = /^([ \t]*)([-+*]|\d+[.)])[ \t]+(.*)$/.exec(line);
  if (!m) return null;
  return {
    indent: m[1].replace(/\t/g, "    ").length,
    ordered: /\d/.test(m[2]),
    text: m[3],
  };
}

function splitTableRow(line) {
  let text = line.trim();
  if (text.startsWith("|")) text = text.slice(1);
  if (text.endsWith("|") && !text.endsWith("\\|")) text = text.slice(0, -1);
  const cells = [];
  let current = "";
  let escaped = false;
  for (const ch of text) {
    if (escaped) {
      current += ch;
      escaped = false;
      continue;
    }
    if (ch === "\\") {
      current += ch;
      escaped = true;
      continue;
    }
    if (ch === "|") {
      cells.push(current.trim());
      current = "";
    } else current += ch;
  }
  cells.push(current.trim());
  return cells;
}

function isTableSeparator(line) {
  if (!line.includes("-")) return false;
  const cells = splitTableRow(line);
  return cells.length > 0 && cells.every(cell => /^:?-{3,}:?$/.test(cell));
}

function isBlockStart(lines, index) {
  const line = lines[index] ?? "";
  return Boolean(
    matchFence(line) ||
    /^ {0,3}#{1,6}[ \t]+/.test(line) ||
    /^ {0,3}>/.test(line) ||
    /^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$/.test(line) ||
    matchList(line) ||
    (line.includes("|") && isTableSeparator(lines[index + 1] ?? ""))
  );
}

function parseList(lines, start) {
  const first = matchList(lines[start]);
  const baseIndent = first.indent;
  const ordered = first.ordered;
  const items = [];
  let i = start;
  while (i < lines.length) {
    const item = matchList(lines[i]);
    if (!item) break;
    if (item.indent < baseIndent) break;
    if (item.indent > baseIndent) {
      if (!items.length) break;
      const [nested, next] = parseList(lines, i);
      items[items.length - 1].children.push(nested);
      i = next;
      continue;
    }
    if (item.ordered !== ordered) break;
    items.push({ text: item.text, children: [] });
    i += 1;
    while (i < lines.length && lines[i].trim() && !matchList(lines[i])
           && (lines[i].match(/^[ \t]*/)[0].replace(/\t/g, "    ").length > baseIndent)) {
      items[items.length - 1].text += "\n" + lines[i].trim();
      i += 1;
    }
  }
  return [{
    type: "list",
    ordered,
    items: items.map(item => ({
      inline: parseInline(item.text),
      children: item.children,
    })),
  }, i];
}

function parseBlockLines(lines, { final = false } = {}) {
  const blocks = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) {
      i += 1;
      continue;
    }
    const fence = matchFence(line);
    if (fence) {
      const marker = fence[1];
      let j = i + 1;
      let closed = false;
      while (j < lines.length) {
        if (isFenceClose(lines[j], marker[0], marker.length)) {
          closed = true;
          break;
        }
        j += 1;
      }
      if (closed || final) {
        const content = lines.slice(i + 1, closed ? j : lines.length).join("\n");
        blocks.push({ type: "code_block", lang: fence[2] || "", text: content });
        i = closed ? j + 1 : lines.length;
        continue;
      }
      blocks.push({ type: "pending", text: lines.slice(i).join("\n") });
      break;
    }
    const heading = /^ {0,3}(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$/.exec(line);
    if (heading) {
      blocks.push({
        type: "heading",
        level: heading[1].length,
        inline: parseInline(heading[2]),
      });
      i += 1;
      continue;
    }
    if (/^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$/.test(line)) {
      blocks.push({ type: "hr" });
      i += 1;
      continue;
    }
    if (/^ {0,3}>/.test(line)) {
      const inner = [];
      while (i < lines.length && /^ {0,3}>/.test(lines[i])) {
        inner.push(lines[i].replace(/^ {0,3}>[ \t]?/, ""));
        i += 1;
      }
      blocks.push({ type: "blockquote", blocks: parseBlockLines(inner, { final: true }) });
      continue;
    }
    if (matchList(line)) {
      const [list, next] = parseList(lines, i);
      blocks.push(list);
      i = next;
      continue;
    }
    if (line.includes("|") && isTableSeparator(lines[i + 1] ?? "")) {
      const headers = splitTableRow(line).map(cell => parseInline(cell));
      i += 2;
      const rows = [];
      while (i < lines.length && lines[i].trim() && lines[i].includes("|")
             && !isBlockStart(lines, i)) {
        rows.push(splitTableRow(lines[i]).map(cell => parseInline(cell)));
        i += 1;
      }
      blocks.push({ type: "table", headers, rows });
      continue;
    }
    const paragraph = [line];
    i += 1;
    while (i < lines.length && lines[i].trim() && !isBlockStart(lines, i)) {
      paragraph.push(lines[i]);
      i += 1;
    }
    const inline = [];
    paragraph.forEach((part, index) => {
      if (index) inline.push({ type: "br" });
      inline.push(...parseInline(part));
    });
    blocks.push({ type: "paragraph", inline });
  }
  return blocks;
}

function looksLikeBlockStart(line) {
  const text = String(line ?? "");
  return Boolean(
    matchFence(text) ||
    /^ {0,3}#{1,6}(?:[ \t]|$)/.test(text) ||
    /^ {0,3}>/.test(text) ||
    /^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$/.test(text) ||
    matchList(text) ||
    text.trim().startsWith("|")
  );
}

export function parseMarkdown(input, { final = false } = {}) {
  let text = String(input ?? "");
  if (text.startsWith("\ufeff")) text = text.slice(1);
  text = text.replace(/\r\n?/g, "\n");
  const trailingNewline = text.endsWith("\n");
  const lines = text.split("\n");
  if (trailingNewline) lines.pop();
  let pendingTail = null;
  if (!final && !trailingNewline && lines.length) pendingTail = lines.pop();
  const blocks = parseBlockLines(lines, { final });
  if (pendingTail !== null) {
    const last = blocks[blocks.length - 1];
    if (last && last.type === "pending") {
      last.text += "\n" + pendingTail;
    } else if (looksLikeBlockStart(pendingTail)) {
      blocks.push({ type: "pending", text: pendingTail });
    } else if (last && last.type === "paragraph") {
      last.inline.push({ type: "br" }, ...parseInline(pendingTail));
    } else {
      blocks.push({ type: "paragraph", inline: parseInline(pendingTail) });
    }
  }
  return blocks;
}

function make(doc, tag, className) {
  const el = doc.createElement(tag);
  if (className) el.className = className;
  return el;
}

function appendInline(doc, parent, tokens) {
  for (const token of tokens || []) {
    if (token.type === "text") {
      parent.appendChild(doc.createTextNode(token.text));
    } else if (token.type === "br") {
      parent.appendChild(doc.createElement("br"));
    } else if (token.type === "code") {
      const code = doc.createElement("code");
      code.textContent = token.text;
      parent.appendChild(code);
    } else if (token.type === "strong" || token.type === "em" || token.type === "del") {
      const tag = token.type === "strong" ? "strong" : (token.type === "em" ? "em" : "del");
      const el = doc.createElement(tag);
      appendInline(doc, el, token.children);
      parent.appendChild(el);
    } else if (token.type === "link") {
      if (!isSafeLink(token.href)) {
        parent.appendChild(doc.createTextNode(String(token.href || "")));
        continue;
      }
      const a = doc.createElement("a");
      a.setAttribute("href", token.href);
      a.setAttribute("target", "_blank");
      a.setAttribute("rel", "noopener noreferrer");
      if (token.title) a.setAttribute("title", token.title);
      appendInline(doc, a, token.children);
      parent.appendChild(a);
    } else if (token.text) {
      parent.appendChild(doc.createTextNode(token.text));
    }
  }
}

function appendBlocks(doc, parent, blocks) {
  for (const block of blocks || []) {
    if (block.type === "pending") {
      const p = doc.createElement("p");
      p.className = "md-pending";
      p.textContent = block.text;
      parent.appendChild(p);
    } else if (block.type === "paragraph") {
      const p = doc.createElement("p");
      appendInline(doc, p, block.inline);
      parent.appendChild(p);
    } else if (block.type === "heading") {
      const el = doc.createElement(`h${Math.min(6, Math.max(1, block.level || 1))}`);
      appendInline(doc, el, block.inline);
      parent.appendChild(el);
    } else if (block.type === "code_block") {
      const pre = doc.createElement("pre");
      const code = doc.createElement("code");
      const lang = String(block.lang || "");
      if (/^[A-Za-z0-9_+.#-]+$/.test(lang)) code.className = `language-${lang}`;
      code.textContent = block.text;
      pre.appendChild(code);
      parent.appendChild(pre);
    } else if (block.type === "blockquote") {
      const quote = doc.createElement("blockquote");
      appendBlocks(doc, quote, block.blocks);
      parent.appendChild(quote);
    } else if (block.type === "hr") {
      parent.appendChild(doc.createElement("hr"));
    } else if (block.type === "list") {
      const list = doc.createElement(block.ordered ? "ol" : "ul");
      for (const item of block.items || []) {
        const li = doc.createElement("li");
        appendInline(doc, li, item.inline);
        for (const child of item.children || []) appendBlocks(doc, li, [child]);
        list.appendChild(li);
      }
      parent.appendChild(list);
    } else if (block.type === "table") {
      const wrap = doc.createElement("div");
      wrap.className = "md-table-wrap";
      const table = doc.createElement("table");
      const thead = doc.createElement("thead");
      const headRow = doc.createElement("tr");
      for (const cell of block.headers || []) {
        const th = doc.createElement("th");
        appendInline(doc, th, cell);
        headRow.appendChild(th);
      }
      thead.appendChild(headRow);
      const tbody = doc.createElement("tbody");
      for (const row of block.rows || []) {
        const tr = doc.createElement("tr");
        const max = Math.max((block.headers || []).length, row.length);
        for (let index = 0; index < max; index += 1) {
          const td = doc.createElement("td");
          appendInline(doc, td, row[index] || []);
          tr.appendChild(td);
        }
        tbody.appendChild(tr);
      }
      table.append(thead, tbody);
      wrap.appendChild(table);
      parent.appendChild(wrap);
    }
  }
}

export function renderCodeBlock(container, text, { language = "json", document: doc = null } = {}) {
  if (!container) return container;
  const documentImpl = doc || container.ownerDocument || globalThis.document;
  if (!documentImpl) return container;
  if (typeof container.replaceChildren === "function") container.replaceChildren();
  else while (container.firstChild) container.removeChild(container.firstChild);
  const pre = documentImpl.createElement("pre");
  const code = documentImpl.createElement("code");
  const lang = String(language || "");
  if (/^[A-Za-z0-9_+.#-]+$/.test(lang)) code.className = `language-${lang}`;
  code.textContent = String(text ?? "");
  pre.appendChild(code);
  container.appendChild(pre);
  return container;
}

function looksLikeJsonStart(trimmed) {
  if (trimmed.startsWith("{")) return true;
  if (trimmed === "[") return true;
  if (!trimmed.startsWith("[")) return false;
  // Markdown links ("[label](url)") are not JSON arrays.
  if (/^\[[^\]\n]*\]\(/.test(trimmed)) return false;
  return /^\[\s*(?:\{|\[|"|-?\d|true\b|false\b|null\b|\])/.test(trimmed);
}

// A response is rendered as a JSON code block only when it is itself a JSON
// payload (object/array), regardless of the selected output profile. During
// streaming an unfinished JSON payload keeps the code block; once final, only
// valid JSON qualifies. Conversational answers (including nested JSON code
// blocks) fall back to regular Markdown rendering.
export function shouldRenderAsJson(text, profile = "", final = true) {
  const raw = String(text ?? "");
  const trimmedStart = raw.trimStart();
  if (!trimmedStart) return false;
  if (trimmedStart.startsWith("```") || trimmedStart.startsWith("~~~")) return false;
  const candidate = raw.trim();
  if (!candidate) return false;
  if (candidate[0] !== "{" && candidate[0] !== "[") return false;
  try {
    const parsed = JSON.parse(candidate);
    return parsed !== null && typeof parsed === "object";
  } catch {
    if (final) return false;
    return looksLikeJsonStart(candidate);
  }
}

export function renderAssistantMarkdown(container, text, { final = false, profile = "", document: doc = null } = {}) {
  if (shouldRenderAsJson(text, profile, final)) {
    return renderCodeBlock(container, text, { language: "json", document: doc });
  }
  return renderMarkdown(container, text, { final, document: doc });
}

export function renderMarkdown(container, text, { final = false, document: doc = null } = {}) {
  if (!container) return container;
  const documentImpl = doc || container.ownerDocument || globalThis.document;
  if (!documentImpl) return container;
  const blocks = parseMarkdown(text, { final });
  if (typeof container.replaceChildren === "function") container.replaceChildren();
  else while (container.firstChild) container.removeChild(container.firstChild);
  appendBlocks(documentImpl, container, blocks);
  return container;
}
