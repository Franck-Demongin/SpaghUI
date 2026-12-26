# TICKET-01 — Pack `nex` + nœud `nex_loader` (Python + tests)

- PRD : PRD-003-nex-loader
- Statut : à faire
- Dépend de : —
- Dernière maj : 2026-12-26

> **Prérequis (C-003)** : ne pas exécuter ce ticket (statut `en cours`, code,
> commit) avant validation du PRD-003 par accord explicite de l'utilisateur
> (sauf mode autonomie explicitement accordé). Statut initial : `à faire`.

## Objectif (atomique)

Le pack `custom_packs/nex/__init__.py` expose le nœud `nex_loader` qui charge
l'image désignée par son champ texte `source` (`"demo"` ou hash d'asset 64 hex
du store `data/assets/`) et émet `out`, `out_width`, `out_height`, avec tests
unitaires dédiés.

## Périmètre

- `custom_packs/nex/__init__.py` : `NODES = {"nex_loader": NODE}`,
  `WEB_MODULES` (entrée `nex_loader` → `index.js`, fichier créé en T02),
  `NODE` (`Node(...)`), `process`.
- `custom_packs/tests/test_nex_loader.py` : tests unitaires stdlib/PIL sans
  serveur.
- Champ unique déclaré : `source` (`kind: "text"`, label « Source », défaut
  `"demo"`, `maximumLength` raisonnable) — nom volontairement hors liste noire
  `mcpCanSet` ; pas de champ `label`.

Hors périmètre : panneau web/README (T02), copie runtime/activation/smoke MCP
(T03), code cœur, route serveur custom, sorties `out_name`/`out_folder`/
`out_metadata`/`out_mask` (backlog v2), `label` éditable.

## Plan d'attaque

- Contexte / faits observés :
  - `nodes/source/__init__.py` fournit `DEMO`, `load_asset(asset)` (valide
    `[a-f0-9]{64}`, lit `data/assets/<asset>.png|.tif`, lève `ValueError`
    sinon) ; `alpha_channel` dans `color_models` si le masque est ajouté plus
    tard.
  - `CustomNodesManager` attend `NODES` (mapping `id → Node`) ou `NODE`, un
    identifiant `nex_loader` unique, `WEB_MODULES` mapping éventuel.
  - `Node.fields` accepte `{"kind": "text", "label": ..., "default": ...,
    "maximumLength": ...}` ; `uses_node_context=True` permet
    `node_context.save(ui)`.
- Étapes :
  1. Créer `custom_packs/nex/__init__.py` avec `process(params, *, node_context=None)` :
     lire `params.get("source", "demo")` ; si `"demo"` → `DEMO` ; sinon
     `load_asset(source)` (hash invalide/absent → `ValueError` explicite) ;
     `node_context.save({"source": source, "width": image.width,
     "height": image.height})` si contexte ; retourner
     `{"out": image, "out_width": image.width, "out_height": image.height}`.
  2. `NODE = Node("nexLoader", "▧"? ou icône dédiée, catégorie "Input and Output"?,
     process, ports=(), outputs=(("out","Image"),("out_width","Width"),
     ("out_height","Height")), output_types={"out_width":"number",
     "out_height":"number"}, fields={"source": {...}}, uses_node_context=True,
     description=...)` — vérifier `NODE.describe()`.
  3. Tests : `source="demo"` → image DEMO + dimensions ; asset temporaire créé
     dans le store via `nodes.source.store_asset` (ou monkeypatch `ASSETS` vers
     un dossier temporaire) → dimensions correctes ; hash inconnu/invalide →
     `ValueError` ; `out_width`/`out_height` entiers ; `node_context` reçoit
     `source`/`width`/`height`.
- Vérification prévue : `.venv/bin/python -m unittest discover -s custom_packs/tests`
  (nouveaux tests + hello_image_info), puis `unittest` cœur.

## Critères d'acceptation

- [ ] PRD parent validé par l'utilisateur (2026-12-26) avant exécution.
- [ ] `NODES` exporte `nex_loader` ; `NODE.describe()` valide (champ `source`
      text, sorties `out`/`out_width`/`out_height`).
- [ ] `"demo"`, hash d'asset existant, hash invalide/absent couverts par tests.
- [ ] `source` passe le contrôle MCP (`inspect_tab` en T03).
- [ ] Gate(s) au vert : `custom_packs/tests`, `unittest` cœur, lint brain.
- [ ] Traces mises à jour : `STATUS.md`, PRD, ticket.
- [ ] Commit atomique référencé `[PRD-003/TICKET-01]`.

## Notes / décisions

À remplir à l'exécution.
