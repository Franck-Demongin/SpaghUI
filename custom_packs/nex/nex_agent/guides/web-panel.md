# Custom node web panels

SpaghUI serves panels as **vanilla ES modules**, with no build, no framework
and no external dependency. **Do not use Lit** or `/js/vendor/...`: those files
do not exist in SpaghUI.

## Location and declaration

- File under the pack: `nex_agent_sandbox/web/<project>/index.js`.
- Declaration in `nex_agent_sandbox/<project>/__init__.py`:
  `WEB_MODULES = {"sandbox_<slug>": "<project>/index.js"}` (path relative to the
  pack `web/` folder, no `..`).
- The manager checks that the file is inside `pack/web/` and exists.

## JS contract

```js
export function render(panel, context) {
  const box = document.createElement("div");
  box.textContent = `Value: ${context.getParams?.().value ?? "ok"}`;
  panel.append(box);
  context.onDispose?.(() => { /* clean timers/listeners */ });
}
```

- `panel`: DOM element of the node body where the UI is appended.
- `context.params`: copy of current parameters; `context.getParams()`: fresh
  getter; `context.setParams({...})` / `context.setParam(k, v)`: write parameters
  (undo/history handled by the core).
- `context.resolveParams(fields)`: resolve fields possibly connected to the
  graph (async).
- `context.getInputSource(port)`, `context.isConnected(key)`,
  `context.getGraphSnapshot()`, `context.getEditorState({resolveInputs})`.
- `context.onDispose(fn)`: required to clean timers/listeners/URLs.
- `export const replaceFields = true` if the panel fully replaces the standard
  field display; otherwise default fields remain visible and the panel is
  appended below.
- Relative imports are allowed inside the same `web/<project>/` folder; no
  missing `/js/...` absolute imports, no external/CDN URLs.
- Panels must fit SpaghUI's dark DOM theme (local CSS/classes, no aggressive
  global styles).
