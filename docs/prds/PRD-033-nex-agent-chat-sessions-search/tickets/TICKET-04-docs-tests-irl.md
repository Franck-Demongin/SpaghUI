# TICKET-04 — Docs, tests, runtime et validation IRL

- PRD : `PRD-033-nex-agent-chat-sessions-search`
- Statut : à faire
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

- [ ] PRD-033 validé par l'utilisateur avant exécution.
- [ ] Docs/PRD/STATUS/CHANGELOG à jour ; runtime recopié.
- [ ] Gates au vert + recette hors navigateur consignée.
- [ ] Validation IRL utilisateur demandée ; commit atomique
      `[PRD-033/TICKET-04]`.

## Notes / décisions

- Arrêt au dernier ticket, rapport et remise de main (mode autonome).
