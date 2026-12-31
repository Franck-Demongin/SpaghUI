# ETUDE-005 — `nexAgent` : architecture providers, inventaire et cycle de vie des modèles

> Mécanisme « Étude » : demandes exploratoires ou sujets flous/vaste, plus
> légers qu'un PRD. Pas de tickets ; le livrable est le document ci-dessous +
> l'implémentation si validée. Numérotation `ETUDE-NNN` attribuée au lancement
> (compteur propre, distinct de `PRD-NNN`). Conduite du mécanisme et frontière
> étude-vs-PRD : `docs/etudes/README.md`.
>
> **Gate (C-003)** : une étude à l'état `brouillon` est une **proposition**.
> Aucune implémentation (§6), aucune branche et aucun code/commit avant validation
> explicite de l'étude par l'utilisateur (accord sur §4-§5).

- Référence : ETUDE-005
- État : validé
- Date : 2026-12-31
- Demandeur : utilisateur
- Validée par l'utilisateur le : —
- Branche (si implémentation) : —

## 1. Demande

Incident déclencheur : après mise à jour du serveur **Basalt v0.12.0** et ajout
du modèle **Muse-Glimmer-1.5** (`configs/muse-stq30.json`, alias `muse-stq30`),
Basalt fonctionne côté serveur mais le nouveau modèle n’apparaît pas dans le
sélecteur de modèles du provider `basalt` de `nexAgent`.

L’utilisateur a contesté le premier diagnostic (« la config nexAgent reste
figée sur `qwen4-stq40.json` ») comme explication satisfaisante : les modèles
locaux sont interchangeables à chaud côté Basalt, et une modification du
serveur ne devrait pas obliger à modifier la configuration de nexAgent. Il a
demandé une **review intraitable de l’architecture providers** puis la création
de cette **étude préliminaire** reprenant et mettant en forme les résultats de
l’analyse avant tout PRD/code, le système n’étant pas acceptable pour une
preview publique dans cet état.

Périmètre étudié : socle providers de `nexAgent` (`providers/config.py`,
`providers/adapters.py`, `providers/factory.py`, `providers/resources.py`,
`providers/http.py`, `runtime.py`, `routes.py`, UI `web/nex_agent/index.js`,
tests `custom_packs/tests/test_nex_agent_*.py`) et confrontation au serveur
Basalt v0.12.0 installé localement (`~/Dev/Basalt/`), sans le modifier.

Points à trancher (§5) :

- **Bloquants** :
  - source de vérité de l’inventaire Basalt (configs sur disque, serveur actif,
    union des deux) et contrat commun aux providers ;
  - contrat de sélection/validation/bascule d’un modèle (`ensure_ready` ciblé,
    modèle effectivement servi, multi-modèles) ;
  - source des capacités par modèle (modalités, thinking, fenêtre de contexte,
    état chargé/échoué) ;
  - politique de libération des ressources locales (multi-modèles, échecs non
    silencieux) ;
  - périmètre de compatibilité Basalt/PolyStrata/Ollama/OpenCode et découpage
    en PRD(s).
- **Non bloquants** :
  - emplacement et convention de découverte des configs Basalt ;
  - durée de vie/cache de l’inventaire et granularité du rafraîchissement UI ;
  - nommage affiché (alias vs nom de fichier vs label) ;
  - niveau de compatibilité avec Basalt v0.11.
- **Arbitrages** :
  - correctif incrémental ciblé Basalt vs refonte du contrat providers ;
  - maintien du modèle « serveur managé lié à une config » vs résolution
    `modèle → config` à la demande ;
  - traitement des serveurs externes déjà lancés et des ports occupés ;
  - gestion multi-modèles et de la mémoire VRAM/RAM avant génération d’image.

Contraintes : aucune modification de code, de config runtime ni de
`~/Dev/Basalt/` dans le cadre de cette étude ; gate C-003 respectée (étude
`brouillon`, pas de ticket, pas d’implémentation sans validation §4–§5) ;
travail limité au fork local, sans PR amont.

