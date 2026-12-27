# TICKET-03 — Statistiques sous les messages LLM

- PRD : PRD-008-nex-agent-ui-polish
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-008
> et vérification des tickets par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

Chaque réponse LLM affiche sous sa bulle ses statistiques (durée
`H:m:s.ms`, tokens entrée/sortie, tokens/s en génération) issues du socle
providers et persistées dans la session.

## Périmètre

- `custom_packs/nex/nex_agent/providers/contracts.py` :
  - compléter `ChatStats` pour la mesure de génération : conserver
    `prompt_tokens`, `completion_tokens`, `ttft_s`, `total_s` ; ajouter
    `generation_s` (ou propriété calculée `total_s - ttft_s` si > 0) et
    `completion_estimated: bool = False` (tokens estimés par chunks faute de
    `usage`) ;
  - `completion_tokens_per_s` = `completion_tokens / generation_s` si
    mesurable, sinon `completion_tokens / total_s`, sinon `nan`.
- `providers/client.py` (OpenAI-compatible/OpenCode/PolyStrata) :
  - conserver la lecture `usage` (`prompt_tokens`/`completion_tokens`) déjà en
    place ; marquer `completion_estimated=True` quand seul le comptage de
    chunks est disponible ; mesurer `first_token_at`/`last_token_at` (ou
    `total_s - ttft_s`) pour la fenêtre de génération.
- `providers/ollama_native.py` : idem avec `prompt_eval_count`/`eval_count`
  (et exploiter `eval_duration` du chunk `done` s'il est présent) ; sinon
  fallback borné/timestamps, jamais de plantage.
- `custom_packs/nex/nex_agent/runtime.py` :
  - après le stream, extraire un dict `stats` normalisé depuis
    `chat.last_stats` : `duration_s`, `prompt_tokens`, `completion_tokens`,
    `ttft_s`, `generation_s`, `tokens_per_s`, `completion_estimated` (valeurs
    nulles conservées) ; le mettre dans l'état du tour (`/poll`) et dans le
    message assistant persisté (`SessionStore.append_message(..., stats=...)`) ;
  - rétrocompatibilité : messages/sessions existants sans `stats` lisibles ;
    tour en erreur/arrêté → stats si disponibles sinon absentes.
- `custom_packs/nex/nex_agent/sessions.py` : `append_message(..., stats=None)`
  n'écrit le champ `stats` que s'il est fourni (format JSON inchangé sinon).
- `custom_packs/nex/web/nex_agent/index.js` :
  - `formatDuration(seconds)` → `H:m:s.ms` (ex. `0:00:02.350`) ;
  - sous chaque bulle assistant (message persisté et éventuellement live
    terminé) : ligne discrète `.nxa-stats` avec durée, `entrée X tok`,
    `sortie Y tok`, `Z tok/s` (génération) ; valeurs manquantes → `—` ;
    mention `(estimé)` si `completion_estimated` ;
  - pas de stats inventées ; pas d'affichage pendant le stream avant
    disponibilité (ou `…`), mise à jour à la fin/rechargement.
- `custom_packs/nex/nex_agent/README.md` : documenter les champs, la source des
  chiffres par provider (usage vs estimation) et les limites.
- Tests sans réseau/GPU :
  - `ChatStats` / transports mockés : usage complet, usage absent (estimation),
    tok/s génération excluant TTFT vs fallback total, `H:m:s.ms` côté JS ;
  - runtime : `turn.stats` dans `/poll`, message assistant persisté avec
    `stats`, relecture session, non-régression payload sans stats ;
  - JS syntaxe + smoke headless (stats visibles sous une réponse, valeurs
    formatées, fallback `—`).

Hors périmètre : coûts monétaires, cache tokens, stats agrégées de session,
providers supplémentaires, stats pour les appels de reformatage (non affichés
comme message).

## Plan d'attaque

- Faits observés :
  - `ChatStats` existe dans `providers/contracts.py` ; `client.py` et
    `ollama_native.py` remplissent `last_stats` en fin de stream ;
  - `completion_tokens_per_s` actuel utilise `total_s` (TTFT inclus) ;
  - `runtime._run_turn` ne recopie pas `chat.last_stats` ; `_commit_turn` ne
    stocke que `content`/`reasoning` ; `SessionStore.append_message` idem ;
  - `/api/nex_agent/poll` renvoie le dict `turn` sans stats.
- Étapes :
  1. Étendre `ChatStats` (propriété `generation_s`, `completion_estimated`,
     `completion_tokens_per_s`) et ajuster les transports/estimations ;
  2. Sérialiser `stats` dans `turn` et dans les messages persistés ;
  3. Rendre la ligne de stats en JS (formatage durée/tokens/tok/s) ;
  4. Tests Python/JS + smoke headless ; documenter README.
- Vérification prévue : gates pack + cœur, JS check, smoke headless ; IRL
  borné Ollama/OpenCode/PolyStrata (si un provider n'expose pas `usage`,
  vérifier l'affichage `—`/estimé).

## Critères d'acceptation

- [x] PRD parent validé et tickets vérifiés par l'utilisateur (2026-12-27).
- [x] Les 4 transports/chemins (`client` OpenAI-compatible, OpenCode,
      PolyStrata, Ollama natif) produisent des stats cohérentes ou `None` ;
      tok/s génération post-TTFT quand mesurable, fallback documenté sinon.
- [x] `stats` exposé dans `/poll`, persisté dans les messages assistant,
      réaffiché après rechargement ; sessions existantes compatibles.
- [x] Affichage : durée `H:m:s.ms`, tokens entrée/sortie, tokens/s génération,
      `—` si absent, `(estimé)` si fallback.
- [x] Tests sans GPU/JS verts ; gates pack + cœur au vert.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit `[PRD-008/TICKET-03]`.

## Notes / décisions

Ajustements post-test utilisateur (2026-12-27) : durée adaptative sans
composantes nulles (`2.118 s`, `1:02.350`, `1:02:03.350`) ; ligne compactée en
`durée … · E/S 74/271 tokens · 130.6 tok/s` (`(estimé)` conservé si fallback).

- `ChatStats` étendu : `completion_estimated`, propriété `generation_s`
  (`total_s - ttft_s` si > 0, sinon `total_s`), `completion_tokens_per_s`
  calculé sur `generation_s` (NaN si tokens/durée absents).
- Transports : OpenAI-compatible/OpenCode/PolyStrata marquent
  `completion_estimated=True` uniquement si les tokens sortent du comptage de
  chunks faute de `usage` ; Ollama natif idem sans `eval_count` (fallback
  chunks reasoning/content) ; `usage` provider prioritaire.
- Runtime : `serialize_stats` normalise `{duration_s, prompt_tokens,
  completion_tokens, ttft_s, generation_s, tokens_per_s, completion_estimated}`,
  exposé dans l'état du tour (`/poll`) et persisté dans le message assistant
  (`sessions.append_message(..., stats=...)`, champ optionnel rétrocompatible).
- UI : ligne `.nxa-stats` sous chaque bulle assistant (« durée H:m:s.ms ·
  entrée N tok · sortie N tok · N.N tok/s », `—` si absent, `(estimé)` si
  fallback) ; réaffichée après rechargement.
- Vérifié headless (serveur test 8190) : `durée 0:00:06.102 · entrée 77 tok ·
  sortie 482 tok · 128.8 tok/s`, conservé après fermeture/réouverture de la
  modale ; JS valide ; tests pack 102/102.
