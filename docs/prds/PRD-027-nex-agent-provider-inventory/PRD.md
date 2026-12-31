# PRD-027 — `nexAgent` : socle providers, inventaire et capacités par modèle

- Référence : PRD-027
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé (validé par l'utilisateur le 2026-12-31 après IRL Basalt v0.12 + run Code long)
- Date d'ouverture : 2026-12-31
- Validé par l'utilisateur le : 2026-12-31 (mode autonome ; validation finale IRL confirmée)
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-027/TICKET-NN]`.
>
> **Gate PRD (C-003)** : ce PRD est une **proposition** (`brouillon`, tickets
> `à faire`). L'agent s'arrête après sa rédaction et attend la validation
> explicite de l'utilisateur avant toute branche, tout code ou tout commit de
> ticket.

## 1. Contexte et objectif

Issu d'**ETUDE-005** (`docs/etudes/ETUDE-005-nex-agent-provider-architecture/`,
validée le 2026-12-31 comme base de conception) et de l'audit de l'incident
Basalt v0.12 : le modèle `Muse-Glimmer-1.5` (`configs/muse-stq30.json`, alias
`muse-stq30`) n'apparaît pas dans le sélecteur du provider `basalt` alors que le
serveur le sert correctement.

Faits vérifiés (détail et références dans ETUDE-005 §2) :

- `BasaltAdapter.list_models()` ne lit ni `spec.config` ni `~/Dev/Basalt/configs/` ;
  il interroge uniquement `/v1/models` du serveur actif, sinon fabrique un
  inventaire depuis `spec.default_model`/`spec.models` (`adapters.py:463-470`,
  `541-559`).
- `basalt_launch_command()` impose un seul `--config <directory>/<spec.config>`
  (`resources.py:249-278`), sans résolution `modèle → config`.
- Le fallback hors ligne retourne un inventaire sans erreur : une panne, une
  auth refusée ou une config différente sont indiscernables (`adapters.py:463-470`).
- Les capacités Basalt v0.12 par modèle (`reasoning`,
  `architecture.input_modalities`, `context_length`/`meta.n_ctx`,
  `status/error`) sont ignorées ; `probe_context()` interroge `/props` sans
  `?model=` (`adapters.py:524-539`) ; la vision et le thinking restent statiques.
- `check_models` est défini mais jamais appelé (`factory.py:554-576`) et la
  validation de session ne vérifie pas le modèle (`runtime.py:271-305`).
- Alias (`muse-stq30`), nom de fichier (`Muse-Glimmer-1.5-...basalt`) et
  `default_model` sont confondus dans l'UI et le backend (`index.js:910-923`,
  `985-1008` ; `factory.py:276-290`, `479-487`).

Objectif unique et vérifiable : le socle providers expose un **inventaire fiable
et traçable** (source de vérité, provenance, état, erreurs non masquées), avec
les **capacités réelles par modèle**, la **découverte des configurations Basalt**
et une **validation cohérente des couples provider/modèle**, sans aucune
régression fonctionnelle des providers et parcours existants.

## 2. Périmètre

### Inclus

1. **Contrat d'inventaire, erreurs structurées et provenance (T01)**
   - Étendre `ModelDescriptor` de façon **additive et rétrocompatible** :
     identifiant servi, nom/label lisible, alias éventuel, provenance (config
     source, fichier modèle), source (`probe|config|fallback`), état
     (`ready|loading|unloaded|failed|unverified|unknown`), erreur/avertissement,
     capacités par modèle, `local`, `eligible_agent`.
   - Sérialisation complète dans `as_dict()` (y compris les champs aujourd'hui
     perdus `loaded/current/error` ou leurs équivalents retenus) ; les champs
     existants (`id`, `name`, `local`, `eligible_agent`, `source`, `thinking`,
     `capabilities`) restent présents avec le même sens pour ne pas casser l'UI
     ni les tests actuels.
   - `InventoryResult` distingue erreur fatale (`unavailable`, `auth`, `format`,
     `config`) et inventaire **dégradé** explicitement marqué (avertissement +
     source des entrées) ; plus de fallback silencieux.
   - `request_json`/`probe_ok` : conserver les helpers existants mais ajouter un
     chemin d'erreur structuré (statut HTTP, corps/raison) pour les sondes ; ne
     plus considérer 401/403/404/500 comme « prêt ».
   - `providers_payload()` expose les nouveaux champs additifs (`inventory_state`,
     `warning`, état/provenance par modèle) tout en conservant sa forme actuelle
     (`providers[].models`, `error`, `error_kind`, `key_present`, etc.).

2. **Découverte Basalt et résolution modèle → config (T02)**
   - Lire le JSON de `spec.config` et découvrir les configs Basalt dans
     `<directory>/configs/` (fichiers JSON valides contenant une liste `models` ;
     ignorer `*.totals.json` et fichiers non-config). Support mono-modèles et
     multi-modèles (`models[]`), extraction `alias`, fichier modèle,
     `max-context`, `vision`, options utiles.
   - Construire l'inventaire Basalt par union/déduplication : entrées serveur
     `/v1/models` + entrées configs découvertes, avec provenance et état ;
     lister les alias (`muse-stq30`) sans les confondre avec le nom du pack.
   - Ajouter une résolution explicite `modèle → fichier de config` pour le
     lancement managé : `basalt_launch_command()` utilise la config qui déclare
     le modèle demandé ; `spec.config` reste le défaut/fallback ; un modèle
     introuvable dans une config découverte produit une erreur explicite (sauf
     `command` personnalisé ou mode v0.11 sans config parsable, où le
     comportement historique est conservé).
   - En cas de serveur injoignable : conserver la sélection hors ligne des
     modèles déclarés/découverts (pas de régression), mais la marquer
     `source=config`/`state=unverified` + avertissement, sans effacer l'erreur.
   - Option de configuration rétrocompatible : `config` continue de fonctionner
     seul ; aucun nouveau champ obligatoire dans `settings.toml`.

3. **Capacités, thinking, vision et contexte par modèle (T03)**
   - Parser les métadonnées Basalt v0.12 par modèle depuis `/v1/models`
     (`reasoning.supported_efforts/default`, `architecture.input_modalities`,
     `context_length`, `meta.n_ctx`, `status.value/error`, `kv`) et interroger
     `/props?model=<id>` pour le contexte/vision lorsqu'utile ; fallback sur
     `/health`/config/statique si absents (compatibilité v0.11).
   - Implémenter les sondes Basalt manquantes : `probe_thinking`,
     `probe_vision`, `probe_context` par modèle (cache court par
     provider/modèle ; priorité `capabilities.context_window` de config
     conservée conformément à PRD-023).
   - Remplir `ModelDescriptor.capabilities` et `thinking` par modèle à partir
     des métadonnées sondées ; conserver les overrides explicites de config
     comme fallback/override documenté ; ne pas inventer une capacité inconnue
     (l'afficher comme inconnue/déclarée).
   - Corriger la perte de `context_window` dans l'inventaire Ollama
     (`adapters.py:387-391`) ; préserver les comportements Ollama/OpenCode/OpenAI
     existants.

4. **Validation provider/modèle et cohérence des défauts (T04)**
   - Brancher réellement `check_models` (ou une validation équivalente) pour la
     création/modification de session et la validation d'un tour : un modèle
     absent d'un inventaire **autoritaire/en ligne** est refusé avec un message
     actionnable (provider, modèle, disponibles) ; en mode hors ligne/dégradé,
     les modèles déclarés/`default_model`/configs restent acceptés pour ne pas
     casser la préparation hors ligne.
   - Aligner `ProviderFactory.resolve()`, `default_model_for()` et l'UI
     (`defaultsForProvider()`) sur la même règle de défaut ; clarifier le cas
     d'un `default_model` absent de l'inventaire.
   - Valider l'éligibilité agent et les capacités essentielles au moment de la
     configuration de session (sans casser les sessions existantes : une
     session legacy reste lisible ; l'erreur est explicite à la modification/au
     lancement du tour).
   - Vérifier qu'un modèle sélectionné par alias ou nom de fichier est résolu
     explicitement (alias prioritaire, nom de fichier accepté si Basalt le
     sert), et que l'UI reçoit le libellé/provenance permettant de comprendre
     `muse-stq30` vs `muse-glimmer-1.5`.

5. **Nettoyage contrats morts (T05)**
   - Recenser et traiter les symboles sans appelant identifiés par ETUDE-005
     (`with_base_url`, paramètre `env` ignoré de `load_providers_config`,
     `can_hot_switch`/`current_model_supported`/`shared_defaults_supported`,
     méthodes `probe_ready`/`describe_model`/`apply_thinking` selon usage réel).
     Règle : soit brancher avec test, soit supprimer ; aucun changement de
     comportement silencieux ni suppression d'API utilisée par les tests/UI.
   - Mettre à jour les tests existants qui valident un comportement devenu
     faux (notamment fallback Basalt silencieux) en conservant leur intention
     de non-régression.

6. **Docs, tests, runtime et recette IRL (T06)**
   - Tests sans GPU/réseau : contrat d'inventaire/sérialisation, erreurs
     structurées, découverte configs Basalt mono/multi/alias/fichiers non-config,
     union serveur/config, capacités v0.12 + fallback v0.11, contexte
     `/props?model=`, validation session, non-régression ollama/opencode/polystrata,
     UI payload compat.
   - Documentation : README `nex_agent` (découverte Basalt, alias, erreurs,
     capacités par modèle), note de compatibilité PRD-012, `CHANGELOG.md`,
     `STATUS.md`, PRD/tickets, `docs/prds/README.md`.
   - Recette IRL bornée : Basalt v0.12 avec `configs/qwen4-stq40.json` et
     `configs/muse-stq30.json`, vérifier que `muse-stq30` est visible sans éditer
     `settings.toml`, que la config de lancement est résolue correctement, que
     les capacités/contexte sont corrects, et qu'un modèle inconnu est refusé
     proprement ; restaurer les configs/sessions de test.

### Exclus (hors périmètre)

- Machine d'état complète serveur, bascule/chargement à chaud et récupération
  après crash : **PRD-028**.
- Refonte UI de provenance/état/erreurs et inventaire non bloquant :
  **PRD-028** (PRD-027 expose seulement les champs additifs nécessaires).
- Libération multi-modèles/VRAM et refonte complète de `release` : **PRD-028**.
- Modification du cœur SpaghUI, de `~/Dev/Basalt/`, des poids modèles, des
  workflows perso ; toute PR amont ; toute dépendance nouvelle ; tout changement
  de comportement des providers hors des points listés en §3.
- Surcharge UI de la fenêtre de contexte (backlog PRD-024/025).

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/` (+ tests `custom_packs/tests`, UI vanilla ES
  modules), zéro dépendance nouvelle, backend stdlib-only.