## 2. Recherches

Sources consultées :

- `brain/` via `documentaliste` (`search.py` « nexAgent providers inventaire
  Basalt modèles », « Basalt », « PolyStrata ») : **aucune note dédiée** à
  l’architecture providers ; seule la note `notes/polystrata-vision.md` touche
  la vision PolyStrata. Base factuelle constituée par le code, les docs/PRD et
  les observations locales.
- Code : `custom_packs/nex/nex_agent/providers/*`, `runtime.py`, `routes.py`,
  `web/nex_agent/index.js`, `sessions.py`.
- Docs/PRD : `ETUDE-004`, `PRD-012-nex-agent-basalt-managed`, `PRD-026`,
  `README.md` du pack `nex`, `CONVENTIONS.md`, `STATUS.md`.
- Tests : `custom_packs/tests/test_nex_agent_basalt.py`,
  `test_nex_agent_providers.py`, `test_nex_agent_release_switch.py`,
  `test_nex_agent_routes.py`, `test_nex_agent_ui_*.py`,
  `test_nex_agent_context_capacity.py`.
- Données locales (lecture seule) : `data/nex_agent/settings.toml`,
  `data/nex_agent/basalt.log`, `~/Dev/Basalt/configs/qwen4-stq40.json`,
  `~/Dev/Basalt/configs/muse-stq30.json`, sources serveur
  `~/Dev/Basalt/engine/serve/*.py`, `engine/bin/basalt --version` → `v0.12.0
  (09a63c2896)`.

### 2.1 Chaîne exacte de l’incident

1. `data/nex_agent/settings.toml` déclare toujours :
   `config = "configs/qwen4-stq40.json"`, `default_model = "qwen4-stq4"`.
2. `~/Dev/Basalt/configs/muse-stq30.json` existe (créé après la config nexAgent)
   avec `"alias": "muse-stq30"`.
3. `data/nex_agent/basalt.log` montre que nexAgent a lancé
   `qwen4-stq4` sur `http://127.0.0.1:8081/v1` ; l’inventaire en ligne ne
   contient donc que `qwen4-stq4`.
4. `BasaltAdapter.list_models()` ne lit jamais le JSON de config Basalt ni les
   autres configs ; il interroge seulement `/v1/models` du serveur actif, ou
   fabrique un fallback depuis `spec.default_model`/`spec.models`
   (`providers/adapters.py:463-470`, `541-559`).
5. `basalt_launch_command()` lance un seul fichier `--config
   <directory>/<spec.config>` (`providers/resources.py:249-278`).
6. Le nom servi par Basalt est l’`alias` (`muse-stq30`), pas le nom du pack
   (`muse-glimmer-1.5`). L’UI n’affiche ni alias, ni fichier de config, ni
   provenance.
7. Le PRD-012 indiquait explicitement comme exclus/reportés le routeur
   multi-modèles Basalt, la bascule à chaud et les sondes `thinking`/`vision`
   depuis `/v1/models` (`docs/prds/PRD-012-nex-agent-basalt-managed/PRD.md:142-143,179-182`) ;
   le README indique « Testé avec Basalt v0.11.0 » (`README.md:115`).

**Constat** : l’explication « config figée » est vraie pour le **lancement
managé par nexAgent**, mais elle pointe un défaut plus profond : nexAgent n’a
pas de contrat de découverte ni de résolution `modèle → config`, et traite un
serveur multi-modèles v0.12 comme un serveur mono-modèle v0.11.

### 2.2 État réel du socle providers (faits vérifiés)

#### Inventaire et provenance

- `OpenAIChatAdapter.list_models()` ne lit que `id`/`name` des entrées
  `/v1/models` et applique les capacités statiques `resolve_capabilities(spec,
  ident)` (`adapters.py:244-275`).
