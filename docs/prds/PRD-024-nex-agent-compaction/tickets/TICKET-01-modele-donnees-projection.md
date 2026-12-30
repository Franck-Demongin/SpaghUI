# TICKET-01 — Modèle de données session v2 et projection compaction

- PRD : `PRD-024-nex-agent-compaction`
- Statut : à faire
- Dépend de : —
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-024 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif

Passer la session `nexAgent` à un modèle d'entrées brutes + entrées de
compaction, avec une projection modèle « system + résumé + messages conservés »
sans perte d'entrée brute (aucune rétro-compatibilité requise).

## Périmètre

- `sessions.py` : schéma v2 (entrées brutes `user`/`assistant`/`tool`/custom
  conservées sans élagage destructif `MAX_MESSAGES`/`MAX_TOOL_MESSAGES` ;
  `MAX_SESSIONS` conservé) ; entrée `compaction` (`id`, `created_at`, `summary`,
  `first_kept_entry_id`, `tokens_before`, `usage`, `details` fichiers/images/
  étapes) ; helpers d'ajout/lecture ; `get_session`/liste compatibles UI
  (messages dérivés + compaction entries).
- Nouveau module de projection (ex. `context_projection.py` ou dans
  `context.py` ?) : construire la liste de messages modèle depuis les entrées
  brutes + dernière compaction ; `firstKeptEntryId` ; compactions répétées
  repartent de la frontière précédente ; paires `assistant(tool_calls)`/
  `tool(tool_call_id)` préservées ; tool events conservés rejoués (décision
  ETUDE-004 n° 5) ; résumé injecté comme message de contexte dédié
  (préfixe/suffixe explicites) ; `tokensBefore` recalculé sur la projection
  réelle (réutilise mesure PRD-023).
- Outils d'extraction déterministe des fichiers lus/modifiés depuis les appels
  `read_text_file`/`write_text_file`/`edit_text_file`/`validate_sandbox_node`/
  `read_guide` et références assets/labels/étapes pour les images.
- Runtime : reconstruire `chat.history` depuis la projection (remplace le
  filtrage user/assistant actuel), persister les entrées brutes y compris
  tool calls/résultats ; tours en cours et reprise de session.

Hors périmètre : moteur de résumé/LLM (T02), déclenchement (T03), UI (T06).

## Plan d'attaque

- Contexte / faits : `sessions.py` (MAX_MESSAGES=60/MAX_TOOL_MESSAGES=128,
  `_trim_messages`), `runtime.py:start_turn` (~l.622-630 rejoue seulement
  user/assistant), PRD-023 stats/context ; ETUDE-004 §2.4/2.5/§4.
- Étapes : structures v2 + tests → projection/paires tool → extraction
  fichiers/assets → branchement runtime/persistance.
- Vérification prévue : tests unitaires session/projection (répétition,
  frontières, paires tool, conservation brute, reload), non-régression
  sessions Code/Prompt.

## Critères d'acceptation

- [ ] PRD-024 validé par l'utilisateur (date) avant exécution.
- [ ] Entrées brutes conservées intégralement ; aucune suppression par count.
- [ ] Projection correcte avec/sans compaction, répétition, paires tool
      préservées, tool calls/résultats conservés rejoués.
- [ ] Tests ajoutés ; gates `custom_packs/tests`, `spaghui_app/tests`.
- [ ] Commit atomique `[PRD-024/TICKET-01]`.

## Notes / décisions
