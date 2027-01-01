# TICKET-04 — Docs, tests, runtime et validation IRL

- PRD : `PRD-033-nex-agent-chat-sessions-search`
- Statut : validé
- Dépend de : T01→T03
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : PRD-033 validé le 2027-01-01 (mode autonome).

## Objectif (atomique)

Documenter la recherche et la pagination des sessions, recopier le runtime,
passer les gates et remettre la validation IRL à l'utilisateur.

## Périmètre

- Docs : README pack/`nex_agent` (section recherche/pagination/API/cache,
  plafond 50 conservé), `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`,
  PRD-033/tickets ; retirer l'entrée correspondante du `BACKLOG.md` si
  applicable (journal de lancement déjà présent).
- Runtime : recopier `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide
  hors `__pycache__`).
- Gates complètes (`custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda`, lint brain).
- Recette hors navigateur/headless consignée ; remise de la main pour
  validation IRL utilisateur (redémarrage SpaghUI : recherche, clear, Échap,
  chargement incrémental 50 sessions, compteur, brouillon après suppression) ;
  ne pas pousser.

Hors périmètre : push/PR amont, PRD-032, plafond 50, recherche plein texte.

## Critères d'acceptation

- [x] PRD-033 validé par l'utilisateur avant exécution.
- [x] Docs/PRD/STATUS/CHANGELOG à jour ; runtime recopié.
- [x] Gates au vert + recette hors navigateur consignée.
- [x] Validation IRL utilisateur demandée ; commit atomique
      `[PRD-033/TICKET-04]`.

## Notes / décisions

- Arrêt au dernier ticket, rapport et remise de main (mode autonome).

## Notes / décisions (exécution)

- Docs : README `nex_agent` (section PRD-033 + routes), CHANGELOG, STATUS,
  `docs/prds/README.md`, PRD-033/tickets ; entrée BACKLOG retirée (journal de
  lancement conservé).
- Runtime recopié `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide hors
  `__pycache__`).
- Gates : `custom_packs/tests` **472/472**, `spaghui_app/tests` **183/183**,
  `node --check` OK, `check_install.py --mode cuda --require-cuda` OK, lint
  brain 13 notes/0 erreur.
- Recette hors navigateur : backend recherche/pagination/cache/route + headless
  Playwright recherche (T02) et pagination 50 sessions/sentinel (T03) ;
  **validation IRL utilisateur remise** (redémarrage SpaghUI requis), aucun push.
