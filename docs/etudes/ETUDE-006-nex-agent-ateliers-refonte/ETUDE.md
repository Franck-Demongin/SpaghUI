# ETUDE-006 — `nexAgent` : refonte des ateliers, socle commun et atelier Chat

> Mécanisme « Étude » : demandes exploratoires ou sujets flous/vaste, plus
> légers qu'un PRD. Pas de tickets ; le livrable est le document ci-dessous +
> l'implémentation si validée. Numérotation `ETUDE-NNN` attribuée au lancement
> (compteur propre, distinct du `PRD-NNN`). Conduite du mécanisme et frontière
> étude-vs-PRD : `docs/etudes/README.md`.
>
> **Gate (C-003)** : une étude à l'état `brouillon` est une **proposition**.
> Aucune implémentation (§6), aucune branche et aucun code/commit avant validation
> explicite de l'étude par l'utilisateur (accord sur §4-§5).

- Référence : ETUDE-006
- État : validé
- Date : 2027-01-01
- Demandeur : utilisateur
- Validée par l'utilisateur le : 2027-01-01
- Branche (si implémentation) : —

## 1. Demande

L'utilisateur engage une **refonte des ateliers de `nexAgent`** autour d'un
nouvel atelier **`Chat`**, placé en premier. Cet atelier sert de premier
consommateur pour identifier et mettre en place les **caractéristiques communes
minimales** des ateliers : sidebar escamotable, zone de chat, notifications,
ajout de fichiers ou d'images à la requête, historique, sessions. L'objectif
est de faire les choses proprement **sans risquer de casser l'existant**
(Prompt et Code), de valider des choix techniques et de tester le fonctionnement
avant d'étendre les briques.

L'atelier `Chat` doit rester un module de chat simple, avec des outils
spécifiques (recherche web et/ou fetch, à préciser) qui s'appuieront sur le
socle d'outils existant de `nexAgent`.

À l'issue d'une première analyse (audit du code et des tests), l'utilisateur a
arbitré les points suivants (consignés en §5) :

1. Chat en premier et **défaut des nouveaux nœuds**, avec analyse d'impact sur
   l'existant (nœuds/workflows/sessions existants).
2. **v1 Chat simple** : poser les bases, vérifier la mise en place, puis itérer
   pour ajouter les briques suivantes.
3. Déterminer maintenant les **choix architecturaux forts** capables d'évoluer :
   besoins fondamentaux partagés par les ateliers, mécanisme pour
   autoriser/interdire une fonctionnalité par atelier, et mécanisme d'ajout de
   fonctionnalités spécifiques à un atelier.
4. Migration **progressive** du shell vers les ateliers existants.
5. **Recherche et Fetch** : valider d'abord la mise en place des tools avec un
   PoC bidon, et prévoir un paramétrage des endpoints disponibles sur le même
   principe que les providers (Ollama et Tavily ; clé API fournie par
   l'utilisateur pour Tavily ; vérifier si une clé est requise pour
   `ollama.web_search`/`ollama.web_fetch`).
6. Pièces jointes : formats texte (`.txt`, `.md`, `.json`, etc.) en v1, PDF et
   formats complexes plus tard, mais prévoir dès maintenant la possibilité
   d'ajouter un format via **adaptateur + factory + interface communes**.
7. Notifications souples : mécanisme global de **toasts** (info, success,
   warning, alert/erreur) pour les infos d'état, et un mécanisme adapté aux
   spécificités de chaque atelier, avec si possible un socle fonctionnel commun.
8. Découpage PRD laissé à l'agent selon la complexité : deux PRDs si plus sûr,
   un seul si suffisant.