- `BasaltAdapter` hérite de ce comportement ; aucun parsing des champs v0.12
  `reasoning`, `architecture.input_modalities`, `context_length`, `meta.n_ctx`,
  `status.value`, `status.error`, `kv` (`adapters.py:448-539` vs
  `~/Dev/Basalt/engine/serve/service_core.py:208-233`).
- Fallback Basalt hors ligne : `_offline_models()` ne prend que
  `spec.default_model` + clés `spec.models` ; retourne un `InventoryResult` sans
  erreur (`adapters.py:463-470`, `541-559`). Les erreurs 401/500/réseau/format
  sont donc masquées.
- Côté PolyStrata, `list_models()` énumère les modèles installés via
  `strata.py models list` et `_probe_vision()` par modèle
  (`adapters.py:670-705`, `resources.py:45-95`) ; il existe
  `select_upstream_model(directory, model)` (`resources.py:89-142`), sans
  équivalent Basalt.
- Côté Ollama, `list_models()` reconstruit `CapabilitiesSpec` sans reporter
  `context_window` (`adapters.py:387-391`).

#### Capacités par modèle

- Basalt : `probe_thinking()` n’est pas surchargé, `describe_vision()` hérite du
  statique ; `probe_context()` interroge `/props` **sans** `?model=`
  (`adapters.py:524-539`) alors que Basalt v0.12 accepte `?model=` et que
  `/props` sans paramètre décrit `router.shown()`
  (`~/Dev/Basalt/engine/serve/handler_pages.py:87-105`).
- Le cache de contexte est de 60 s par `(provider, model)` (`factory.py:316-336`) ;
  le descripteur thinking est mis en cache sans TTL (`factory.py:502-518`).
- Les lignes `/v1/models` en échec (`status.value = "failed"`) restent listées
  comme éligibles sans erreur.

#### Validation et sélection de modèle

- `ProviderFactory.check_models()` est défini mais **aucun appelant** dans le
  pack (`factory.py:554-576`) ; `check_models=False` par défaut pour Basalt et
  PolyStrata (`adapters.py:457`, `574`).
- `_validate_session_config()` ne fait que `factory.resolve()` + thinking
  (`runtime.py:271-305`) : aucun contrôle d’existence dans l’inventaire, de
  capacité, ou d’adéquation à la config serveur.
- `runtime.ensured` est un booléen définitif (`factory.py:79-84`) ; tous les
  adapters retournent immédiatement quand il est vrai (`adapters.py:295-297`,
  `432-434`, `472-474`, `720-722`), même si le processus managé est mort ou si
  le serveur externe a changé de config.
- `BasaltAdapter.ensure_ready()` ne compare jamais `desired_model` au serveur ;
  `_wait_loaded()` vérifie seulement `payload["loaded"] is True`, pas
  `payload["model"] == desired` (`adapters.py:472-511`).
- PolyStrata : `switch_polystrata_model()` existe et `allow_model_switch` est
  paramétré, mais `allow_model_switch=True` n’est **jamais** passé dans
  `runtime.py` (`runtime.py:1280`, `1322`, `1729` vs `factory.py:578-595`) ;
  `effective_model` est enregistré après `build_session()`, donc `chat.model`
  garde le modèle demandé et le tour suivant peut silencieusement utiliser un
  autre modèle (`runtime.py:696-700`, `factory.py:398-414`, `adapters.py:720-738`).

#### Cycle de vie, erreurs et ressources

- `probe_ok()` considère toute réponse HTTP, **y compris 401/403/404/500**,
  comme prête (`providers/http.py:45-54`).
- `request_json()` écrase toutes les erreurs (statut, corps, JSON invalide,
  réseau) en `None` (`providers/http.py:14-42`).
- Un serveur Basalt externe ou un processus managé réutilisé n’est pas vérifié
  (identité, version, config, modèle servi) ; un port occupé par un autre
  service HTTP est accepté.
