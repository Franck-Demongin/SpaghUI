# Custom pack HTTP routes

A pack can expose routes via `ROUTES = Routes()` in its root module or in a
sandbox project exporting `ROUTES` (the aggregator merges them).

```python
from node_extensions import Routes, web

ROUTES = Routes()

@ROUTES.get("/api/sandbox_example/status")
async def status(request):
    return web.json_response({"ok": True})

@ROUTES.post("/api/sandbox_example/run")
async def run(request):
    data = await request.json()
    if not isinstance(data, dict):
        raise ValueError("JSON object expected.")
    return web.json_response({"echo": data})
```

- Routes are served by the local SpaghUI server; no extra async framework. The
  handler may be `async` and use `await request.json()`.
- `web.json_response(payload, status=200)` returns a JSON response;
  `web.response(...)` / `web.FileResponse(...)` exist in `node_extensions.web`.
- Always validate inputs and bound sizes/work; return explicit errors
  (`ValueError` -> 400 response).
- Never expose secrets, API keys or sensitive system paths in a response, log or
  workflow.
- Routes must not allow writing/executing outside the paths intended by the
  node; avoid global destructive operations.
- Routes are loaded at startup with the pack; a restart is required after edits.