Contraintes : pas de code ni de modification de code à ce stade ; travail dans
le fork local (`custom_packs/nex/` pour l'implémentation future), sans PR amont ;
les décisions d'architecture doivent être posées avant tout PRD ; l'étude
`brouillon` ne lance aucun ticket.

## 2. Recherches

Sources consultées (lecture seule) :

- `brain/` : `brain/INDEX.md` (13 notes) — **aucune note dédiée aux ateliers
  `nexAgent`** ; seules des notes connexes existent (`nex-loader.md`,
  `fibo2-prompt-vgl.md`, `polystrata-vision.md`, etc.). Aucune recherche web
  effectuée à ce stade ; toute source externe future (Ollama/Tavily, formats)
  sera ingérée via `documentaliste` avant citation.
- Docs/PRD : `docs/etudes/README.md`, `docs/etudes/templates/ETUDE.md`,
  `docs/templates/PRD.md`, `PRD-017-nex-agent-ateliers/PRD.md` (socle
  d'ateliers v1, ateliers Prompt/Code), `PRD-026` (propriété des sessions par
  atelier et configuration unique), `PRD-028`, `README.md` du pack `nex`,
  `STATUS.md`, `BACKLOG.md`.
- Code (faits vérifiés) :
  - **Backend générique** : `custom_packs/nex/nex_agent/ateliers/` (`base.py`
    1,1 Ko/40 lignes, `__init__.py` registre `PromptAtelier`/`CodeAtelier`,
    `prompt.py`, `code.py` 53 lignes) ; `routes.py` (335 lignes) enregistre
    automatiquement les routes scopées `/api/nex_agent/<atelier>/*` à partir
    du registre ; `sessions.py` isole déjà les sessions par atelier dans
    `data/nex_agent/sessions/<atelier>/` (schéma v2, compaction, ressources,
    audit, propriété unique) ; `runtime.py` (2 126 lignes) utilise le contrat
    `Atelier` (prompt système, allowlist d'outils, HITL, sandbox, max rounds,
    prompt profiles) ; `tools/registry.py` fournit le registre d'outils
    (schemas + troncature) ; les providers et la boucle tool-calling sont
    partagés.
  - **UI non mutualisée** : `custom_packs/nex/web/nex_agent/index.js` (2 263
    lignes, ~101 Ko) contient le shell de la modale **et** l'UI de l'atelier
    Prompt : HTML de la modale, onglets codés en dur (`data-atelier="prompt"`,
    `data-atelier="code"`), `activeAtelier` limité à `["prompt", "code"]`,
    logique de session/config/historique/pièces jointes/status. L'atelier Code
    est déjà isolé dans `custom_packs/nex/web/nex_agent/ateliers/code.js`
    (1 118 lignes, ~46 Ko) mais avec sa propre coquille (sélecteur de sessions
    `<select>`, explorer, approbations, viewer). Pas de composant partagé pour
    la sidebar, les notifications ou l'historique.
  - **Notifications** : le shell utilise une ligne `nxa-status` et un
    `toolFlash` local ; le cœur expose un `notice()` global
    (`spaghui_app/web/app.js`) et d'autres vues l'utilisent via
    `window.notice`, mais la modale `nexAgent` n'a pas de bus de notifications
    commun.
  - **Pièces jointes** : images uniquement (`POST /api/assets`,
    `data/assets`, validation vision/capacité modèle, max 4) ; le cœur possède
    déjà un route d'upload générique `/api/files` (`spaghui_app/media_files.py`,
    hash + `data/files`, limite 32 Mo) mais `nexAgent` ne l'utilise pas ; pas
    de couche d'adaptation par format.
  - **Outils** : aucun outil web ni fournisseur d'outils web dans
    `custom_packs/nex/nex_agent/tools/` ni dans le README du pack ; les outils
    existants sont fichiers/blacklist, guides, validation sandbox,
    `read_resource`. Le registre d'outils et la boucle multi-tours sont prêts à
    accueillir de nouveaux outils et un allowlist par atelier.
  - **Sessions / paramètres** : `DEFAULT_ATELIER = "prompt"`,
    `normalize_atelier("")` → `prompt` ; les sessions legacy sans champ
    `atelier` sont lues comme `prompt` ; l'onglet actif est porté par le
    paramètre de workflow `active_atelier` (PRD-026), la session active par
    `localStorage` (`spaghui.nex-agent.session.<atelier>.<nodeId>`). Une
    nouvelle session chat devra aller dans `sessions/chat/` sans toucher aux
    sessions existantes.
  - **Tests** : `custom_packs/tests` : **383 tests OK** au 2027-01-01 (dont
    tests Node pour les modules partagés `autoscroll`, `compaction`,
    `context-stats`, `markdown`, `segments`, `session-state`, `thinking`) ;
    **16 fichiers de tests** lisent le source de `index.js`/`code.js` et
    vérifient des chaînes statiques, ce qui rend une extraction UI brutale
    risquée.