- `unload_basalt_model(..., "")` envoie `{}` (`resources.py:297-349`). Or Basalt
  v0.12, sans `model`, cible `router.shown()` uniquement
  (`~/Dev/Basalt/engine/serve/handler.py:672-702`). `release(all=True)` et
  `release_competing_resources()` utilisent ce chemin (`runtime.py:1749-1765`,
  `1816-1839`, `adapters.py:513-522`), et ce dernier avale les exceptions
  (`except Exception: pass`).
- Un 404 sur un alias obsolète pendant un release ciblé est transformé en
  `status="error"`, puis `probe_ok(/health)` vrai le transforme en `busy`
  retryé (`runtime.py:1768-1795`), bloquant la paire.
- `ModelDescriptor` déclare `loaded`, `current`, `error` mais `as_dict()` ne les
  expose pas et les adapters ne les remplissent jamais (`adapters.py:75-106`).

#### Rechargement de configuration et performances

- `AgentRuntime.factory()` surveille seulement `mtime_ns`/`size` de
  `settings.toml` (`runtime.py:157-185`) ; tout changement appelle
  `old.stop()` (`runtime.py:180-184`), qui tue les serveurs managés possédés
  (`factory.py:131-141`), sans garde de tour actif. Les changements dans
  `~/Dev/Basalt/configs/*.json` ne sont pas surveillés.
- La route `GET /api/nex_agent/providers` est `async def` mais appelle
  synchroniquement `providers_payload()` (`routes.py:44-49`), qui boucle sur
  tous les providers (`runtime.py:187-240`) : appels réseau 2,5 s, sous-processus
  PolyStrata jusqu’à 20 s (`resources.py:45-95`), `_probe_vision()` par modèle
  (`adapters.py:670-705`), sans cache ni parallélisation.

#### UI et tests

- L’UI ne montre ni `source`, ni état chargé/échec, ni alias/fichier de config,
  ni erreur par modèle ; elle affiche les fallbacks comme sélectionnables et
  rafraîchit uniquement sur ouverture/action manuelle (`index.js:963-1008`,
  `1425-1450`, `2077`).
- `defaultsForProvider()` et `ProviderFactory.resolve()` appliquent deux
  politiques de modèle par défaut différentes (`index.js:910-923` vs
  `factory.py:276-290`) ; `resolve()` et `default_model_for()` n’ont pas le même
  ordre de priorité (`factory.py:276-284` vs `479-487`).
- Les tests Basalt (529 lignes) sont verrouillés sur `configs/qwen4-stq40.json`
  / `qwen4-stq4` (`test_nex_agent_basalt.py:40-61`) et valident le fallback
  silencieux comme comportement attendu (`:182-195`). Aucun test ne couvre :
  lecture d’un JSON de config Basalt, `models[]` multiple, alias, champs v0.12,
  `/props?model=`, health multi-modèles, unload multi, crash/port étranger,
  reload settings pendant un tour, `allow_model_switch=True`, ni latence de
  l’inventaire.

### 2.3 Synthèse des faiblesses (matrice)