- **Aucune régression fonctionnelle** : les providers `openai-chat`,
  `ollama-native`, `polystrata`, `opencode`, `basalt` et tous les parcours
  Prompt/Code/sessions/compaction/ressources restent fonctionnels ; les clés
  `settings.toml` existantes restent acceptées ; les sessions JSON v2 existantes
  restent lisibles ; les routes et payloads existants conservent leurs champs
  (les ajouts sont additifs).
- Compatibilité Basalt : v0.12 est la cible principale, v0.11 doit rester
  fonctionnel lorsque les champs v0.12 sont absents (fallback statique/health).
- Toute sonde réseau est bornée (timeouts courts) et ne bloque jamais un tour ;
  une sonde en échec ne transforme pas un modèle valide en modèle perdu.
- Les décisions de précédence config vs probe sont explicites et documentées
  (notamment `capabilities.context_window` reste prioritaire sur la sonde).
- **Modifications de comportement assumées et documentées** (à reporter dans
  README/PRD-012/CHANGELOG et tests) :
  1. `probe_ok` ne considère plus une réponse HTTP en erreur (401/403/404/500)
     comme « serveur prêt » ; le cas 503 « starting » est traité explicitement
     par les boucles d'attente, pas comme une disponibilité définitive.
  2. Le fallback hors ligne Basalt n'est plus silencieux : il reste sélectionnable
     mais marqué `source=config`/`state=unverified` avec avertissement.
  3. `check_models` devient effectif : un modèle absent d'un inventaire en ligne
     autoritaire est refusé ; hors ligne/dégradé, le comportement de préparation
     reste permissif.
  4. Le lancement managé Basalt peut choisir une config découverte contenant le
     modèle sélectionné ; `spec.config` reste le défaut/fallback et `command`
     garde la priorité.
  5. Les capacités par modèle affichées peuvent différer des capacités statiques
     quand le serveur v0.12 les annonce ; la config explicite reste fallback
     pour les capacités non annoncées (et prioritaire pour le contexte).
