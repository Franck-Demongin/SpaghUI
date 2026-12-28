# PRD-012 — `nexAgent` : provider Basalt géré (déchargement à la demande et cycle de vie du chargeur)

- Référence : PRD-012
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé
- Date d'ouverture : 2026-12-28
- Validé par l'utilisateur le : 2026-12-28
- Branche : aucune PR — implémentation locale directe sur `main` (précédent
  pack `nex`)
- Point de reprise global : `STATUS.md` (racine du dépôt)

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-012/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2026-12-28. Les
> tickets restent `à faire` jusqu'à leur exécution.

## 1. Contexte et objectif

Le moteur d'inférence Basalt v0.11.0 est installé dans `~/Dev/Basalt/`
(`engine/`, pack `Qwen4-35B-A3B-STQ-4.000bpw-24GB.basalt`, config
`configs/qwen4-stq40.json`, alias `qwen4-stq4`, port 8081) et son provider est
déclaré dans `data/nex_agent/settings.toml` (`kind = "openai-chat"`,
`lifecycle = "external"`). Les smoke-tests chat/thinking/vision/tool calls ont
validé le provider (2026-12-28).

Problème observé : une fois le modèle chargé, Basalt occupe **12,8 GiB de VRAM
et 15,7 GiB de RAM** ; or une génération d'image SpaghUI ne tient pas en VRAM
en même temps. Aujourd'hui nexAgent ne sait ni libérer Basalt ni gérer son
serveur :

- `runtime.release()` (fermeture de la modale, avant consommation par un
  workflow via `nex_agent.process()`, bouton « Release local models ») ne
  traite que `ollama-native` et `spec.lifecycle == "managed"` ; Basalt est
  `openai-chat` + `external`, donc **jamais déchargé**.
- `_release_managed()` appelle en dur l'endpoint PolyStrata
  `/api/models/unload` ; aucune prise en charge de l'API Basalt.
- `lifecycle = "external"` exige un serveur déjà lancé : si Basalt n'est pas
  démarré au lancement de SpaghUI, `ensure_ready` échoue. L'inventaire
  `/v1/models` échoue aussi serveur éteint, donc le modèle est absent du
  sélecteur de la modale et le premier tour ne peut pas déclencher de
  démarrage.

Faits vérifiés dans `~/Dev/Basalt/engine/` (docs + code serveur) :

- `POST /v1/unload` avec `{"model": "qwen4-stq4"}` (ou `{}` s'il n'y a qu'un
  modèle config) arrête le moteur, libère **VRAM + RAM** et garde le serveur
  vivant sur `:8081`. Réponse `200 {"status": "unloaded" | "not loaded", ...}`
  ou `409 {"error": {"type": "model_busy", ...}}` si une requête tourne/attend.
  La requête suivante recharge le modèle automatiquement (~6 s).
- `POST /v1/load {"model": NAME}` charge à l'avance ; `POST /sleep` /
  `POST /wake` ne libèrent que la VRAM (15,7 GiB de RAM conservés, `sleep`
  explicite bloque l'auto-load jusqu'au `wake`) : inadapté à une génération
  d'image sur cette machine (30 GiB RAM).
- `GET /health` renvoie `loaded`/`loading` ; `GET /v1/models` renvoie
  `status.value` (`loaded`/`loading`/`unloaded`/`failed`).
- `bin/basalt serve --config ../configs/qwen4-stq40.json --port 8081` est un
  lanceur ELF qui utilise `engine/.venv` tout seul ; le serveur gère
  SIGTERM/SIGINT et tue son moteur (lifeline PDEATHSIG). Le serveur n'a pas
  de parent-watch vers SpaghUI.