| Réf | Faiblesse | Preuves principales | Impact |
|---|---|---|---|
| F-01 | Aucune découverte des configs/modèles Basalt hors serveur actif | `adapters.py:463-470,541-559` ; `resources.py:249-278` ; PRD-012 `142-143,182` | Nouveau modèle/config invisible sans édition nexAgent ou serveur déjà lancé avec le bon config |
| F-02 | Fallback hors ligne silencieux/mensonger | `adapters.py:463-470,541-559` ; `runtime.py:209-226` ; `index.js:985-1008` | Panne/auth/mauvaise config indistinguables ; modèle « disponible » à tort |
| F-03 | Modèle sélectionné non validé/non basculé | `adapters.py:472-511,720-755` ; `runtime.py:696-700,1280,1322,1729` ; `factory.py:398-414` | Mauvais modèle servi/envoyé, bascule PolyStrata inopérante, erreurs tardives |
| F-04 | Capacités, contexte, thinking, vision par modèle ignorés | `adapters.py:244-275,448-539` ; `factory.py:316-336` ; `/v1/models` v0.12 | Badges faux, compaction sur mauvaise fenêtre, images/thinking refusés au runtime |
| F-05 | Release/unload multi-modèles faux et best-effort silencieux | `resources.py:297-349` ; `runtime.py:1749-1795,1816-1839` ; `adapters.py:513-522` ; handler Basalt `672-702` | VRAM/RAM non libérée, workflow poursuit malgré le risque OOM, alias obsolète = busy infini |
| F-06 | `check_models` mort, validation session absente | `factory.py:554-576` ; `runtime.py:271-305,641-700` ; `adapters.py:457,574` | Fautes/alias supprimés persistés, erreurs provider au runtime |
| F-07 | Cycle de vie serveur non fiable | `http.py:14-54` ; `adapters.py:295-315,472-491` ; `factory.py:79-141` | Faux positifs HTTP, crash ignoré, port étranger accepté, pas de récupération |
| F-08 | Reload settings destructif/non atomique | `runtime.py:157-185,307-327` | `touch` settings tue un serveur pendant un tour ; configs Basalt non surveillées |
| F-09 | Observabilité/contrat `ModelDescriptor` incomplets | `adapters.py:75-106` ; `runtime.py:187-240` ; `index.js:963-1008` | Impossible de diagnostiquer source/état/erreur depuis l’UI |
| F-10 | Inventaire synchrone bloquant/coûteux | `routes.py:44-49` ; `runtime.py:187-240` ; `resources.py:45-95` ; `adapters.py:670-705` | Modale/event loop bloqués par provider lent ou mort |
| F-11 | Ressources locales incomplètes en multi-modèles | `runtime.py:686-700,742-750,1816-1839` ; `adapters.py:432-434,513-522` | Modèles résidents accumulés, release sur mauvais couple |
| F-12 | Alias/nom de fichier/`default_model` confondus | `index.js:910-923,985-1008` ; `factory.py:276-290,479-487` | `muse-glimmer-1.5` introuvable alors que `muse-stq30` existe ; défauts incohérents UI/serveur |
| F-13 | Dette/contrats morts | `adapters.py:159-161,566-568` ; `config.py:476-478,525-534` ; `factory.py:554-576` | Architecture apparente sans consommateurs réels ; pièges futurs |
| F-14 | Tests/docs verrouillés sur v0.11 mono-modèle | `test_nex_agent_basalt.py:40-61,182-195` ; `README.md:115` ; PRD-012 | Gates vertes alors que la contrat v0.12 est cassé |

## 3. Analyse de faisabilité

### 3.1 Ce qui est possible sans changer de socle

Correctifs ciblés possibles rapidement :

- lire le JSON pointé par `spec.config` et en extraire `models[].alias` pour
  enrichir l’inventaire hors ligne ;
- afficher l’alias/la provenance et corriger le message d’erreur ;
- passer `allow_model_switch=True` dans les appels runtime PolyStrata et
  vérifier le modèle chargé ;
- appeler `/props?model=` et parser les champs `/v1/models` v0.12 ;
- envoyer un nom de modèle explicite à `/v1/unload` pour chaque modèle touché.

Mais ces correctifs laissent intact le problème de fond : **aucun contrat
commun** ne définit ce qu’est un inventaire fiable, un modèle servi, un modèle
chargé, une capacité par modèle, ou un cycle de vie serveur. Les trous se
reproduiront au prochain provider ou à la prochaine version de Basalt/PolyStrata.

### 3.2 Options d’architecture