## 3. Analyse de faisabilité

### 3.1 Faisabilité

- **Backend : faible risque.** Le contrat d'atelier, le registre, les routes
  scopées, le stockage par atelier, la boucle d'outils, les providers et la
  compaction sont déjà génériques. Un atelier `Chat` (prompt système + allowlist
  d'outils + config de session) s'ajoute sans modifier les sessions Prompt/Code.
- **UI : coût et risque principaux.** Le shell n'existe pas comme module : Prompt
  est dans `index.js`, Code a sa propre coquille. Il faut extraire des composants
  et un contrat d'atelier sans casser Prompt/Code ni les 16 fichiers de tests
  statiques. Une migration progressive (nouveau socle + Chat en premier,
  Prompt/Code montés en legacy via adaptateur) est faisable et recommandée.
- **Outils web : faisable dans le socle existant.** `ToolRegistry` accepte de
  nouveaux `ToolSpec` ; il manque une couche de **fournisseurs d'outils web**
  (configuration type providers, secrets via `api_key_env`, adaptateurs
  Ollama/Tavily, états/erreurs). Prévoir un PoC d'outil sans réseau pour valider
  la boucle tool-calling et l'affichage UI avant les appels réels.
- **Pièces jointes fichiers : faisable, à cadrer.** Les images ont déjà leur
  pipeline ; les fichiers texte nécessitent un upload/stockage, une validation
  type/taille, une extraction en texte et un rattachement à la session/au
  contexte. Une interface `AttachmentAdapter` + factory + registre de formats
  est posée dès la v1 pour que PDF/autres formats s'ajoutent plus tard sans
  modifier le shell.
- **Notifications : faisable.** Concevoir un service commun (niveaux, émission,
  cycle de vie toast, accessibilité) et des hooks par atelier ; réutiliser ou
  envelopper `notice()` du cœur sans modifier le cœur si possible.
- **Aucune dépendance nouvelle indispensable a priori** : les outils web
  peuvent utiliser la stdlib (`urllib`, `http`) ou des endpoints HTTP
  configurés ; les tests restent offline/mockés.

### 3.2 Coût et impacts (ordre de grandeur)

| Lot | Impact / risque | Coût indicatif |
|---|---|---|
| **Chat backend minimal** : `ChatAtelier`, prompt système, allowlist, routes scopées, sessions `chat`, tests | Faible : socle déjà présent | 1 ticket, ~150–250 LOC Python + tests |
| **Socle UI commun** : shell/gabarit d'atelier, sidebar escamotable, zone chat, historique/sessions, notifications, slots/extensions | **Élevé** : extraction de `index.js`, adaptation des tests statiques, risque de régression Prompt/Code | Plusieurs tickets, ~800–1 500 LOC JS + refonte de tests UI |
| **Atelier Chat UI v1** : composer, rendu messages, sessions/historique, config provider/modèle/thinking, statut | Moyen : premier consommateur du shell | ~300–600 LOC JS + tests Node/UI |
| **Pièces jointes images + texte** : route upload/stockage, adaptateurs formats, métadonnées session, UI chips, contexte/compaction | Moyen : ne pas casser le chemin image existant ; schéma additif | ~200–400 LOC serveur + UI + tests |
| **PoC outil bidon + fournisseurs web (architecture)** | Faible/moyen : préparer la couche providers d'outils et tester le pipeline sans réseau | 1–2 tickets, ~150–300 LOC + tests |
| **Adaptateurs Ollama/Tavily réels** | Moyen : réseau, secrets, erreurs, limites ; dépendant des endpoints fournis par l'utilisateur | Lot/PRD suivant, ~200–400 LOC + tests offline + IRL borné |
| **Migration progressive Prompt/Code vers le shell** | À planifier après stabilisation du Chat | PRD/lots ultérieurs |

Total indicatif pour le socle + Chat v1 : **un PRD de 7 à 10 tickets atomiques**,
réparti en plusieurs sessions ; le coût dominant est l'extraction UI, pas le
backend. Un second PRD isole les outils web réels.

### 3.3 Impacts potentiels sur `nexAgent`

- **Ordre/défaut des ateliers** : Chat en premier ; `list_ateliers_payload()`
  et l'ordre des onglets changent ; les tests qui attendent
  `["prompt", "code"]` devront être mis à jour. Pour les **nouveaux nœuds**,
  `active_atelier` par défaut devient `chat` ; les nœuds/workflows existants
  conservent leur `active_atelier` (`prompt`/`code`) et leurs sessions. Le
  fallback historique `prompt` (sessions legacy sans atelier, routes globales
  `/api/nex_agent/*` historiquement Prompt, `normalize_atelier("")`) doit être
  préservé ; l'étude doit vérifier la sérialisation des params et définir la
  règle de lecture des anciens workflows sans `active_atelier` (fallback
  `prompt` recommandé) ainsi qu'une éventuelle migration douce.
- **Sessions** : les données Chat vont dans `sessions/chat/` ; le schéma
  existant (owner atelier, config unique, compaction, ressources) est réutilisé
  et étendu de façon additive pour les pièces jointes fichiers.
- **Routes** : `/api/nex_agent/chat/*` générées par le registre ; les routes
  legacy Prompt restent inchangées ; les payloads `providers` exposent les
  ateliers dans le nouvel ordre et les nouvelles capacités.
- **Outils** : Chat aura sa propre allowlist ; aucun impact sur Prompt/Code.
  Les modèles sans capacité `tools` doivent rester utilisables en chat simple
  (dégradation propre à définir).
- **Notifications/UI** : le shell commun remplace des comportements locaux
  (`nxa-status`, `toolFlash`) à mesure de la migration ; Prompt/Code restent
  fonctionnels pendant la transition ; la persistance
  `active_atelier`/session active (`localStorage`) doit rester compatible.
- **Tests** : les tests statiques UI (16 fichiers) sont un point de vigilance ;
  prévoir des tests de caractérisation et des assertions adaptées aux nouveaux
  modules plutôt qu'un déplacement massif de chaînes.
- **Hors périmètre** : aucune modification du cœur SpaghUI, des providers LLM
  existants, des sessions Prompt/Code existantes ni des workflows utilisateur.

## 4. Proposition

### 4.1 Définition du « shell » et des couches

1. **Shell global de la modale** (`nexAgent`) : backdrop/panneau, en-tête
   (titre, Refresh providers, Release local models, Close), barre commune
   provider/modèle/thinking, barre d'onglets, overlays globaux et cycle de vie
   de la modale.
2. **Gabarit commun d'atelier (shell d'atelier)** : sidebar escamotable
   (sessions/historique + slots), toolbar, zone de conversation, composer et
   pièces jointes, notifications/statuts, auto-scroll, gestion des sessions.
