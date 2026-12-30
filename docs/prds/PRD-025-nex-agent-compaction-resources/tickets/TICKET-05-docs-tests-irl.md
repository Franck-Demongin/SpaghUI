# TICKET-05 — Docs, tests, runtime et recette IRL modèles adaptés

- PRD : `PRD-025-nex-agent-compaction-resources`
- Statut : validé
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

- [x] PRD-025 révisé validé par l'utilisateur (2026-12-30).
- [x] Docs/runtime à jour ; gates `custom_packs/tests` 323/323,
      `spaghui_app/tests` 179/179, `node --check`,
      `check_install --require-cuda` OK.
- [x] Recette IRL révisée documentée (PRD-025 §7, sessions
      `s_f3f15538ee1243b5`, `s_cd5ac8dc15e94f6c`, `s_55b4dd75f22c49ed`,
      `s_47eadc59e47d4a8d`) ; validé par l'utilisateur le 2026-12-30.
- [x] Commit atomique `[PRD-025/TICKET-05]` ; PRD passé à `terminé` après
      validation utilisateur finale du 2026-12-30.

## Notes / décisions