- Gates : `.venv/bin/python -m unittest discover -s spaghui_app/tests`,
  `.venv/bin/python -m unittest discover -s custom_packs/tests`,
  `node --check` sur les JS modifiés,
  `.venv/bin/python scripts/check_install.py --mode cuda --require-cuda`
  (GPU disponible), hook brain pré-commit.
- Aucun téléchargement/chargement de modèles longs sans nécessité ; la recette
  IRL est bornée et annoncée.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Refonte complète de l'UI providers (provenance/état/erreurs/refresh) | reporté | PRD-028, dépend des champs additifs de PRD-027 |
| Machine d'état serveur/bascule à chaud/crash recovery | reporté | PRD-028 |
| Découverte générique de configs pour d'autres providers `openai-chat` | reporté | v1 : Basalt natif ; contrat réutilisable ensuite |
| Suppression de la compatibilité Basalt v0.11 | écarté | fallback conservé, matrice v0.11 testée |
| Nouveau champ obligatoire dans `settings.toml` | écarté | découverte `<directory>/configs` + `config` existant suffisent |

## 5. Décisions et points ouverts

Décisions issues d'ETUDE-005 (validée comme base de conception le 2026-12-31) ;
les choix de mise en œuvre restent à confirmer à la validation de ce PRD.

| # | Sujet | Statut (tranché/ouvert) | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Base de conception | tranché (utilisateur) | ETUDE-005 sert de base ; découpage en PRD-027 (socle inventaire/capacités/validation) et PRD-028 (lifecycle/ressources/perf/UI). | 2026-12-31 |
| 2 | Source de vérité inventaire Basalt | proposition | Union `/v1/models` (serveur actif) + configs JSON découvertes sous `<directory>/configs` (et `spec.config`), avec provenance et déduplication ; serveur injoignable = inventaire dégradé marqué. | 2026-12-31 |
| 3 | Lancement Basalt | proposition | Résolution `modèle → config` via les configs découvertes ; `spec.config` reste défaut/fallback ; erreur explicite si modèle absent des configs parsables ; `command` prioritaire. | 2026-12-31 |
| 4 | Capacités par modèle | proposition | Probe v0.12 prioritaire quand présente ; config explicite en fallback (contexte config prioritaire) ; compatibilité v0.11 par fallback sans crash. | 2026-12-31 |
| 5 | Fallback hors ligne | proposition | Conservé pour ne pas casser la préparation hors ligne, mais marqué dégradé/avertissement et sans effacer l'erreur. | 2026-12-31 |
| 6 | Validation modèle | proposition | Validation effective quand inventaire en ligne autoritaire ; permissive si hors ligne/dégradé ; sessions legacy lisibles. | 2026-12-31 |
| 7 | Nettoyage contrats morts | ouvert | Liste exacte à arrêter en début de T05 ; brancher ou supprimer sans changer de comportement. | — |
| 8 | Compatibilité v0.11 | proposition | Maintenue par fallback (tests dédiés) ; v0.12 est la cible de recette. | 2026-12-31 |
| 9 | Validation et mode autonome | tranché (utilisateur) | PRD-027 validé le 2026-12-31 avec mode autonome pour T01→T06 ; PRD-028 validé le même jour mais exécuté seulement après validation explicite du PRD-027. | 2026-12-31 |