3. **Socle fonctionnel et composants partagés** : cycle session/tour,
   polling/streaming, rendu Markdown/segments/thinking, compaction, stats
   contexte, configuration, notifications, attachments, persistance de session.

La refonte consiste à extraire ces couches de `index.js` et des implémentations
propres à chaque atelier dans des modules partagés, **sans modifier l'apparence
ni réécrire Prompt/Code d'un coup**.

### 4.2 Architecture cible proposée (à valider en §5)

- **Contrat d'atelier déclaratif** (backend, exposé au frontend) :
  - métadonnées : `id`, `label`, `order`, `description`, défaut éventuel ;
  - **capacités** explicites (autoriser/interdire) : ex. `sessions`,
    `sidebar`, `attachments.images`, `attachments.text`, `tools`,
    `web.search`, `web.fetch`, `prompt_profiles`, `sandbox`,
    `hitl`, `validation`, `compaction`, `outputs.finalize` ;
  - politiques : allowlist d'outils, outils mutating/HITL, limites éventuelles ;
  - système prompt et éventuels hooks d'extension.
- **Shell d'atelier piloté par capacités** : rend uniquement les zones
  autorisées et expose des **slots** (`toolbar`, `sidebar-extra`,
  `message-extensions`, `composer-extra`, `actions`, `notifications`, etc.).
  Un atelier s'enregistre avec ses capacités + slots/handlers ; le shell ne
  contient plus de branches `if atelier === "code"`.
- **Modules d'atelier** : `chat` (v1), `prompt` et `code` (legacy puis migrés)
  implémentent le même contrat et peuvent ajouter des fonctionnalités
  spécifiques via les slots (Prompt : profils/validation/copier-utiliser ;
  Code : explorer/sandbox/HITL ; Chat : outils web/pièces jointes).
