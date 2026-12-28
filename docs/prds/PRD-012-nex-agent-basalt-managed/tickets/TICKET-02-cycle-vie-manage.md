# TICKET-02 — Cycle de vie managé du serveur Basalt (démarrage à la demande, arrêt propre)

- PRD : PRD-012-nex-agent-basalt-managed
- Statut : validé
- Dépend de : TICKET-01
- Dernière maj : 2026-12-28

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-012.

## Objectif (atomique)

nexAgent démarre Basalt à la demande s'il est absent, réutilise un serveur
déjà lancé sans le tuer, et arrête proprement le serveur qu'il possède à la
sortie ou au rechargement de la config, sans orphelin.

## Périmètre

- `providers/resources.py` : résolution de la commande de lancement
  (`directory = "~/Dev/Basalt"` + `config = "configs/qwen4-stq40.json"` + port
  déduit de `base_url` → `<directory>/engine/bin/basalt serve --config
  <directory>/<config> --port <port>`) ; override `command` ; validation de
  l'existence du binaire/config avec erreur explicite ; superviseur
  parent-watch (tue le serveur possédé si SpaghUI disparaît brutalement,
  équivalent `STRATA_EXIT_WITH_PARENT`).
- `providers/adapters.py` : `BasaltAdapter.ensure_ready` : si `/health`
  répond → réutiliser le serveur (jamais possédé/tué) et marquer prêt ; sinon
  libérer les providers locaux concurrents, lancer le serveur possédé, attendre
  que `/v1/models`/`/health` indique le modèle chargé (borne 180 s, arrêt du
  processus en cas d'échec).
- `providers/factory.py` : lancement managé avec logs redirigés vers
  `data/nex_agent/basalt.log` (ou fichier equivalent), arrêt propre (SIGTERM,
  délai suffisant pour l'arrêt du moteur), arrêt des processus possédés à la
  sortie propre de SpaghUI (`atexit` ou équivalent), nettoyage au reload de
  `settings.toml` (`old.stop()`).
- `runtime.py` : enregistrement du nettoyage global si nécessaire.
- Tests unitaires sans GPU/réseau : lancement mocké (`Popen`), attente
  chargement bornée, échec de démarrage → process arrêté + erreur, réutilisation
  d'un serveur existant (aucun `Popen`), serveur non possédé jamais tué, arrêt
  au reload/atexit, non-régression PolyStrata (_ensure_upstream inchangé).

Hors périmètre : doc finale/runtime/IRL (T03), `/v1/load`, multi-modèles,
modification de la config Basalt.

## Plan d'attaque

- Faits observés : `bin/basalt` est un lanceur ELF qui utilise `engine/.venv` ;
  `bin/basalt serve --config ... --port ...` démarre le serveur Python
  (`serve.server`) qui lance le moteur (`bin/basalt --serve ...`) et le tue via
  lifeline à l'arrêt ; pas de parent-watch côté serveur. `OpenAIChatAdapter`
  gère déjà génériquement `lifecycle = "managed"` via `runtime.start_managed`
  + `wait_until_ready`, mais `probe_ok` est vrai dès que `/health` répond (avant
  `loaded: true`), les logs vont dans `DEVNULL`, et `ProviderRuntime.stop()`
  n'est pas appelé à la sortie de SpaghUI.
- Étapes :
  1. Résolution commande/config/port + superviseur parent-watch.
  2. `ensure_ready` Basalt : réutilisation / lancement / attente modèle chargé
     bornée / arrêt en échec.
  3. Arrêt propre (factory reload, atexit) + logs managés.
  4. Tests mockés complets.
- Vérification prévue : test avec `probe_ok` faux puis vrai + `Popen` mocké
  vérifie la commande construite (`--config`, `--port`), aucun lancement si
  sonde OK, process tué si la sonde ne devient jamais prête, process tué au
  `stop()`/atexit.

## Critères d'acceptation

- [x] PRD-012 validé (2026-12-28) avant exécution.
- [x] Basalt arrêté : un tour nexAgent le lance et répond ; Basalt déjà lancé :
      réutilisé sans nouveau processus et jamais tué par nexAgent.
- [x] Échec de lancement/chargement : erreur explicite, processus possédé
      arrêté, aucun orphelin.
- [x] Reload settings et sortie propre arrêtent le serveur possédé ; superviseur
      anti-orphelin en cas de mort brutale.
- [x] Tests pack/cœur verts, `check_install.py` OK ; traces et commit atomique
      `[PRD-012/TICKET-02]`.

## Notes / décisions

Implémenté : `basalt_launch_command()`/`supervisor_command()`/`launch_basalt()`
dans `providers/resources.py` (`directory` + `config` + port déduit de
`base_url`, override `command`, erreurs explicites) ; `basalt_supervisor.py`
(transmet SIGTERM/SIGINT et tue le serveur enfant si SpaghUI disparaît) ;
`BasaltAdapter.ensure_ready` (réutilise un serveur répondant à `/health`, sinon
lance un serveur possédé et attend `/health.loaded` borné 180 s, arrêt en
échec) ; `ProviderRuntime.start_managed` redirige les logs Basalt vers
`data/nex_agent/basalt.log`, enregistre `stop()` à `atexit` et laisse 20 s au
serveur pour s'arrêter proprement. Tests : 21 tests Basalt (dont superviseur
réel avec SIGTERM), pack 169/169, cœur 168/168, JS OK,
`check_install.py --mode cuda --require-cuda` OK. Aucun lancement à l'ouverture
de la modale ni à l'inventaire (fallback hors ligne config).