| Option | Contenu | Avantages | Risques / limites |
|---|---|---|---|
| **A — Patch minimal Basalt** | Lire `config` JSON, corriger alias/fallback, unload par modèle, parser quelques champs v0.12 | Rapide, faible diff | Laisse `allow_model_switch` mort, `runtime.ensured` toxique, capacités statiques OpenAI/Ollama, inventaire bloquant, UI sans provenance ; ne résout pas la classe de bugs |
| **B — Contrat providers explicite (recommandé)** | Introduire un contrat d’inventaire/lifecycle par adaptateur : résolution de config/modèle, métadonnées par modèle, état serveur/modèle, `ensure_ready(desired)` vérifié, release ciblé, erreurs structurées, payload UI enrichi, tests v0.12 | Corrige la cause racine et les autres providers ; compatible évolution v0.13+ ; testable sans GPU | Refactor transverse (adapters/factory/runtime/UI/tests), nécessite de trancher la compatibilité v0.11 et le découpage PRD |
| **C — Refonte plugin complète** | Chaque provider fournit un module découverte + lifecycle + capacités + protocole, chargé dynamiquement | Très extensible | Surdimensionné pour le besoin immédiat ; risque de repousser la livraison preview |

**Recommandation** : option **B**, structurée en deux lots pour limiter le
risque :

1. **Socle contrat + inventaire + capacités** (adapters/factory/resources,
   résolution `modèle → config` Basalt, parsing v0.12, erreurs structurées,
   validation session, tests unitaires) ;
2. **Lifecycle + ressources + UI + performance** (machine d’état serveur,
   `ensure_ready(desired)`, reload sûr, release par modèle, inventaire
   asynchrone/caché, provenance/état UI, tests d’intégration bornés).

### 3.3 Contraintes et risques

- **Basalt v0.12 vs v0.11** : v0.12 apporte le multi-modèles, `/v1/models`
   enrichi, `/props?model=`, `/v1/unload` par modèle. Le contrat doit soit
   détecter la version/capacités du serveur, soit assumer une version minimale
  explicite ; sinon régression silencieuse.
- **Modèle externe déjà lancé** : nexAgent ne doit pas tuer un serveur non
  possédé, mais doit vérifier son identité et sa config/modèle servi ; en cas
  d’incompatibilité, refuser clairement ou demander l’arrêt/redémarrage.
- **Configs multiples** : si Basalt v0.12 peut charger plusieurs modèles dans un
  même JSON, la découverte doit distinguer « config active » et « configs
  disponibles » ; lancer un serveur par config ou un serveur multi-modèles est
  un arbitrage à trancher.
- **Alias** : le nom servi peut être l’alias ou le nom de fichier ; l’UI doit
  afficher l’identifiant servi et le nom lisible sans ambiguïté.
- **Mémoire** : libérer explicitement chaque modèle chargé avant une génération
  d’image reste critique sur 16 Go VRAM / 30 GiB RAM ; un échec d’unload ne doit
  pas être silencieux.
- **Performances** : ne pas introduire de sous-processus ou de balayage complet
  à chaque ouverture de modale ; cache/TTL et refresh par provider.
- **Tests** : la majorité des scénarios peuvent être testés sans GPU/réseau
  (mocks HTTP/configs/processus) ; prévoir un test IRL borné Basalt v0.12.

## 4. Proposition

Proposition de cible (à valider/amender) :

### 4.1 Contrat d’inventaire

- Un `ModelDescriptor` complet et sérialisé : identifiant servi, alias/label,
  fichier source/config (provenance), source (`probe/config/fallback`), état
  (`ready/loading/unloaded/failed/unknown`), erreur, capacités par modèle
  (`streaming/tools/usage/seed/temperature/vision/thinking/context_window`),
  local, `eligible_agent`.
- Un `InventoryResult` qui ne masque jamais une panne : erreurs typées
  (`unavailable`, `auth`, `format`, `empty`, `config`) + éventuellement un
  inventaire dégradé explicitement marqué, jamais un succès silencieux.