- **Notifications** : service commun avec niveaux `info`, `success`, `warning`,
  `error`/`alert`, émission par les couches partagées et les ateliers,
  présentation en toasts globaux + zone/état propre à l'atelier ; API souple
  et testable sans DOM (adaptateur d'affichage).
- **Pièces jointes** : pipeline commun upload → validation → sélection
  d'adaptateur par format → normalisation texte/image/métadonnées → ressource
  de session/contexte. Interface + factory + registre : v1 texte
  (`.txt`, `.md`, `.json`, `.csv` etc. à préciser) et images ; PDF/format
  complexe plus tard via nouvel adaptateur, avec refus explicite en v1.
- **Outils web** : couche « fournisseurs d'outils » séparée des providers LLM
  (config type providers, `api_key_env`, base_url, kinds `ollama`/`tavily`,
  capacités search/fetch, état/erreurs) ; v1 valide le pipeline avec un
  **PoC d'outil bidon** sans réseau ; adaptateurs réels Ollama/Tavily dans un
  lot/PRD suivant.
- **Compatibilité** : Chat en premier et défaut des nouveaux nœuds ; anciens
  nœuds/workflows/sessions conservent `prompt`/`code` et leur fallback ;
  Prompt/Code restent montés en legacy via une façade tant que la migration
  progressive n'est pas achevée.

### 4.3 Découpage recommandé

- **ETUDE-006** (ce document) : porte toutes les décisions d'architecture,
  notamment contrat/capacités/slots, compatibilité Chat par défaut, attachments
  et fournisseurs d'outils.
- **PRD-029 — Socle d'ateliers & atelier Chat v1** : shell commun, sidebar,
  historique, notifications, attachments texte/images, Chat backend + UI
  minimal, Chat premier/défaut des nouveaux nœuds, PoC outil bidon,
  Prompt/Code préservés.
- **PRD-030 — Outils web du Chat (Ollama/Tavily)** : fournisseurs d'outils
  configurables, adaptateurs search/fetch, secrets/états/erreurs, tests
  offline + IRL borné.
- **Ultérieurement** : migration progressive de Prompt/Code vers le shell
  commun, adaptateurs PDF/autres formats, briques Chat supplémentaires.

## 5. Décisions

### 5.1 Arbitrages utilisateur

| # | Décision | Par | Date |
|---|---|---|---|
| 1 | Chat **en premier** et **défaut des nouveaux nœuds** ; analyser l'impact sur l'existant et préserver la compatibilité des anciens nœuds/workflows/sessions. | utilisateur | 2027-01-01 |
| 2 | **v1 Chat simple** : poser les bases, vérifier la mise en place, puis itérer pour ajouter les briques suivantes. | utilisateur | 2027-01-01 |
| 3 | Déterminer **maintenant** les choix architecturaux forts : besoins fondamentaux partagés, autorisation/interdiction de fonctionnalités par atelier, ajout de fonctionnalités spécifiques par atelier. Phase de réflexion prioritaire. | utilisateur | 2027-01-01 |
| 4 | Migration **progressive** vers le socle ; ne pas casser l'existant. | utilisateur | 2027-01-01 |
| 5 | Recherche + Fetch : tester la mise en place des tools avec un **PoC bidon** ; paramétrage des endpoints disponibles comme pour les providers (Ollama et Tavily ; clé Tavily fournie par l'utilisateur ; vérifier la nécessité d'une clé pour Ollama web). | utilisateur | 2027-01-01 |
| 6 | Pièces jointes v1 : formats texte (`.txt`, `.md`, `.json`, etc.) ; PDF/complexes plus tard, mais prévoir immédiatement **adaptateur + factory + interface communes**. | utilisateur | 2027-01-01 |
| 7 | Notifications souples : **toasts globaux** (info, success, warning, alert/erreur) + mécanisme adapté aux spécificités de chaque atelier, avec socle fonctionnel commun si possible. | utilisateur | 2027-01-01 |
| 8 | Découpage PRD (un ou deux) laissé à l'agent selon la complexité ; deux PRDs si plus sûr. | utilisateur | 2027-01-01 |

**Validation globale (2027-01-01)** : l'utilisateur valide les propositions
§5.2 (points 9–15) et autorise le lancement du premier PRD (PRD-029,
`brouillon`).

### 5.2 Points proposés à valider avec l'étude

| # | Sujet | Statut | Proposition | Date |
|---|---|---|---|---|
| 9 | Règle de compatibilité `active_atelier` | validé (utilisateur, validation globale) | Nouveaux nœuds : `chat` par défaut ; anciens workflows/sessions : conserver `prompt`/`code` ; fallback historique `prompt` pour les enregistrements legacy sans champ. Vérifier la sérialisation des params avant implémentation. | 2027-01-01 |
| 10 | Contrat d'atelier et liste des capacités | validé (utilisateur, validation globale) | Contrat déclaratif backend + payload UI ; capacités granulaires (voir §4.2) ; allowlist d'outils et politiques par atelier. | 2027-01-01 |
| 11 | Interface / slots du shell d'atelier | validé (utilisateur, validation globale) | Shell piloté par capacités + slots documentés (`toolbar`, `sidebar-extra`, `message-extensions`, `composer-extra`, `actions`, `notifications`) ; modules d'atelier enregistrés via un contrat unique. | 2027-01-01 |
| 12 | Notifications | validé (utilisateur, validation globale) | Service pack-level avec niveaux et bus d'événements ; adaptateur DOM toasts global + rendu atelier ; réutiliser/envelopper `notice()` sans modifier le cœur. | 2027-01-01 |
| 13 | Pièces jointes texte v1 | validé (utilisateur, validation globale) | Interface `AttachmentAdapter` + factory + registre ; formats texte initiaux à préciser ; stockage hashé (réutiliser `/api/files` ou stockage pack à trancher) ; métadonnées additives ; PDF hors v1. | 2027-01-01 |
| 14 | Fournisseurs d'outils web | validé (utilisateur, validation globale) | Configuration type providers (endpoints, `api_key_env`, kinds Ollama/Tavily, capacités search/fetch) ; PoC outil bidon d'abord ; adaptateurs réels dans PRD-030. | 2027-01-01 |
| 15 | Découpage PRD | validé (utilisateur, validation globale) | **Deux PRDs** : PRD-029 socle + Chat v1, PRD-030 outils web Ollama/Tavily ; migration Prompt/Code en lots/PRD ultérieurs. | 2027-01-01 |

Précision technique relevée au lancement de PRD-029 (C-001) : `context.getParams()`
(`spaghui_app/web/node-extensions.js`) applique le défaut du champ quand le param
n'est pas stocké dans le nœud ; un ancien workflow sans `active_atelier` suivra
donc le nouveau défaut. Arbitrage ultérieur consigné dans PRD-029 §5 point 2
(2027-01-01) : les conversations actuelles migrent dans un espace `legacy`
invisible du core (repli/réinjection ultérieure) et le nouveau socle ne porte
plus de contrainte de compatibilité avec l'existant.

## 6. Implémentation et tests

Étude validée globalement par l'utilisateur le 2027-01-01 (§4–§5). Aucune
implémentation à ce stade : la suite est portée par des PRD.

- **PRD-029** (`docs/prds/PRD-029-nex-agent-ateliers-socle-chat/`) : rédigé à
  l'état `brouillon` (tickets `à faire`), en attente de validation explicite
  avant toute branche, tout code ou tout commit.
- **PRD-030** (`docs/prds/PRD-030-nex-agent-web-tools/`) : rédigé à l'état `brouillon` le 2027-01-01 (6 tickets `à faire`), en attente de validation explicite.

Gates futures : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
`check_install.py`, lint brain, validation IRL bornée.

## 7. Suites possibles

- **PRD-029** — socle d'ateliers partagé + atelier Chat v1 (Chat premier et
  défaut des nouveaux nœuds ; sidebar, historique, notifications, attachments
  texte/images ; PoC outil bidon ; Prompt/Code préservés) —
  `docs/prds/PRD-029-nex-agent-ateliers-socle-chat/` (`brouillon`).
- **PRD-030** — fournisseurs et outils web du Chat (Ollama/Tavily,
  configuration/secrets/états, recherche et fetch, tests offline + IRL borné).
- **Ultérieur** — migration progressive de Prompt et Code vers le shell commun ;
  adaptateurs PDF et formats complexes ; autres briques Chat (outils
  supplémentaires, etc.) si l'usage les justifie.
