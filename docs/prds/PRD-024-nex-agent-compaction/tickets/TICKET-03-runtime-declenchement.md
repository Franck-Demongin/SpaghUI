# TICKET-03 — Intégration runtime : auto 90 %, manuel, overflow, audit

- PRD : `PRD-024-nex-agent-compaction`
- Statut : validé
- Dépend de : T02
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-024 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif

Brancher le moteur de compaction dans les tours runtime : déclenchement auto
au seuil 90 %, en cours de tour d'outils, manuel et récupération d'overflow,
avec audit et exposition /poll.

## Périmètre

- `_run_turn` / boucle d'appels : vérifier `contextTokens > 0.9 × window`
  **avant chaque appel provider** (et entre prompts), y compris après chaque
  lot d'outils en Code ; si seuil franchi → préparer/compacter (entrée
  compaction ajoutée à la session + audit) puis reconstruire la projection
  avant l'appel suivant ; jamais de coupe pendant le stream.
- **Overflow** : sur erreur de contexte provider ou `stopReason: "length"`
  précoce, **une** tentative compaction + retry ; si échec/annulation → pas de
  retry, entrées brutes intactes, erreur propre.
- Commande manuelle : route(s) `POST /api/nex_agent/<atelier>/compact` (+ route
  legacy Prompt) `{session_id, instructions?}` → même moteur, reason `manual` ;
  refus si tour actif/session invalide/autre atelier ; retour `{ok, tokensBefore,
  tokensAfterEst, reduction, usage, warnings?}`.
- Audit `compaction` (`reason`, `tokens_before`, `tokens_after_est`, réduction,
  `usage`) ; `turn` expose l'état compaction (en cours/terminée/échec) sans
  casser le polling/streaming ; statistiques PRD-023 non régressées ; message
  d'erreur clair si compaction impossible (provider indisponible, réponse
  invalide…).
- Tests sans GPU (provider simulé) : seuil 90 % déclenché/juste en dessous,
  multi-appels Code avec compaction entre lots d'outils, manuel + refus tour
  actif, overflow 1 retry max, échec propre, audit/payload /poll.

Hors périmètre : UI (T06), sorties d'outils (T04), images (T05).

## Plan d'attaque

- Contexte : runtime `_run_turn`/`_consume_stream`, `start_turn`,
  `chat.last_stats`, PRD-023 `stats.calls`/`context` ; ETUDE-004 §5 décisions.
- Étapes : hook pré-appel → helper compaction runtime → routes manuelles →
  overflow/retry → audit/tests.
- Vérification prévue : tests runtime/routes avec provider simulé + suites.

## Critères d'acceptation

- [x] PRD-024 validé par l'utilisateur le 2026-12-30 avant exécution.
- [x] Auto 90 % (y compris en cours de tour d'outils), manuel et overflow
      (une tentative) opérationnels et testés.
- [x] Audit/état tour exposés ; aucune régression PRD-023.
- [x] Tests ajoutés (`test_nex_agent_compaction_runtime.py`, 7 tests) ; gates
      `custom_packs/tests` 302/302, `spaghui_app/tests` 179/179.
- [x] Commit atomique `[PRD-024/TICKET-03]`.

## Notes / décisions

- Livré : boucle `_run_turn` avec vérification du seuil 90 % **avant chaque
  appel provider** (y compris entre lots d'outils Code), mesure hybride ancrée
  sur le dernier `prompt_tokens` provider + estimation des entrées ajoutées
  (repli estimation complète) ; compaction automatique `reason=threshold` ;
  récupération overflow (`context_length_exceeded`/erreurs de contexte ou
  `finish_reason=length`) avec **une** tentative `reason=overflow` + retry
  (affichage partiel restauré, aucun doublon d'entrée) ; `compact_session`
  manuel + routes `POST /api/nex_agent/compact` et
  `POST /api/nex_agent/<atelier>/compact` (`{session_id, instructions?}`,
  refus si tour actif, erreur si rien à compacter) ; audit `compaction`
  (succès/échec) ; `turn["compaction"]` (`running`/`done`/`failed`/`skipped`)
  exposé au poll ; `_provider_summary_call` (modèle/provider courants, outils
  désactivés, `max_tokens` borné, usage remonté) ; échec auto propre (le tour
  continue, session utilisable) ; entrées brutes matérialisées dans la
  session pendant le tour puis sauvées au commit (ou après compaction).
- `AgentRuntime(..., compaction_caller=...)` permet les tests sans GPU.
