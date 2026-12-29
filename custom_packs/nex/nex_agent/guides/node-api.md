# SpaghUI custom node contract

## Sandbox project exports

In `nex_agent_sandbox/<project>/__init__.py`:

- define a `Node` and export `NODES = {"sandbox_<slug>": NODE}`;
- the identifier (`kind`) must be `snake_case`, prefixed with **`sandbox_`** and
  unique in the whole catalogue; max 48 characters;
- the display name (`Node.name`) is readable (e.g. `"Sandbox Switcher"`), the
  recommended category is `"Sandbox"`;
- optionally export `WEB_MODULES = {"sandbox_<slug>": "<project>/index.js"}`
  (path relative to `nex_agent_sandbox/web/`), `EDITOR_INPUTS`, `ROUTES`.

## Node

```python
from nodes import Node

def process(params, *linked, node_context=None):
    name = params.get("name", "")
    if not isinstance(name, str):
        raise ValueError("name must be a string")
    return {"out": name.strip()}

NODE = Node(
    "Sandbox Example", "◇", "Sandbox", process,
    ports=(("input", "Input"),),
    port_types={"input": "text"},
    optional_ports=frozenset({"input"}),
    outputs=(("out", "Output"),),
    output_types={"out": "text"},
    fields={
        "name": {"kind": "text", "label": "Name", "default": "World", "maximumLength": 64},
    },
    description="Example sandbox node.",
)
NODES = {"sandbox_example": NODE}
```

- `params`: resolved workflow fields (field defaults when absent).
- `*linked`: input port values in `ports` order; an unconnected optional port is
  `None` (or empty depending on type). Never assume a port is connected without
  checking.
- `node_context=None`: with `uses_node_context=True`, `node_context.save(dict)`
  stores small UI state (readable via `context.getEditorState()` in the panel).
- Return: dict aligned with `outputs`; images are `PIL.Image`, text/number/
  boolean/color are native Python values.
- Errors: raise `ValueError` with a clear message. `process` must be
  deterministic and must not call an LLM/network except for an explicit agentic
  node.
- Do not use machine-specific absolute paths, secrets or paths outside allowed
  locations.

## Allowed field kinds

`text`, `number`, `select`, `boolean`, `color` (not `bool` or `boolean` aliases).
A `select` field uses `options: [[value, "Label"], ...]`.

## Usual port/output types

`image`, `text`, `number`, `boolean`, `color`, `any` (according to existing core
definitions). For multiple ports: `ports=(("a", "A"), ("b", "B"))`,
`port_types={"a": "image", "b": "image"}`,
`optional_ports=frozenset({"a", "b"})`.

## Best practices

- Prefix all sandbox kinds with `sandbox_`; never reuse an existing kind
  (`nex_*`, core nodes).
- Validate parameters and return short, actionable errors.
- Test the logic with `validate_sandbox_node` after every change.