- Chaque adaptateur est responsable de la découverte de son provider :
  - **Basalt** : lire le(s) JSON de config (`models[]`: alias, fichier,
    max-context, vision, etc.) et interroger `/v1/models` ; union/déduplication
    avec provenance ; résolution `modèle → config` pour le lancement ;
  - **PolyStrata** : conserver l’inventaire installé, corriger le switch et le
    release ; éviter les N×2 probes synchrones ;
  - **Ollama/OpenAI/OpenCode** : préserver les capacités par modèle sondées et
    signaler explicitement les capacités inconnues.

### 4.2 Cycle de vie et sélection

- Remplacer le booléen `runtime.ensured` par un état vérifiable : processus
  possédé (pid/exit), serveur joignable + identifié (service/version), modèles
  disponibles, modèle chargé.
- `ensure_ready(desired_model)` doit :
  1. réveiller/probe le serveur ;
  2. vérifier que le modèle existe dans l’inventaire serveur ;
  3. le cas échéant basculer/charger explicitement (`/v1/load` ou requête
     d’amorçage selon provider) ou refuser ;
  4. retourner le modèle effectivement servi, que le tour utilise sans
     divergence avec la session.
- Interdire les courses `build_session()` avant `ensure_ready()` ; la session
  et le tour doivent enregistrer le modèle validé.

### 4.3 Capacités par modèle

- Parser les métadonnées Basalt v0.12 (`/v1/models` et `/props?model=`) :
  `reasoning.supported_efforts`, `architecture.input_modalities`,
  `context_length`/`meta.n_ctx`, `status`. Utiliser ces valeurs dans l’UI, la
  validation des pièces jointes, le thinking et la compaction.
- En l’absence de métadonnée, ne pas inventer une capacité : afficher
  `inconnu`/déclaré config et éviter les promesses fausses.

### 4.4 Ressources et erreurs

- Release par modèle réellement chargé ; pour Basalt, cibler chaque modèle
  (ou vérifier une API « unload all ») et contrôler l’état après coup.
- Ne plus avaler les échecs d’unload dans `release_competing_resources()` :
  remonter l’erreur ou refuser le lancement concurrent.
- Distinguer dans l’UI et les logs : serveur éteint, port occupé, auth refusée,
  modèle absent, modèle en échec, modèle déchargé.

### 4.5 Runtime, configuration et UI

- Changer de config/redémarrer un provider sans tuer un tour actif : reload
  atomique, garde de tour, invalidation des caches.
- Valider les couples `provider/model` à la création/modification de session et
  au début du tour ; sessions orphelines explicitement réparables.
- Inventaire non bloquant (cache/TTL, parallélisation, timeouts bornés, refresh
  par provider) et UI affichant provenance/état/erreur/alias + rafraîchissement.
- Mettre à jour README/PRD-012/tests vers le contrat v0.12 (et décider du sort
  de v0.11).

### 4.6 Découpage indicatif (à trancher après validation)

- **PRD-027 (socle)** : contrat d’inventaire + capacités par modèle + Basalt
  discovery/config mapping + validation session + tests.
- **PRD-028 (lifecycle/ressources/UI)** : machine d’état serveur,
  `ensure_ready(desired)`, unload ciblé, reload sûr, inventaire non bloquant,
  UI provenance/état, tests d’intégration.

Découpage validé le 2026-12-31 : ces deux lots correspondent à PRD-027 et PRD-028 (voir §5 et §7).

## 5. Décisions

| # | Décision | Par | Date |
|---|---|---|---|
| 1 | Ouvrir ETUDE-005 comme étude préliminaire reprenant l’audit de l’incident Basalt v0.12 et des faiblesses providers | utilisateur | 2026-12-31 |
| 2 | Maintenir l’étude à l’état `brouillon` : aucune implémentation, branche ou ticket avant validation §4–§5 | agent (gate C-003) | 2026-12-31 |
| 3 | Valider ETUDE-005 comme base de conception et découper les besoins en PRD-027 (socle inventaire/capacités/validation) et PRD-028 (cycle de vie/ressources/perf/UI) | utilisateur | 2026-12-31 |
| 4 | Reprendre les points ouverts ci-dessous dans les §5 des PRD-027/028 `brouillon` pour validation avant tout code | agent (gate C-003) | 2026-12-31 |

