# TICKET-05 — Docs, tests, runtime et recette IRL modèles adaptés

- PRD : `PRD-025-nex-agent-compaction-resources`
- Statut : à faire
- Dépend de : T02, T03, T04
- Dernière maj : 2026-12-30

## Objectif

Documenter la version révisée (pilotage modèle, aucun pin/restore), recopier
le runtime, passer les gates et rejouer la recette IRL avec modèles adaptés.

## Plan d'attaque

- Docs README/CHANGELOG/STATUS/PRD/tickets ; runtime recopié ; gates
  (`custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install --require-cuda`, lint brain).
- Recette IRL Basalt : image compactée Prompt redemandée par le modèle via
  `read_resource` → injectée et décrite ; non-vision sans image ;
  anti-doublon ; Code compaction + `read_resource(file/...)` ; release modèles.
- Réserve : ne pas conclure depuis `gemma4:e4b`.

## Critères d'acceptation

- [ ] PRD-025 révisé validé par l'utilisateur (2026-12-30).
- [ ] Docs/runtime à jour ; gates complètes au vert.
- [ ] Recette IRL révisée documentée.
- [ ] Commit atomique `[PRD-025/TICKET-05]`.

## Notes / décisions
