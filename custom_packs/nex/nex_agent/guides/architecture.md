# SpaghUI architecture for the Code atelier

## Overview

- SpaghUI is a local application: Python HTTP server (`ThreadingHTTPServer`,
  standard library) + vanilla web editor in `spaghui_app/web/` (no Node build,
  no front-end framework).
- A workflow is a JSON tab graph containing nodes. Each node has a type,
  `fields`, input ports and outputs. The engine runs
  `process(params, *linked, node_context=None)` in declared port order; `linked`
  holds port values (in `ports` order, `None`/empty for an unconnected optional
  port). The return value is a dict keyed by the node outputs.
- Core nodes live in `nodes/` and `spaghui_app/`. **Never modify the core in
  the Code atelier** without a separate, explicit user request.

## Packs and discovery

- Custom nodes are loaded only from `data/custom_nodes/<pack>/`: the
  `CustomNodesManager` scans **direct** children of `data/custom_nodes` that
  contain a root `__init__.py`. Nested folders are not discovered by themselves.
- A pack root exports `NODES` (dict `kind -> Node`) or `NODE`, and optionally
  `WEB_MODULES`, `EDITOR_INPUTS`, `ROUTES`.
- Activation happens in the Custom Nodes Manager (`enabled` in
  `data/custom_nodes_manager.json`) and **code is loaded only on SpaghUI
  restart**. A disabled pack does not appear in the node library.
- Custom node code runs **inside the SpaghUI process**, without OS sandboxing:
  any activation is an explicit user choice.

## Code atelier sandbox pack

- In-progress nodes live in one common pack:
  `data/custom_nodes/nex_agent_sandbox/`, enabled **once** in the Manager and
  reloaded on restart.
- Sandbox project layout:
  - `nex_agent_sandbox/<project>/__init__.py`: project code, exports `NODES`
    with `sandbox_` prefixed ids;
  - `nex_agent_sandbox/web/<project>/index.js`: optional web panel;
  - `nex_agent_sandbox/__init__.py`: root aggregator importing project
    subfolders and merging `NODES`, `WEB_MODULES`, `EDITOR_INPUTS`, `ROUTES`;
  - root `.nex_agent_sandbox.json` marker.
- The aggregator skips `web`, `tests`, caches and hidden folders. A project that
  fails to import is reported at startup without blocking the others.
- The Code explorer shows the sandbox projects and each project content (the
  project `web/` folder is shown as a virtual folder mapping to
  `nex_agent_sandbox/web/<project>/`).
- `custom_packs/` is the fork development source, absent in production: never
  write there.

## Recommended workflow

1. Read `read_guide("policies")`, then `read_guide("node-api")` and
   `read_guide("web-panel")` before writing code.
2. Write the project under `nex_agent_sandbox/<project>/` (and its panel under
   `nex_agent_sandbox/web/<project>/`) after HITL approval.
3. Validate with `validate_sandbox_node` (bounded subprocess, never loads code
   into SpaghUI).
4. Ask the user to enable `nex_agent_sandbox` if needed, then restart SpaghUI
   to test the node.
