# TICKET-04 — Docs, tests, runtime et validation IRL

- PRD : `PRD-032-nex-agent-ui-providers-zones`
- Statut : à faire
- Dépend de : T01→T03
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-032 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Documenter les zones d'information et la gestion providers/modèles UI,
recopier le runtime et faire valider le parcours IRL.

## Périmètre

- Docs : README pack (zones UI, section Providers / Models, footer icônes,
  Settings, compatibilité Prompt/Code), `CHANGELOG.md`, `STATUS.md`, PRD/tickets,
  `docs/prds/README.md`.
- Runtime : recopier `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide
  hors `__pycache__`).
- Gates complètes (`custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda`, lint brain).
- Recette IRL bornée : Chat/Provider section, sélection/refresh/erreurs,
  verrou tour, footer Provider/model + Settings, sidebar ouverte/repliée,
  comparaison visuelle avec Prompt/Code legacy ; consigner preuves/réserves
  dans PRD §7 ; remettre la main pour validation finale.

Hors périmètre : push/PR amont (accord explicite séparé), PRD-031, migration
Prompt/Code, édition de secrets.

## Critères d'acceptation

- [ ] PRD-032 validé par l'utilisateur avant exécution.
- [ ] Docs/PRD/STATUS/CHANGELOG à jour ; runtime recopié.
- [ ] Gates au vert + recette IRL consignée.
- [ ] Validation finale utilisateur demandée ; commit atomique
      `[PRD-032/TICKET-04]`.

## Notes / décisions

- Conserver les configs/sessions utilisateur de `data/nex_agent/` : recette sur
  un nœud/session de test puis restauration.