Objectif : ajouter un **kind `basalt` géré** dans nexAgent qui (1) décharge le
modèle Basalt à la demande (avant génération d'image) via `/v1/unload`, et
(2) gère le cycle de vie du serveur : réutilisation d'un serveur déjà lancé,
démarrage à la demande s'il est absent, arrêt propre du serveur possédé, sans
orphelin.

## 2. Périmètre

### Inclus

1. **Kind `basalt` et configuration** (T01) :
   - `kind = "basalt"` dans l'allowlist providers, adapter héritant
     d'`OpenAIChatAdapter` (OpenAI Chat Completions + `/health` + `/props`) ;
   - défauts : `base_url = "http://127.0.0.1:8081/v1"`, `lifecycle = "managed"`,
     `probe_path = "/health"`, `capacity_path = "/props"`, `local = true`,
     `check_models = false`, `session_header = "x-session-id"` ;
   - clés de lancement `directory = "~/Dev/Basalt"` + `config = "configs/qwen4-stq40.json"`
     (port déduit de `base_url`) ; `command` explicite reste un override ;
     erreurs explicites si binaire/config absents ;
   - capabilities `thinking`/`vision`/`seed`/`temperature` déclarées dans
     `settings.toml` conservées (pas de sonde thinking/vision obligatoire en
     v1) ;
   - inventaire hors ligne : si `/v1/models` est injoignable, renvoyer un
     descripteur synthétique depuis `default_model`/`models` déclarés
     (source `config`, capabilities config) pour que le provider reste
     sélectionnable dans la modale ; le serveur up fournit l'inventaire réel.
2. **Déchargement à la demande et contrat `busy`** (T01) :
   - `POST /v1/unload {"model": NAME}` via `unload_basalt_model()` dans
     `providers/resources.py` (URL dérivée de `base_url`, bearer si clé) ;
   - `_release_managed()` dispatch par `spec.kind` (`polystrata` →
     `/api/models/unload`, `basalt` → `/v1/unload`), sans régression ;
   - chemins existants branchés : fermeture de la modale (`all:false`),
     consommation par un workflow (`nex_agent.process()`), bouton
     « Release local models » (`all:true`), filtre `provider` ;
   - le serveur reste actif, comme pour PolyStrata ; seul le modèle est
     déchargé (Basalt libère alors la VRAM et la RAM du moteur) ; requête
     suivante = rechargement automatique (~6 s) ; jamais d'arrêt du serveur
     sur un simple unload ;
   - contrat `busy` précisé en décision D3 (409 `model_busy`, `busy_servers`,
     nouvelle tentative, comportement avant génération d'image).
3. **Cycle de vie managé** (T02) :
   - `ensure_ready` : si `/health` répond (serveur lancé à la main ou non),
     réutiliser le serveur et le marquer prêt (jamais tué par nexAgent) ;
     s'il est éteint, lancer un serveur possédé avec
     `engine/bin/basalt serve --config <directory>/<config> --port <port base_url>`,
     attendre que le modèle soit chargé (`/v1/models`/`/health`, borne 180 s),
     en échec arrêter le processus et lever une erreur explicite ;
   - pas de lancement à l'ouverture de la modale ni pour l'inventaire : le
     démarrage n'a lieu qu'au premier tour de chat/repair nécessaire ;
   - arrêt du serveur possédé : à la rechargement de `settings.toml`
     (`factory.stop()`) et à la sortie propre de SpaghUI (`atexit`) ; jamais
     d'arrêt du serveur non possédé ;
   - anti-orphelin en cas de mort brutale de SpaghUI : petit superviseur
     (parent-watch, équivalent `STRATA_EXIT_WITH_PARENT` de PolyStrata) ou
     stratégie équivalente documentée ;
   - logs du serveur managé dans `data/nex_agent/basalt.log` (au lieu de
     `DEVNULL`) ;
   - `factory`/`runtime` : nettoyage des processus possédés, timeout d'arrêt
     adapté à Basalt (SIGTERM → arrêt moteur).
4. **Tests, documentation, runtime et validation IRL** (T03) :
   - tests unitaires sans GPU/réseau (unload 200/409/erreurs, release
     `all:false`/`all:true`/`provider`, lancement managé mocké, réutilisation
     serveur existant, inventaire hors ligne, arrêt à la sortie, non-régression
     PolyStrata/Ollama) ;
   - docs : README `nex_agent`, `settings.example.toml`, README pack,
     `CHANGELOG.md`, `STATUS.md`, PRD/tickets ;
   - runtime recopié dans `data/custom_nodes/nex/` (redémarrage SpaghUI à la
     charge de l'utilisateur), `data/nex_agent/settings.toml` local aligné
     (`kind = "basalt"`, `directory`, `config`) ;
   - validation IRL bornée : Basalt arrêté → premier message le démarre ;
     génération d'image après nexAgent sans OOM (VRAM rendue) ; reprise d'un
     chat → rechargement automatique ; bouton Release ; fermeture/arrêt.

### Exclus (hors périmètre)

- Modification du cœur SpaghUI, nouvelle dépendance, modification de
  `~/Dev/Basalt/` (configs, moteur, packs).
- `/sleep`/`/wake` comme mode de libération par défaut (gardent la RAM et
  bloquent l'auto-load) ; timers `idle-sleep`/`idle-unload` imposés dans la
  config Basalt.
- Routeur multi-modèles Basalt, bascule de modèle à chaud, téléchargement de
  packs, chargement explicite via `/v1/load` (l'auto-load à la requête suffit).
- Arrêt/redémarrage d'un serveur Basalt lancé manuellement (seul son modèle est
  déchargé).
- Nouveau bouton UI par provider ou refonte de la modale (le bouton
  « Release local models » existant et les releases automatiques suffisent ;
  le texte de statut inclut les providers déchargés/busy).
- Tests GPU dans la suite unitaire (smoke/IRL manuel uniquement).

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/` (providers, runtime, web, tests, docs) ;
  bibliothèque standard uniquement (`urllib`, `subprocess`, `tomllib`).
- Conserver les contrats providers existants et le comportement PolyStrata /
  Ollama (non-régression testée) ; `data/nex_agent/settings.toml` est ignoré
  par git.
- Tests sans GPU ni réseau : `urlopen`/`Popen`/sondes mockés ; toute
  correction apporte un test qui peut échouer (C-007).
- Gates : `.venv/bin/python -m unittest discover -s custom_packs/tests`,
  `.venv/bin/python -m unittest discover -s spaghui_app/tests`,
  `check_install.py --mode cuda --require-cuda` (ou `--mode cpu`),
  `node --check` si JS modifié, lint brain si `brain/` modifié.
- Runtime : après modification, copier `custom_packs/nex/` vers
  `data/custom_nodes/nex/` ; redémarrage SpaghUI à la charge de l'utilisateur
  (l'agent ne gère pas le serveur SpaghUI).
- Arrêt propre du serveur managé : Basalt gère SIGTERM/SIGINT et tue son
  moteur ; prévoir un délai d'arrêt suffisant et vérifier l'absence de
  processus orphelin.
- Aucune opération longue/GPU non bornée pendant les tests unitaires ; la
  validation IRL (chargement 28,5 GiB ~6 s, un run d'image) est annoncée et
  faite avec l'utilisateur.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Mode `/sleep` + `/wake` pour libérer seulement la VRAM | écarté v1 | garde 15,7 GiB RAM, bloque l'auto-load ; à réévaluer si un besoin VRAM-only apparaît |
| Sonde automatique `thinking`/`vision` depuis `/v1/models` (efforts, modalités) | reporté | les capabilities déclarées suffisent en v1 |
| Bouton « Unload » par provider dans la modale | reporté | « Release local models » + releases auto suffisent |
| Clé générique `unload_path` pour d'autres serveurs `openai-chat` | reporté | kind `basalt` dédié en v1 |
| Routeur multi-modèles Basalt / bascule à chaud | reporté | config v2 mono-modèle actuelle |
| Configurer `idle-unload` côté Basalt | hors outil | réglage utilisateur de la config Basalt |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Kind dédié | tranché (utilisateur) | Créer `kind = "basalt"` (et non surcharger `openai-chat`). | 2026-12-28 |
| 2 | Libération du modèle | tranché (utilisateur, PRD validé) | Utiliser `POST /v1/unload {"model": NAME}` ; comme pour PolyStrata, le serveur reste actif et seul le modèle est déchargé de la VRAM (Basalt libère VRAM + RAM du moteur) ; la requête suivante recharge (~6 s) ; pas de `/sleep`. | 2026-12-28 |
| 3 | Contrat `busy` | tranché (PRD validé) | Voir détail ci-dessous (D3). | 2026-12-28 |
| 4 | Cycle de vie managé | tranché (PRD validé) | `lifecycle = "managed"` par défaut ; `directory` + `config` (port déduit de `base_url`, `command` override) ; serveur déjà lancé réutilisé et jamais tué ; serveur possédé arrêté au reload settings et à la sortie propre + superviseur anti-orphelin ; logs `data/nex_agent/basalt.log`. | 2026-12-28 |
| 5 | Démarrage à la demande | tranché (PRD validé) | Pas de lancement à l'ouverture de la modale ni pour l'inventaire ; fallback d'inventaire hors ligne depuis la config ; lancement au premier tour de chat/repair. | 2026-12-28 |
| 6 | Branche | tranché (PRD validé) | Implémentation locale directe sur `main` sans PR (précédent PRD-007 à PRD-011). | 2026-12-28 |
| 7 | Validation finale | tranché (PRD validé) | Gates + recopie runtime + validation IRL utilisateur (arrêt/démarrage, unload avant image, rechargement) avant clôture. | 2026-12-28 |

### D3 — Contrat `busy` (validé avec le PRD)

Déclencheur : Basalt répond `409 {"error": {"type": "model_busy", ...}}` quand
une requête est en cours ou en file, ou pendant un chargement/déchargement.

| Chemin | Comportement |
|---|---|
| `POST /api/nex_agent/release` (peu importe `all`) | `409` → résultat `busy` : provider ajouté à `busy_servers`, paire locale conservée pour une nouvelle tentative, serveur non tué, modèle laissé chargé, aucune exception non gérée. `200 unloaded`/`not loaded` → succès (`unloaded_servers`, paire retirée). `5xx`/timeout/autre `4xx` → `busy` conservateur, sauf processus possédé déjà mort/arrêté (`stopped_servers`). |
| Fermeture modale (`all:false`) | Best-effort silencieux comme aujourd'hui ; si busy, la paire reste touchée et la prochaine libération réessaie. |
| Bouton « Release local models » (`all:true`) | Aucun blocage ni retry ; statut UI affiche `managed models unloaded: … · busy: …` (inclut Basalt). |
| Avant génération d'un workflow (`nex_agent.process()`) | Libération synchrone ; si le provider est `busy` parce qu'un tour nexAgent actif cible ce modèle, arrêter/annuler ces tours et attendre leur fin (borne ~10 s), puis réessayer l'unload une fois. Si toujours `busy` (ex. requête externe), le nœud échoue explicitement (`NEX_AGENT_RELEASE_BUSY`) avant les nœuds de diffusion plutôt que de laisser la VRAM occupée et risquer un OOM. |

Un tour nexAgent terminé/arrêté libère la voie : la libération suivante
(fermeture, bouton, nouveau run) réussit. Aucun kill de serveur sur `busy`.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Kind `basalt`, déchargement `/v1/unload` et contrat `busy`](tickets/TICKET-01-kind-basalt-unload.md) | — | validé |
| T02 | [Cycle de vie managé du serveur Basalt (démarrage à la demande, arrêt propre)](tickets/TICKET-02-cycle-vie-manage.md) | T01 | validé |
| T03 | [Tests complémentaires, documentation, runtime et validation IRL](tickets/TICKET-03-tests-docs-irl.md) | T02 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2026-12-28).
- [x] Tous les tickets validés (gate au vert, commit référencé).
- [x] Critères de réussite observés (preuve : tests, smoke, IRL) : Basalt
      arrêté au lancement de SpaghUI → premier message nexAgent le démarre ;
      après nexAgent, un run d'image passe sans OOM (VRAM rendue) ; un nouveau
      message recharge le modèle automatiquement ; bouton Release et fermeture
      de modale déchargent ; serveur possédé arrêté à la sortie de SpaghUI
      (vérifié : aucun processus Basalt/superviseur, port 8081 libre, log
      `stopped`).
- [x] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, README
      `nex_agent`, `settings.example.toml`, PRD/tickets).
- [x] Merge vers la branche stable **après accord explicite** — sans objet :
      implémentation locale directe sur `main` (décision D6), aucun push.

## 7. Validation et clôture

Validé et terminé le 2026-12-28 : T01–T03 livrés (kind `basalt` managed,
déchargement `/v1/unload` + contrat `busy`, cycle de vie du chargeur avec
démarrage à la demande/superviseur/logs/arrêt propre, inventaire hors ligne,
docs/runtime). Gates vertes (pack 169/169, cœur 168/168, JS OK,
`check_install.py --mode cuda --require-cuda` OK, lint brain 12 notes / 0 erreur) ;
validation IRL utilisateur confirmée le 2026-12-28, serveur proprement arrêté à
la sortie de SpaghUI. Commits : `17cd9fa` (T01), `7264a72` (T02), `cbf56db` +
commit de clôture (T03). Aucun push.
