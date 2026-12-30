# TICKET-05 — Docs, tests, runtime et recette IRL modèles adaptés

- PRD : `PRD-025-nex-agent-compaction-resources`
- Statut : à faire
- Dépend de : T02, T03, T04
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : attendre la validation explicite du PRD-025.

## Objectif

Documenter, recopier le runtime, passer les gates et valider en IRL avec des
modèles adaptés la récupération/épinglage des ressources compactées, puis
clôturer PRD-025.

## Périmètre

- Docs : README `nex_agent` (références de ressources, réinjection, épingle,
  `read_resource`), CHANGELOG, STATUS, PRD/tickets, `docs/prds/README.md`.
- Runtime recopié, gates complètes (`custom_packs/tests`, `spaghui_app/tests`,
  `node --check`, `check_install --require-cuda`, lint brain).
- Recette IRL avec modèles adaptés cloud/local (ex. Basalt/Polystrata/cloud) :
  image compactée → réinjection ponctuelle puis épingle conservée après
  nouvelle compaction/reload ; CSV/texte/fichier épinglé ou relu via
  `read_resource` ; placeholder non-vision ; aucune régression PRD-023/024.
- Réserve : ne pas conditionner de modification aux échecs de modèles non
  adaptés (`gemma4:e4b`).

## Plan d'attaque

- Étapes : doc → runtime → gates → recette IRL bornée → clôture.
- Vérification prévue : preuves sessions/API/UI + gates vertes.

## Critères d'acceptation

- [ ] PRD-025 validé par l'utilisateur (date) avant exécution.
- [ ] Docs/runtime à jour ; gates complètes au vert.
- [ ] Recette IRL documentée et validée.
- [ ] Commit atomique `[PRD-025/TICKET-05]` et clôture (ou attente IRL).

## Notes / décisions
