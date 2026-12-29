# TICKET-06 — Sandbox par projet chargeable et explorateur à plat

- PRD : `PRD-017-nex-agent-ateliers`
- Statut : validé
- Dépend de : T04
- Dernière maj : 2026-12-29

## Objectif

Rendre chaque projet sandbox directement chargeable par SpaghUI et remplacer
l'explorateur filaire de la sidebar par une navigation à plat par projet.

## Livré

- Un projet = pack direct `data/custom_nodes/<projet>/` avec `__init__.py`,
  `web/` et marqueur `.nex_agent_sandbox.json` ; découvert par le
  `CustomNodesManager` (Enable + restart), plusieurs projets coexistent ;
  dossiers réels non marqués exclus du sandbox/auto-HITL.
- Marqueur créé automatiquement à la première écriture approuvée dans un
  nouveau dossier projet ; migration des projets existants (`switcher`, `hello`)
  vers `data/custom_nodes/<projet>/`.
- Validation et auto-HITL étendus aux projets directs marqués (legacy conservé).
- Sidebar Code : liste des projets + explorateur à plat (retour `←`, chemin et
  `Profondeur N`, contenu immédiat) ; aperçu fichier dans un panneau de la zone
  principale, plus de contenu dans la sidebar.
- Routes `GET /api/nex_agent/code/projects`, `/projects/tree`, `/projects/file`.
- Brouillons `switcher` et `hello` corrigés (NODES, WEB_MODULES, `boolean`,
  panneau vanilla `render(panel, context)` sans Lit) pour servir de premiers
  tests réels.
- Tests : 196/196 `custom_packs/tests` ; `node --check` OK.

## Critères d'acceptation

- [x] Un projet sandbox marqué apparaît dans le manager et est testable après
      activation + redémarrage.
- [x] Plusieurs projets coexistent ; `data/custom_nodes/nex` reste hors sandbox.
- [x] Explorateur à plat avec retour, profondeur et liste du dossier courant ;
      aperçu hors sidebar.
- [x] Aucun accès fichier hors projet (traversée/symlink refusés).
- [ ] Validation IRL utilisateur.
