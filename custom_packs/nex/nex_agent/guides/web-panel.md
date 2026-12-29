# Panneaux web des custom nodes

SpaghUI sert les panneaux en **ES modules vanilla**, sans build, sans framework
et sans dépendance externe. **Ne pas utiliser Lit** ni `/js/vendor/...` : ces
fichiers n'existent pas dans SpaghUI.

## Emplacement et déclaration

- Fichier sous le pack : `nex_agent_sandbox/web/<projet>/index.js`.
- Déclaration dans `nex_agent_sandbox/<projet>/__init__.py` :
  `WEB_MODULES = {"sandbox_<slug>": "<projet>/index.js"}` (chemin relatif au
  dossier `web/` du pack, sans `..`).
- Le manager vérifie que le fichier est bien dans `pack/web/` et existe.

## Contrat JS

```js
export function render(panel, context) {
  const box = document.createElement("div");
  box.textContent = `Valeur : ${context.getParams?.().value ?? "ok"}`;
  panel.append(box);
  context.onDispose?.(() => { /* nettoyer timers/listeners */ });
}
```

- `panel` : élément DOM du corps du nœud dans lequel ajouter l'UI.
- `context.params` : copie des paramètres courants ; `context.getParams()` :
  getter frais ; `context.setParams({...})` / `context.setParam(k, v)` :
  écrire des paramètres (undo/historique géré par le cœur).
- `context.resolveParams(fields)` : résout des champs éventuellement branchés
  au graphe (asynchrone).
- `context.getInputSource(port)`, `context.isConnected(key)`,
  `context.getGraphSnapshot()`, `context.getEditorState({resolveInputs})`.
- `context.onDispose(fn)` : obligatoire pour nettoyer timers/listeners/URLs.
- `export const replaceFields = true` si le panneau remplace complètement
  l'affichage standard des champs ; sinon les champs par défaut restent visibles
  et le panneau s'ajoute dessous.
- Imports relatifs autorisés dans le même dossier `web/<projet>/` ; pas
  d'import `/js/...` inexistant, pas d'URL externe/CDN.
- Tout panneau doit être compatible avec l'injection dans le DOM sombre du
  thème SpaghUI (classes/CSS locaux, pas de styles globaux agressifs).
