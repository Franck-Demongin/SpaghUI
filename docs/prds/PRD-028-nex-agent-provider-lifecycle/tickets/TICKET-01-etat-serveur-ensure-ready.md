# TICKET-01 — Machine d'état serveur/modèle et `ensure_ready(desired)`

- PRD : `PRD-028-nex-agent-provider-lifecycle`
- Statut : validé
- Dépend de : PRD-027 (livré)
- Dernière maj : 2026-12-31

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-028 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Remplacer `runtime.ensured` par un état serveur/modèle vérifiable et faire de
`ensure_ready(desired_model)` la décision unique reuse/switch/launch/refuse,
garantissant que le modèle servi est celui demandé.

## Périmètre

- `providers/factory.py` (`ProviderRuntime`) : état explicite (processus
  possédé/exited, joignable, identité/version, modèles chargés) ; suppression du
  booléen définitif `ensured` ou invalidation systématique sur crash/échec/stream
  échoué ; conservation du parent-watch/superviseur et arrêt propre.
- `providers/adapters.py` :
  - `BasaltAdapter.ensure_ready` : vérifier le modèle via inventaire/config
    (PRD-027), choisir config/lancement ou réutiliser un serveur conforme,
    attendre le **modèle cible** chargé/servi (`/health` `model` et/ou
    `/v1/models` status), erreur explicite sinon ; jamais tuer un serveur
    externe non possédé ; `external`/`remote` préservés.
  - `PolystrataAdapter` : activer `allow_model_switch=True` dans le flux runtime
    et vérifier le modèle effectif ; ne plus enregistrer un `effective_model`
    après construction de session.
  - Base/OpenAI/Ollama : état vérifié, pas de faux positif 4xx/5xx (helpers
    PRD-027), `probe_ready` cohérent ; `wait_until_ready` gère explicitement
    « starting/503 » borné.
- `runtime.py` : construire `chat` avec le modèle effectivement validé (ou
  mettre à jour `chat.model`/session/turn avant envoi) ; `turn["model"]`,
  session et provider restent cohérents ; `start_turn`, `compact_session`,
  `repair_prompt` passent par le même `ensure_ready(desired)`.
- Tests : serveur managé conforme/externe, port occupé par un étranger,
  service qui répond 401/404/500, crash du processus managé puis reprise,
  modèle demandé absent/différent, multi-modèles Basalt, switch PolyStrata,
  `chat.model` effectif, non-régression lifecycle remote/external.

Hors périmètre : reload config (T02), release/VRAM (T03), cache inventaire
(T04), refonte UI (T05).

## Plan d'attaque

- Contexte / faits observés : ETUDE-005 F-03/F-07 ; `factory.py:60-141,578-595`,
  `adapters.py:295-322,472-511,720-755`, `runtime.py:641-700,1280,1322,1729`.
- Étapes : définir la machine d'état (transitions, erreurs) → implémenter
  `ProviderRuntime` + probes vérifiées → adapter Basalt/PolyStrata → brancher
  runtime/build_session/turn → tests unitaires + mocks processus/réseau.
- Vérification prévue : test qui échoue si `ensure_ready` accepte un modèle
  différent ou un processus mort ; test qui échoue si un serveur externe est tué
  ou réutilisé sans identité ; tests existants provider/release/switch adaptés
  sans affaiblissement ; gates.

## Critères d'acceptation

- [x] PRD-028 validé par l'utilisateur le 2026-12-31 avant exécution.
- [x] Aucun tour n'envoie un modèle différent du modèle validé par
      `ensure_ready` ; `turn`/session tracent le modèle effectif.
- [x] Crash/sortie du processus managé et serveur externe changé sont détectés
      et traités explicitement (relance ou erreur), sans tuer un serveur non
      possédé.
- [x] Port étranger/HTTP 4xx/5xx n'est plus accepté comme serveur prêt ;
      503 « starting » reste géré par l'attente bornée.
- [x] Basalt multi-modèles attend le modèle cible ; PolyStrata bascule
      réellement lorsque demandé.
- [x] Tests ajoutés/mis à jour ; aucune régression Ollama/OpenCode/OpenAI/Prompt/
      Code ; gates projet au vert.
- [x] Traces `STATUS.md`/PRD/`CHANGELOG.md` ; commit atomique
      `[PRD-028/TICKET-01]`.

## Notes / décisions

- `ProviderRuntime` remplace le booléen définitif par un état explicite
  (`idle/starting/ready/failed/stopped`) + `loaded_model`, `identity`,
  `served_models`, `last_error`, `owns_process` ; `ensured` reste dérivé
  (`state == ready` et processus non sorti) pour compatibilité. `start_managed`
  met `starting` (pas prêt) ; `mark_ready` après vérification ; `invalidate`/
  `stop` sur sortie/crash.
- `OpenAIChatAdapter.ensure_ready` re-probe l'état (plus de retour immédiat sur
  `ensured`), invalide un processus sorti, marque prêt seulement après probe.
- `OllamaNativeAdapter.ensure_ready` libère l'ancien modèle au changement
  (`keep=target` quand état/modèle diffèrent), sans régression cloud.
- `BasaltAdapter.ensure_ready` vérifie l'identité (`service=basalt`, rejet d'un
  service étranger), `/v1/models`, et le modèle cible ; serveur externe ne
  servant pas le modèle => erreur explicite ; processus possédé servant un
  autre modèle => arrêt/relance avec la config résolue (PRD-027), sans tuer un
  serveur externe ; `_wait_loaded` attend le modèle cible et rejette un modèle
  en échec/mauvais ; enregistre le modèle effectif (`record_effective_model`).
- `PolystrataAdapter` : plus de bascule silencieuse ; sans `allow_model_switch`
  un modèle différent est refusé explicitement ; avec le flag (passé par le
  runtime) la bascule `/api/models/load` est vérifiée. Runtime : `start_turn`,
  `compact_session`, `repair_prompt` passent `allow_model_switch=True` et
  appliquent `effective_model` à `chat.model`/`turn["model"]`.
- Tests mis à jour (comportement voulu) : `test_managed_basalt_reuses_running_server`
  mocke un serveur Basalt conforme (health+models) ; `test_runtime_start_managed_and_stop`
  vérifie `starting` puis `ready` après `mark_ready`. Nouveau
  `test_nex_agent_provider_lifecycle.py` (6 tests : service étranger, modèle
  absent, crash/relance, mauvais modèle en attente, état runtime, bascule
  PolyStrata refusée/autorisée). `custom_packs/tests` 364/364 OK,
  `spaghui_app/tests` 179/179 OK.
