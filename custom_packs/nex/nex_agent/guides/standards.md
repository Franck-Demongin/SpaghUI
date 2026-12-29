# SpaghUI coding standards — Code atelier manual

Read this guide **before creating or editing any code** in the sandbox. It is a
checklist of principles, not a substitute for the specific API guides
(`node-api`, `web-panel`, `routes`, `architecture`, `policies`).

## 1. Read the core before inventing

- Before implementing a behavior, inspect the closest existing core helpers or
  nodes to discover the established pattern, constants and error style.
- Prefer reusable core modules when they are straightforward and stable:
  - `utility_fields` (`text`, `number`, `choice`, `flag`, `slot`, `utility`) for
    consistent field definitions and validation;
  - `local_nodes.define` / `local_nodes._argument` patterns for validated
    inputs and image operations;
  - `utility_text.MAX_TEXT` for text size limits;
  - `raster.size_ok` and `imaging.MAX_IMAGE_PIXELS` for pixel limits before
    allocating/resizing images;
  - `PIL.Image.Resampling.*` (not legacy `Image.LANCZOS`/`Image.NEAREST`
    constants);
  - `nodes.Node`, `NumberField`, `nodes` helpers and `node_extensions.Routes`.
- If a core helper is private or unstable, implement the smallest local
  equivalent and document the parity (for example a named constant with a
  comment naming the core source). Never scatter unexplained magic numbers.
- A sandbox node may import stdlib, Pillow and dependencies already installed in
  SpaghUI. Never install anything; if a dependency is missing, stop and ask.

## 2. Contracts and validation

- Export `NODES = {"sandbox_<slug>": NODE}` with valid `Node` fields/ports/
  outputs; declare `WEB_MODULES` only when a real panel exists.
- Declare every field's `kind`, `default`, bounds/options and limits once in
  Python. The JS panel must not silently diverge from those bounds/options; if
  values must be mirrored in JS, keep them named and synchronized.
- Validate every parameter at the start of `process()`:
  - reject wrong types explicitly (`bool` is an `int` subclass in Python);
  - require finite numbers; validate ranges and allowed enum values;
  - do not silently replace invalid values with defaults. Clamp only when the
    documented behavior explicitly says so.
- Prefer raising a clear `ValueError` (with a useful message) over returning a
  mysterious `None` that fails downstream. Use `error` output only when the
  node's public contract intentionally provides a recoverable error channel,
  and keep its semantics consistent.
- Catch only expected exceptions at the narrowest scope. Never wrap the whole
  process in a broad `except Exception` that hides programming bugs.
- Keep `node_context.save(...)` state consistent on both success and failure.

## 3. Resource and safety limits

- Validate dimensions/pixel budgets **before** allocating or resizing an image.
  Use `raster.size_ok` / `MAX_IMAGE_PIXELS` (or a stricter documented limit);
  also guard intermediate sizes in fit/upscale paths.
- Bound loops, batch sizes, file sizes, text lengths and number of items.
- Do not read/write outside the sandbox/allowed paths; do not touch secrets,
  `.env`, caches, model weights or sessions.
- No network, shell, package install or restart from a node; keep `process()`
  deterministic and side-effect free.

## 4. Image and data handling

- Use Pillow with `Image.Resampling` and preserve color mode/alpha unless the
  node explicitly converts.
- Be explicit about crop/fit/resize semantics (clamping, aspect ratio, rounding)
  and document them in the field description/README.
- Keep output dict keys exactly aligned with `Node.outputs` and types; return
  all declared outputs on every path.
- Avoid redundant mappings/layers and repeated imports; keep helpers small and
  named for their job.

## 5. Web panel standards

- Follow `render(panel, context)` / `replaceFields` contract; vanilla ES
  module, no Lit, no CDN, no build.
- Use core CSS variables/classes and theme colors instead of scattering
  hardcoded colors/inline styles; keep layout contained (`min-width: 0`,
  wrapping, no card overflow).
- Associate every form control with a real `<label>` (`for`/`id` or wrapping),
  keep keyboard focus/order usable, and hide controls irrelevant to the current
  mode.
- Do not reimplement Python field definitions unnecessarily; keep validation,
  bounds and labels consistent with the backend.
- Clean up timers, listeners and blob URLs in `context.onDispose`; guard async
  callbacks with a `disposed` flag; never inject model/user content with
  `innerHTML`.
- Do not create dead assets: if a file is not referenced by `WEB_MODULES` and
  not needed, do not leave it with misleading comments.

## 6. Naming, structure, tests

- Node ids are `sandbox_<snake_case>`; labels/category should be coherent and
  readable. Document non-obvious behavior in a concise README/docstring.
- Add focused tests for normal cases, boundaries, invalid inputs and error
  paths when the project provides a test location; in the sandbox at minimum
  plan edge cases and validate with `validate_sandbox_node`.
- After every edit: run `validate_sandbox_node`, review the diff for dead code,
  broad exceptions, silent fallbacks, duplicated constants and missing guards.

## 7. Mandatory pre-code checklist

Before writing/editing code, state internally (and apply):
1. Read `read_guide("standards")`, plus `architecture`, `policies`, `node-api`
   and `web-panel`/`routes` as needed.
2. Identify the core helper/constants to reuse and the limits to enforce.
3. Define inputs, outputs, error policy, pixel/resource guards and edge cases.
4. Implement the smallest deterministic change.
5. Validate with `validate_sandbox_node`; fix errors and re-check.
6. Report files changed, validation result, limits/tests and how to test.
