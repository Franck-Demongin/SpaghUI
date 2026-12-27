# TICKET-03 — Statistiques sous les messages LLM

- PRD : PRD-008-nex-agent-ui-polish
- Statut : à faire
- Dépend de : —
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation explicite
> du PRD-008 par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

Chaque réponse LLM affiche ses statistiques (durée `H:m:s.ms`, tokens
entrée/sortie, tokens/s en génération) issues du socle providers et persistées
dans la session.

## Périmètre

- Providers (`contracts.py`, `client.py`, `ollama_native.py`) :
  - compléter `ChatStats` si besoin (fenêtre de génération post-TTFT / dernier
    token, durée `generation_s`, source des tokens `usage` vs fallback) ; les
    transports mesurent déjà `ttft_s`/`total_s` et lisent `usage`/compteurs
    Ollama ; exploiter `eval_duration` Ollama si pertinent ;
  - ne pas inventer de tokens : fallback clairement distingué/limité.
- Runtime (`runtime.py`) :
  - recopier `chat.last_stats` dans l'état du tour (`/poll`) en fin de tour ;
  - persister un objet `stats` optionnel dans le message assistant de session
    (rétrocompatible) ; ne pas casser le format existant.
- UI (`web/nex_agent/index.js`) :
  - afficher sous chaque bulle assistant (live terminée + messages persistés)
    une ligne discrète : durée `H:m:s.ms`, `in X / out Y tokens`,
    `Z tok/s` (génération) ; « — » si absent ;
  - formatage durée exact (H:m:s.ms), arrondis tok/s cohérents ; pas
    d'affichage pendant le stream avant stats disponibles (ou `…`).
- Tests sans GPU/réseau : stats Ollama/OpenAI mockés (usage présent/absent,
  tok/s post-TTFT vs fallback), persistance session, non-régression payload ;
  JS syntaxe + smoke headless si possible.
- Documentation : README (source des chiffres, limites par provider).

Hors périmètre : coûts monétaires, cache tokens, stats globales de session,
providers supplémentaires.

## Plan d'attaque

- Faits : `ChatStats(prompt_tokens, completion_tokens, ttft_s, total_s)` ;
  `client.py` remplit via `usage` SSE + timestamps (`first_token_at` seul
  actuellement) ; `ollama_native.py` via `prompt_eval_count`/`eval_count` ;
  `runtime._commit_turn` n'ajoute que `content`/`reasoning` ; `/poll` renvoie
  `turn` sans stats.
- Étapes :
  1. Mesurer `last_token_at`/durée de génération dans les transports et
     exposer les champs dans `ChatStats` (nullable) ;
  2. Copier les stats dans `turn` (fin de tour) et dans le message assistant
     persisté ;
  3. Rendu JS formaté sous la bulle assistant ; masquer/— si absent ;
  4. Tests Python et JS/headless ; doc.
- Vérification prévue : `unittest` pack, JS check, smoke headless, IRL borné
  Ollama/OpenCode/PolyStrata (stats réelles ou « — » documenté).

## Critères d'acceptation

- [ ] PRD parent validé par l'utilisateur (date) avant exécution.
- [ ] Durée, tokens entrée/sortie et tok/s génération affichés sous les
      réponses LLM, avec fallback « — ».
- [ ] Stats persistées dans la session et réaffichées après rechargement.
- [ ] Non-régression streaming/Valider/sessions ; tests + JS verts.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit
      `[PRD-008/TICKET-03]`.

## Notes / décisions

À remplir à l'exécution.
