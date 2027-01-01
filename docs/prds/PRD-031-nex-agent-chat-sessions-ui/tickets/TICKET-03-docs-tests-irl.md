# TICKET-03 — Docs, runtime et validation IRL

- PRD : `PRD-031-nex-agent-chat-sessions-ui`
- Statut : à faire
- Dépend de : T01, T02
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-031 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Documenter la section Sessions terminée, recopier le runtime et faire valider
le parcours IRL.

## Périmètre

- Docs : README pack (section Sessions, actions, métadonnées, états),
  `CHANGELOG.md`, `STATUS.md`, PRD-031/tickets, `docs/prds/README.md`.
- Runtime : recopier `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide
  hors `__pycache__`).
- Gates complètes (`custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda`, lint brain).
- Recette IRL bornée : ouvrir Chat, créer/supprimer/sélectionner des sessions,
  vérifier métadonnées/fallback/confirmation, sidebar ouverte/fermée, Prompt/
  Code intacts ; consigner preuves/réserves dans PRD §7 ; remettre la main pour
  validation finale.

Hors périmètre : push/PR amont (accord explicite séparé), PRD-032, renommage/
recherche.

## Critères d'acceptation

- [ ] PRD-031 validé par l'utilisateur avant exécution.
- [ ] Docs/PRD/STATUS/CHANGELOG à jour ; runtime recopié.
- [ ] Gates au vert + recette IRL consignée.
- [ ] Validation finale utilisateur demandée ; commit atomique
      `[PRD-031/TICKET-03]`.

## Notes / décisions

- Conserver les données/sessions existantes de `data/nex_agent/` : recette sur
  sessions de test puis restauration.