**Points bloquants avant exécution** : aucun si les propositions 2 à 6 sont
validées. **Points non bloquants** : nom exact des champs additifs du payload,
format du libellé alias/fichier, durée de cache d'inventaire (alignée PRD-028).

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Contrat d'inventaire, erreurs structurées et provenance](tickets/TICKET-01-contrat-inventaire-erreurs.md) | — | validé |
| T02 | [Découverte Basalt et résolution modèle → config](tickets/TICKET-02-decouverte-basalt-config.md) | T01 | validé |
| T03 | [Capacités par modèle : Basalt v0.12, contexte, thinking, vision](tickets/TICKET-03-capacites-par-modele.md) | T01 | validé |
| T04 | [Validation provider/modèle et cohérence des défauts](tickets/TICKET-04-validation-session-modele.md) | T02, T03 | validé |
| T05 | [Nettoyage des contrats morts sans changement de comportement](tickets/TICKET-05-nettoyage-contrats-morts.md) | T01, T03 | validé |
| T06 | [Docs, tests, runtime et recette IRL Basalt v0.12](tickets/TICKET-06-docs-tests-irl.md) | T04, T05 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2026-12-31).
- [x] Tous les tickets validés (gate au vert, commit référencé : T01
      `c1b46e0`, T02 `e483a75`, T03 `d1be234`, T04 `797b4d6`, T05 `9f73608`,
      T06 commit de clôture).
