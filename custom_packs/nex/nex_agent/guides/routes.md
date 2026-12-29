# Routes HTTP d'un pack custom

Un pack peut exposer des routes via `ROUTES = Routes()` dans son module racine
ou un projet sandbox exportant `ROUTES` (l'agrégateur les fusionne).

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

- Les routes sont servies par le serveur local SpaghUI ; pas de framework async
  supplémentaire, le handler peut être `async` et utiliser `await request.json()`.
- `web.json_response(payload, status=200)` renvoie une réponse JSON ;
  `web.response(...)` / `web.FileResponse(...)` existent dans
  `node_extensions.web`.
- Toujours valider les entrées et limiter tailles/travail ; renvoyer des
  erreurs explicites (`ValueError` → réponse 400).
- Ne jamais exposer de secrets, clés API ou chemins système sensibles dans une
  réponse, un log ou un workflow.
- Les routes ne doivent pas permettre d'écrire/exécuter hors des chemins prévus
  par le nœud ; éviter les opérations destructives globales.
- Les routes sont chargées au démarrage avec le pack ; un redémarrage est
  nécessaire après modification.
