# TICKET-04 — Docs, runtime, gates complètes et validation IRL

- PRD : `PRD-042-nex-i18n-cartography`
- Statut : à faire
- Dépend de : T03
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-042 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Documenter la convention de libellés/i18n, recopier le runtime, passer les
gates complètes et remettre la validation IRL.

## Périmètre

- Docs : README pack/nex_agent (règles de langue des chaînes, format `.po`
  futur, où ajouter un libellé), `CHANGELOG.md`, `STATUS.md`,
  `docs/prds/README.md`, PRD/tickets.
- Runtime recopié `custom_packs/nex` → `data/custom_nodes/nex`, diff vide.
- Gates complètes (`custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install`, lint brain) ; recette IRL non-régression UI Prompt/Code/Chat
  et erreurs providers ; validation IRL utilisateur ; aucun push.

Hors périmètre : nouveaux comportements.

## Critères d'acceptation

- [ ] PRD-042 validé par l'utilisateur (date) avant exécution.
- [ ] Docs/CHANGELOG/STATUS/PRD à jour ; runtime recopié.
- [ ] Gates complètes au vert ; validation IRL demandée/obtenue.
- [ ] Commit atomique `[PRD-042/TICKET-04]`.
