# TICKET-05 — Docs, tests, runtime et recette IRL modèles adaptés

- PRD : `PRD-025-nex-agent-compaction-resources`
- Statut : validé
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

- [x] PRD-025 validé par l'utilisateur le 2026-12-30 avant exécution.
- [x] Docs/runtime à jour ; gates `custom_packs/tests` 324/324,
      `spaghui_app/tests` 179/179, `node --check`,
      `check_install --require-cuda` OK.
- [x] Recette IRL automatique (Basalt local `qwen4-stq4`) déroulée et
      consignée dans PRD-025 §7 ; validation finale utilisateur en attente.
- [x] Commit atomique `[PRD-025/TICKET-05]` ; PRD laissé `en cours —
      implémentation livrée + tests IRL automatiques OK, validation utilisateur
      en attente`.

## Notes / décisions

- Recette IRL automatique 2026-12-30 (serveur 8189, `basalt/qwen4-stq4`,
  settings inchangés, serveur redémarré pour charger le runtime, modèles
  libérés) : voir PRD-025 §7.