### Points ouverts (repris dans PRD-027/028 §5, à valider avant code)

- **Bloquants** : source de vérité Basalt (configs seules, serveur seul, union
  avec priorité) ; modèle de lancement (un serveur par config vs un serveur
  multi-modèles) ; version minimale supportée (v0.12 uniquement ou v0.11+v0.12
  détecté) ; contrat `ensure_ready(desired)` et politique de refus/bascule ;
  découpage PRD-027/PRD-028 validé en décision n° 3.
- **Non bloquants** : nom de la clé de découverte (`configs_dir`/glob) et
  compatibilité `config` actuelle ; TTL/cache d’inventaire ; format d’affichage
  alias/label ; conservation du fallback hors ligne (avec marquage explicite).
- **Arbitrages** : option B vs A/C ; traitement des serveurs externes
  incompatibles ; suppression ou maintien des champs/contrats morts
  (`can_hot_switch`, `current_model_supported`, `shared_defaults_supported`,
  `check_models`, `with_base_url`, `apply_thinking`) ; niveau de refonte UI.

## 6. Implémentation et tests

**Aucune implémentation** : étude validée comme base de conception, PRD-027 et
PRD-028 rédigés à l’état `brouillon` (gate C-003). Aucune branche, aucun code,
aucune configuration runtime modifiée.

Stratégie de vérification prévue dans les PRD (sans GPU/réseau pour
l’essentiel) :

- tests unitaires config/inventaire : lecture config Basalt mono/multi-modèles,
  alias ≠ nom de fichier, union `/v1/models` + config, erreurs 401/404/500/JSON
  invalide, fallback marqué ;
- tests capacités : parsing `reasoning`, `architecture.input_modalities`,
  `context_length`/`meta.n_ctx`, `status.failed`, `/props?model=`, thinking,
  vision, compaction sur la bonne fenêtre ;
- tests lifecycle : réutilisation serveur externe/conforme, port étranger,
  crash du processus managé, `ensure_ready(desired)` reuse/switch/refuse,
  `allow_model_switch=True`, modèle effectif dans `chat.model` ;
- tests ressources : unload ciblé multi-modèles, échec d’unload non silencieux,
  `release(all=True)` et libération avant workflow ;
- tests runtime/UI : validation session, reload settings pendant tour, cache et
  timeouts inventaire, provenance/état/erreur dans le payload et la modale ;
- validation IRL bornée : Basalt v0.12 avec `qwen4-stq40.json` et
  `muse-stq30.json`, démarrage à la demande, bascule, unload avant génération
  d’image, vérification VRAM/RAM.

## 7. Suites possibles

- **PRD-027** (`docs/prds/PRD-027-nex-agent-provider-inventory/`) : socle
  inventaire/erreurs/provenance, découverte Basalt, capacités par modèle,
  validation session, nettoyage contrats morts, docs/tests/IRL.
- **PRD-028** (`docs/prds/PRD-028-nex-agent-provider-lifecycle/`) : cycle de vie
  serveur et `ensure_ready(desired)`, reload config sûr, ressources/release par
  modèle, inventaire non bloquant, UI provenance/état, docs/tests/IRL.
- Mettre à jour `PRD-012`/README/tests pour refléter le support Basalt v0.12
  ou formaliser une matrice de compatibilité.
- Inscrire au `BACKLOG.md` les sujets connexes non traités ici : audit général
  du contrat providers (OpenAI/Ollama/OpenCode) au-delà de Basalt, tests de
  charge de l’inventaire, supervision des serveurs externes.
- Ingérer dans `brain/` les faits durables sur Basalt v0.12 (format
  `/v1/models` multi-modèles, `/v1/unload` par modèle, `/props?model=`) après
  validation, conformément à la règle connaissance vs décision.
