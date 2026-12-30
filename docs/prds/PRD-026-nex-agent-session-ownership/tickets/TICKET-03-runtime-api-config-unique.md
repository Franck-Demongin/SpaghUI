# TICKET-03 — Runtime et API : config lue dans la session, suppression des doublons legacy

- PRD : `PRD-026-nex-agent-session-ownership`
- Statut : validé
- Dépend de : T02
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation explicite du
> PRD-026.

## Objectif (atomique)

Faire de la session l'unique source de configuration d'exécution côté runtime/API et supprimer les contrats legacy qui dupliquent ou écrasent cette config.

## Périmètre

- `/api/nex_agent/<atelier>/chat` : suppression de `provider/model/thinking/
  prompt_profile` du corps ; `start_turn` exige une session existante et lit sa
  config ; création explicite via `/session/new` avec config initiale validée.
- `start_turn` / `_commit_turn` : ne réécrivent plus la config de session avec
  les valeurs du tour (la config utilisée par le tour reste tracée pour l'audit).
- Suppression des routes legacy non scopées de session/tour (`sessions`,
  `session`, `session/new|reset|delete`, `chat`, `poll`, `stop`, `compact`,
  `approval`) au profit des routes `/api/nex_agent/<atelier>/...` ; les routes
  transverses hors session (`providers`, `release`, validation/finalisation)
  restent sans écraser le nœud et lisent le profil de la session/la requête
  prévue.
- Mise à jour des tests backend et scripts de recette qui utilisaient les routes
  legacy ou passaient la config à `/chat`.

Hors périmètre : UI/nœud (T02), docs/IRL finale (T04), compaction/outils.

## Plan d'attaque

- Contexte / faits observés : les routes scopées existent en parallèle des
  routes non scopées dans `routes.py` ; `start_turn` accepte encore des overrides
  et `_commit_turn` écrit `record["provider/model/thinking/prompt_profile"]` ;
  `new_session` écrit la config initiale ; de nombreux tests appellent les
  routes non scopées ou passent la config à chat.
- Étapes :
  1. Adapter `start_turn`/routes scopées : session requise, lecture config
     depuis le record, suppression des overrides de config de chat.
  2. Retirer l'écriture de config dans `_commit_turn` (audit conservé) et
     vérifier que compaction/HITL/stop ne modifient pas la config.
  3. Supprimer les routes legacy de session/tour et nettoyer les handlers
     partagés devenus inutiles.
  4. Mettre à jour les tests et scripts de recette ; ajouter les tests de
     non-régression (config persistée après tour/compaction/restart, chat sans
     config, création avec config initiale).
- Vérification prévue : tests backend config/tour/compaction ; suite
  `custom_packs/tests`.

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur (2026-12-30) avant exécution.
- [x] `/chat` ne transporte plus de config ; la session ciblée existe et sa
      config est utilisée.
- [x] Un tour/compact/HITL/stop ne modifie pas la config de session.
- [x] Les routes legacy non scopées de session/tour sont supprimées ; seules les
      routes scopées par atelier sont exposées pour ces opérations.
- [x] Tests backend et scripts de recette mis à jour et verts.
- [x] Gate(s) du projet au vert : `custom_packs/tests`, `spaghui_app/tests`.
- [x] Traces mises à jour : `STATUS.md`, PRD, `CHANGELOG.md` si notable.
- [x] Commit atomique référencé `[PRD-026/TICKET-03]`.

## Notes / décisions

- Livré : `start_turn` exige une session existante et lit sa config ;
  `new_session` valide la config initiale ; `_commit_turn` et `start_turn`
  n'écrivent plus la config ; `/chat` scopé sans config ; suppression des routes
  non scopées de session/tour (`/providers`, `/release`, `/validate`,
  `/finalize` conservées).
- Tests : nouveaux contrôles dans `test_nex_agent_session_config.py` ; tests
  runtime/routes/outils migrés vers sessions explicites et routes scopées ;
  `custom_packs/tests` 334/334.