- [x] Critères de réussite observés : `muse-stq30` découvert dans l'inventaire
      Basalt v0.12 sans édition de `settings.toml` (provenance config, capacité
      contexte 131072, alias/libellé) ; lancement résolu vers
      `configs/muse-stq30.json` ; capacité/contexte/thinking/vision par modèle
      depuis `/v1/models` et `/props?model=` ; modèle inconnu refusé avec liste
      des disponibles ; fallback hors ligne dégradé marqué + modèles
      sélectionnables ; compatibilité v0.11 par fallback testé.
- [x] Non-régression prouvée : `custom_packs/tests` **358/358** OK,
      `spaghui_app/tests` **179/179** OK, tests providers/Basalt/routes/sessions/
      compaction/ressources existants conservés, `node --check` OK,
      `check_install.py --mode cuda --require-cuda` OK.
- [x] Modifications de comportement §3 reportées dans `README.md`, note
      PRD-012, `CHANGELOG.md`, `STATUS.md`.
- [x] Documentation mise à jour ; runtime recopié
      (`custom_packs/nex/` → `data/custom_nodes/nex/`) ; recette IRL consignée.
- [x] Intégration locale sur `main` (aucune branche/PR, aucun push) après accord
      explicite de validation des deux PRD et mode autonome PRD-027.

## 7. Validation et clôture

PRD-027 validé le 2026-12-31 par l'utilisateur, mode autonome autorisé pour
T01→T06. **T01→T06 livrés** : contrat d'inventaire/erreurs/provenance,
découverte configs Basalt + résolution modèle→config, capacités par modèle
v0.12 + fallback v0.11, validation session/modèle, nettoyage contrats morts,
docs/tests/runtime.

### Gates (2026-12-31)

- `custom_packs/tests` : **358/358** OK (dont nouveaux
  `test_nex_agent_inventory_contract.py` 6,
  `test_nex_agent_provider_capabilities.py` 7,
  `test_nex_agent_model_validation.py` 7, fixtures Basalt déterministes 24).
- `spaghui_app/tests` : **179/179** OK.
- `node --check` : OK (tous les JS `nex_agent`/`shared`).
- `scripts/check_install.py --mode cuda --require-cuda` : OK (CUDA 13.2,
  kernel INT8 ConvRot OK, 370 types).
- Runtime recopié `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide
  hors `__pycache__`).

### Recette IRL Basalt v0.12 (2026-12-31, `--mock-engine`, sans chargement GPU)

- Basalt v0.12.0 `09a63c2896` lancé sur `127.0.0.1:8081` avec
  `configs/qwen4-stq40.json --mock-engine` ; settings réels
  `data/nex_agent/settings.toml` non modifié.
- `inventory_models("basalt")` : `inventory_state=ok` ; `qwen4-stq4`
  `source=probe state=ready` (contexte/thinking lus depuis le serveur v0.12) ;
  `muse-stq30` `source=config state=unverified`, provenance
  `/home/franck/Dev/Basalt/configs/muse-stq30.json`, label
  `Muse-Glimmer-1.5-30B-STQ-3.00bpw-Attn3.50`, vision=True, contexte 131072.
- `basalt_launch_command(spec, "muse-stq30")` →
  `/home/franck/Dev/Basalt/configs/muse-stq30.json` ; `qwen4-stq4` → config
  qwen.
- Validation : `muse-stq30` accepté ; `modele-inconnu` refusé avec
  `disponibles : [muse-stq30, qwen4-stq4]`.
- Serveur arrêté : inventaire `state=degraded`, `warning` serveur injoignable,
  `qwen4-stq4` et `muse-stq30` en `source=config state=unverified`
  (contexte config 262144 / 131072 respectivement).
- Points à confirmer en recette finale navigateur (hors autonomie bornée) :
  redémarrage du serveur SpaghUI en cours pour charger le runtime recopié (et
  contrôle visuel du sélecteur/alias/provenance) ; lancement réel d'un modèle
  Basalt (non fait ici pour ne pas charger 28 GiB) reste couvert par le
  lancement managé existant/PRD-028.
