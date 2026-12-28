# TICKET-01 — Kind `basalt`, déchargement `/v1/unload` et contrat `busy`

- PRD : PRD-012-nex-agent-basalt-managed
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-28

> **Prérequis (C-003)** : ne pas exécuter ce ticket (statut `en cours`, code,
> commit) avant que le PRD-012 soit passé à `validé` par accord explicite de
> l'utilisateur.

## Objectif (atomique)

nexAgent accepte un provider `kind = "basalt"` et décharge son modèle à la
demande via `POST /v1/unload`, en appliquant le contrat `busy` défini au PRD,
sans régression pour Ollama/PolyStrata.

## Périmètre

- `providers/config.py` : allowlist `kind = "basalt"`, défauts (`base_url`
  8081/v1, `lifecycle = "managed"`, `probe_path = "/health"`,
  `capacity_path = "/props"`, `local = true`, `check_models = false`,
  `session_header = "x-session-id"`), clés `directory` + `config` (réservées
  à `lifecycle = "managed"` ; `command` override accepté), erreurs explicites
  de configuration.
- `providers/adapters.py` : `BasaltAdapter(OpenAIChatAdapter)` (`kind =
  "basalt"`), `list_models` avec fallback hors ligne depuis
  `default_model`/`models` déclarés (source `config`) quand `/v1/models` est
  injoignable ; pas encore de lancement managé (T02) mais `ensure_ready`
  hérite du comportement existant (sonde `/health`, erreur si absent en
  attendant T02).
- `providers/resources.py` : `unload_basalt_model(chat_url, model, token=None,
  timeout=60.0)` → `POST /v1/unload {"model": model}` ; mapping
  `200 unloaded/not loaded` → succès, `409` → `busy`, `5xx`/transport →
  erreur remontée ou `busy` selon le contrat D3.
- `runtime.py` : `_release_managed()` dispatch par `spec.kind` (PolyStrata
  inchangé, Basalt via `unload_basalt_model` avec le modèle concerné) ;
  `release(all:false|true)` inclut Basalt (lifecycle managed + local) ;
  `busy_servers`/`unloaded_servers` conformes à D3 ; chemin
  `nex_agent.process()` : annulation bornée des tours nexAgent actifs ciblant
  le provider puis nouvelle tentative d'unload ; échec explicite
  `NEX_AGENT_RELEASE_BUSY` si toujours busy.
- `web/nex_agent/index.js` : message de statut du bouton « Release local
  models » incluant les providers Basalt déchargés/busy (pas de refonte).
- Tests unitaires sans GPU/réseau dans `custom_packs/tests/` (unload 200/409/
  erreurs/body modèle, release all:false/all:true/provider, busy conservé,
  fallback inventaire hors ligne, échec explicite avant workflow, non-régression
  PolyStrata/Ollama).

Hors périmètre : lancement/managed lifecycle (T02), docs finales/runtime/IRL
(T03), `/sleep`, modification du cœur.

## Plan d'attaque

- Faits observés : Basalt `POST /v1/unload` → `200 {"status": "unloaded"|"not
  loaded", ...}` ou `409 {"error":{"type":"model_busy"}}` ; serveur conservé,
  requête suivante recharge (~6 s) ; `runtime.release` filtre aujourd'hui
  `ollama-native` + `lifecycle == "managed"` et `_release_managed` appelle en
  dur PolyStrata ; `providers_payload` inventorie `/v1/models` et échoue
  serveur éteint.
- Étapes :
  1. Config/adapter `basalt` + fallback inventaire hors ligne, tests config.
  2. `unload_basalt_model` + dispatch `_release_managed` par kind.
  3. Contrat busy dans `release` et `nex_agent.process()` (annulation des tours
     actifs + retry borné + erreur explicite), tests.
  4. Statut UI du bouton Release, test statique.
- Vérification prévue : tests unitaires qui échouent sans le dispatch Basalt
  (mock `urlopen`), release `all:false` sur paire touchée `(basalt,
  qwen4-stq4)`, busy 409 → `busy_servers` sans exception, inventaire hors
  ligne → modèle sélectionnable.

## Critères d'acceptation

- [x] PRD-012 validé par l'utilisateur (2026-12-28) avant exécution.
- [x] `kind = "basalt"` charge la config, expose le modèle hors ligne, et
      décharge via `POST /v1/unload` sur fermeture modale, run et bouton Release.
- [x] `409 model_busy` → `busy_servers`, serveur conservé, paire retenue ;
      avant workflow, tours actifs annulés puis retry borné ; si toujours busy,
      échec explicite `NEX_AGENT_RELEASE_BUSY`.
- [x] Aucune régression PolyStrata/Ollama ; tests pack et cœur au vert ;
      `check_install.py` OK.
- [x] Traces : `STATUS.md`, PRD (notes/décisions), `CHANGELOG.md` si notable ;
      commit atomique `[PRD-012/TICKET-01]`.

## Notes / décisions

Implémenté : `ADAPTER_KINDS`/`ProviderSpec.config` + défauts `BasaltAdapter`
(`providers/config.py`, `adapters.py`), inventaire hors ligne depuis
`default_model`/`models` (source `config`), `unload_basalt_model()`
(`POST /v1/unload {"model": ...}`, 409 → `busy`, 5xx/transport →
`ProviderUnavailableError`), dispatch `_release_managed` par kind + modèle,
conserve la paire touchée si `busy` (`release all:true|false`), annulation
bornée des tours actifs + retry puis `NEX_AGENT_RELEASE_BUSY` dans
`release_local_resources()` (chemin workflow), tooltip du bouton Release mis à
jour. Tests : `custom_packs/tests/test_nex_agent_basalt.py` (12 tests) ; pack
160/160, cœur 168/168, JS OK, `check_install.py --mode cuda --require-cuda`
OK.
