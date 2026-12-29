# Exemples et pièges connus

## Où regarder

- Pack réel `nex` (runtime `data/custom_nodes/nex/`, source dev
  `custom_packs/nex/`) :
  - `nex/nex_loader/__init__.py` : nœud image simple avec `process` et
    `node_context.save`, panneau `web/nex_loader/index.js` (vanilla) ;
  - `nex/nex_ksampler/__init__.py` : nœud plus lourd, exemple de champs/ports ;
  - `nex/nex_agent/__init__.py` + `routes.py` + `web/nex_agent/index.js` :
    exemple avancé de routes et panneau modal (à ne pas copier tel quel pour
    un simple nœud).
- Projets sandbox existants dans `data/custom_nodes/nex_agent_sandbox/` :
  `switcher` (`sandbox_switcher`, image/select/boolean) et `hello`
  (`sandbox_hello_world`, texte simple + panneau vanilla).
- Modèle minimal : `read_guide("node-api")` et `read_guide("web-panel")`.

## Pièges fréquents (observés)

- **Lit / `/js/vendor/lit-all.min.js` n'existe pas** : le core est vanilla ES
  modules ; un panneau qui importe Lit ne démarre pas.
- **Mauvais contrat de panneau** : utiliser `export function render(panel,
  context)` et `panel.appendChild(...)` ; pas `render(host, ctx)` ni
  `ctx.context`.
- **Mauvais chemin web** : le fichier doit être dans
  `nex_agent_sandbox/web/<projet>/index.js` et déclaré dans `WEB_MODULES`
  relativement à `nex_agent_sandbox/web/` (`"<projet>/index.js"`).
- **Champ `"bool"` au lieu de `"boolean"`** : le champ ne s'affiche pas.
- **Oublier `NODES` ou le préfixe `sandbox_`** : le node n'est pas chargé ou
  le validateur refuse.
- **Mauvais port lié** : les ports optionnels non branchés arrivent à `None`
  dans `*linked` ; ne pas supposer qu'une valeur existe.
- **Croire que le sandbox est auto-chargé** : il faut que le pack
  `nex_agent_sandbox` soit activé dans le Custom Nodes Manager puis redémarrer
  SpaghUI ; l'agent ne déclenche ni activation ni restart.
- **Écrire dans `custom_packs/`** : dossier de dev uniquement, interdit.
- **Installer une dépendance** : interdit ; s'arrêter et demander.
