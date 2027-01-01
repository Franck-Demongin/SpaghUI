# TICKET-06 — Docs, tests, runtime et recette IRL bornée

- PRD : `PRD-030-nex-agent-web-tools`
- Statut : validé
- Dépend de : T01→T05
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-030 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Documenter la configuration/les limites des outils web, recopier le runtime et
prouver la non-régression + la recette IRL bornée Ollama/Tavily.

## Périmètre

- Documentation : section `[web_tools]` commentée dans
  `custom_packs/nex/nex_agent/settings.example.toml` (exemples Ollama/Tavily),
  README `nex_agent` (config, précédence
  env/secrets, capacités/outils, limites/sécurité, états/erreurs, exemples),
  `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`, PRD-030 (§7).
- Gates complètes : `custom_packs/tests`, `spaghui_app/tests`, `node --check`
  tous JS, `check_install.py --mode cuda --require-cuda`, lint brain, hook.
- Runtime : recopier `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide
  hors `__pycache__`).
- Recette IRL bornée (annoncée, sans benchmark long) : serveurs mockés offline
  (succès/erreurs clés/timeouts), puis si config/clés fournis par l'utilisateur :
  recherche + fetch réels Ollama et/ou Tavily bornés (1 requête chacun, limites
  vérifiées), vérification qu'aucune clé n'apparaît dans logs/sessions/payload ;
  restaurer configs/sessions ; consigner preuves/limites dans PRD §7.
- Recette UI Chat : état outils web + toasts + `tool_call: web_search`/
  `web_fetch` en ligne éphémère ; Prompt/Code intacts.

Hors périmètre : push/PR amont (accord explicite séparé), nouveaux fournisseurs,
benchmarks longs.

## Critères d'acceptation

- [x] PRD-030 validé par l'utilisateur le 2027-01-01 avant exécution.
- [x] Documentation/exemple config à jour ; README/CHANGELOG/STATUS/PRD/tickets.
- [x] Runtime recopié (diff vide hors `__pycache__`).
- [x] Gates au vert + recette IRL bornée consignée.
- [x] Validation finale utilisateur demandée ; commit atomique
      `[PRD-030/TICKET-06]`.

## Notes / décisions

- Gates 2027-01-01 : `custom_packs/tests` **444/444** OK (dont config/catalogue,
  sécurité URL, outils/registre runtime, Ollama, Tavily, UI Chat web tools,
  smoke urllib local), `spaghui_app/tests` **183/183** OK, `node --check` OK,
  `check_install.py --mode cuda --require-cuda` OK, lint brain 13 notes/0
  erreur ; runtime recopié `custom_packs/nex/` → `data/custom_nodes/nex/`.
- Recette bornée **offline** effectuée : mocks `http_post`/`open_fn`, serveur
  HTTP local 127.0.0.1 (succès JSON/auth, redirection refusée, 429), payload
  sans secret, Prompt/Code sans outils web. **Recette réseau réelle**
  Ollama/Tavily non exécutée faute de config/clés fournis : à faire avec
  l'utilisateur (1 recherche + 1 fetch bornés par fournisseur, vérifier
  absence de clé dans logs/sessions/payload, restaurer configs/sessions) ;
  validation IRL UI Chat (état web tools + toasts + ligne `tool_call:`)
  remise à l'utilisateur après redémarrage.

- Ne pas exécuter de requêtes réseau réelles sans endpoints/clés validés par
  l'utilisateur ; conserver les configs locales existantes.
