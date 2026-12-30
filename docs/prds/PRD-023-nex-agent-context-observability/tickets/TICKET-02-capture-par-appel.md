# TICKET-02 — Capture par appel provider et persistance des stats de contexte

- PRD : `PRD-023-nex-agent-context-observability`
- Statut : à faire
- Dépend de : T01
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-023.

## Objectif

Enregistrer, pour **chaque appel provider** d'un tour (étapes d'outils
comprises), l'usage renvoyé par le provider et l'estimation locale du payload,
les conserver dans le tour puis la session, et les exposer dans `/poll`.

## Périmètre

- Transports (`providers/client.py`, `providers/ollama_native.py`,
  `providers/contracts.py`) : conserver l'usage par appel au lieu d'un seul
  `ChatSession.last_stats` — ex. liste d'appels sur `ChatSession`
  (`stats_history`/`calls`) avec :
  - `provider_prompt_tokens` (`usage.prompt_tokens` / `prompt_eval_count`),
    `completion_tokens` (incluant le CoT selon le comptage provider),
    `estimated_prompt_tokens` (calculé sur le payload réellement préparé juste
    avant l'envoi, via T01), indicateurs absent/estimé, durée/ttft existants ;
  - `last_stats` conservé pour compatibilité interne des appelants.
- Runtime (`runtime.py:_run_turn`) : accumuler les appels de chaque étape dans
  le tour (`turn["context"]` ou équivalent : liste par appel + dernier usage
  contextualisé) au lieu d'écraser `turn["stats"]` ; persister dans le message
  assistant (`stats` enrichi de la liste/du contexte) lors de `_commit_turn` ;
  exposer dans `turn_state()`/`/poll` (aucun contenu de message).
- Session (`sessions.py`) : `append_message` accepte/persiste les nouvelles
  métadonnées de contexte (aucune rétro-compat requise ; schéma neuf accepté).
- Tests sans GPU : provider simulé avec `usage` présent / absent, tour à
  plusieurs appels d'outils (vérifier que les stats intermédiaires ne sont plus
  perdues), CoT compté dans `completion_tokens` quand le provider le fournit,
  persistance après commit, payload `/poll` ; vérifier que les messages et
  options envoyés au provider sont identiques à avant (observation pure).

Hors périmètre : capacité provider/modèle (T03), UI (T04), toute coupe ou
modification de payload.

## Plan d'attaque

- Contexte / faits : `runtime.py:_run_turn` boucle `max_tool_rounds` et lit
  `chat.last_stats` une seule fois dans le `finally` → seul le dernier appel
  est conservé ; `contracts.py:ChatSession` n'a qu'un `last_stats` ;
  `ollama_native.py` lit `prompt_eval_count`/`eval_count` dans le chunk final ;
  `client.py` lit `usage` via `extract_usage` ; `turn_state()` renvoie le dict
  du tour.
- Étapes :
  1. Ajouter l'accumulation des stats par appel dans `ChatSession` + transports
     (sans changer les requêtes).
  2. Ajouter l'estimation T01 avant envoi dans chaque transport.
  3. Alimenter `turn["context"]`/stats à chaque étape et persister au commit.
  4. Étendre les tests providers + runtime + session.

## Critères d'acceptation

- [ ] PRD-023 validé par l'utilisateur (date) avant exécution.
- [ ] Chaque appel d'un tour (y compris retours d'outils multi-étapes) laisse
      une entrée avec tokens provider (ou `null`) + estimation locale.
- [ ] Les stats intermédiaires ne sont plus écrasées ; session et `/poll`
      exposent les données.
- [ ] Le payload/les options envoyés au provider sont inchangés.
- [ ] Tests ajoutés ; gates au vert (`custom_packs/tests`, `spaghui_app/tests`).
- [ ] Traces mises à jour (`STATUS.md`, PRD §6, CHANGELOG si notable).
- [ ] Commit atomique `[PRD-023/TICKET-02]`.

## Notes / décisions

- Décision ETUDE-004 : estimation à posteriori ancrée sur les retours provider
  après réponse complète, collectée à chaque fois que possible ; estimation
  locale en complément/repli.
