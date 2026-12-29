# TICKET-06 — Sandbox par projet chargeable et explorateur à plat

- PRD : `PRD-017-nex-agent-ateliers`
- Statut : validé
- Dépend de : T04
- Dernière maj : 2026-12-29

## Objectif

Rendre chaque projet sandbox directement chargeable par SpaghUI et remplacer
l'explorateur filaire de la sidebar par une navigation à plat par projet.

## Livré

- Pack sandbox commun `data/custom_nodes/nex_agent_sandbox/` activé une fois
  dans le Manager : agrégateur racine dynamique (`NODES`/`WEB_MODULES` fusionnés
  depuis les sous-dossiers projets), `nex_agent_sandbox/<projet>/__init__.py`
  (ids `sandbox_*`), panneaux `nex_agent_sandbox/web/<projet>/index.js`,
  marqueur racine ; projets `switcher`/`hello` migrés et renommés
  `sandbox_switcher`/`sandbox_hello_world`.
- Validation et auto-HITL limités au pack sandbox ; packs réels exclus.
- Sidebar Code : liste des projets + explorateur à plat (retour `←`, chemin et
  `Profondeur N`, contenu immédiat) ; aperçu fichier dans un panneau de la zone
  principale, plus de contenu dans la sidebar.
- Routes `GET /api/nex_agent/code/projects`, `/projects/tree`, `/projects/file`.
- Projets `switcher` et `hello` corrigés (NODES `sandbox_*`, WEB_MODULES,
  `boolean`, panneau vanilla `render(panel, context)` sans Lit) dans le pack
  commun pour servir de premiers tests réels.
- Tests : 196/196 `custom_packs/tests` ; `node --check` OK.

## Critères d'acceptation

- [x] Un projet sandbox marqué apparaît dans le manager et est testable après
      activation + redémarrage.
- [x] Plusieurs projets coexistent ; `data/custom_nodes/nex` reste hors sandbox.
- [x] Explorateur à plat avec retour, profondeur et liste du dossier courant ;
      aperçu hors sidebar.
- [x] Aucun accès fichier hors projet (traversée/symlink refusés).
- [ ] Validation IRL utilisateur.
