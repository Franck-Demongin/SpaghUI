# Examples and known pitfalls

## Where to look

- Real `nex` pack (runtime `data/custom_nodes/nex/`, dev source
  `custom_packs/nex/`):
  - `nex/nex_loader/__init__.py`: simple image node with `process` and
    `node_context.save`, panel `web/nex_loader/index.js` (vanilla);
  - `nex/nex_ksampler/__init__.py`: heavier node, fields/ports example;
  - `nex/nex_agent/__init__.py` + `routes.py` + `web/nex_agent/index.js`:
    advanced routes and modal panel example (do not copy as-is for a simple
    node).
- Existing sandbox projects in `data/custom_nodes/nex_agent_sandbox/`:
  `switcher` (`sandbox_switcher`, image/select/boolean) and `hello`
  (`sandbox_hello_world`, simple text + vanilla panel).
- Minimal template: `read_guide("node-api")` and `read_guide("web-panel")`.

## Common pitfalls (observed)

- **Lit / `/js/vendor/lit-all.min.js` does not exist**: the core is vanilla ES
  modules; a panel importing Lit will not start.
- **Wrong panel contract**: use `export function render(panel, context)` and
  `panel.appendChild(...)`; not `render(host, ctx)` or `ctx.context`.
- **Wrong web path**: the file must be in
  `nex_agent_sandbox/web/<project>/index.js` and declared in `WEB_MODULES`
  relative to `nex_agent_sandbox/web/` (`"<project>/index.js"`).
- **Field `"bool"` instead of `"boolean"`**: the field will not render.
- **Missing `NODES` or `sandbox_` prefix**: the node will not load or the
  validator rejects it.
- **Wrong linked port**: unconnected optional ports arrive as `None` in
  `*linked`; do not assume a value exists.
- **Assuming the sandbox auto-loads**: the `nex_agent_sandbox` pack must be
  enabled in the Custom Nodes Manager then SpaghUI restarted; the agent never
  triggers activation or restart.
- **Writing to `custom_packs/`**: dev-only folder, forbidden.
- **Installing a dependency**: forbidden; stop and ask.
