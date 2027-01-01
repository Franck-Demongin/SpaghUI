# PRD-029 — `nexAgent` : socle d'ateliers partagé et atelier Chat v1

- Référence : PRD-029
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé — validé IRL le 2027-01-01
- Date d'ouverture : 2027-01-01
- Validé par l'utilisateur le : 2027-01-01
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-029/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2027-01-01 ;
> exécution en **mode autonome** accordé explicitement le 2027-01-01
> (enchaînement T01→T10, un commit par ticket, gates au vert par ticket,
> arrêt au dernier ticket et remise de la main pour les tests IRL).

## 1. Contexte et objectif

Premier lot issu d'**ETUDE-006** (validée globalement le 2027-01-01,
`docs/etudes/ETUDE-006-nex-agent-ateliers-refonte/ETUDE.md`). L'étude a montré
que le backend des ateliers est déjà générique, mais que l'UI ne l'est pas :

- **Backend générique prêt** : `custom_packs/nex/nex_agent/ateliers/` expose un
  contrat `Atelier` (`base.py`, `PromptAtelier`, `CodeAtelier`), `routes.py`
  enregistre les routes scopées `/api/nex_agent/<atelier>/*` à partir d'un
  registre (mais `_ATELIER_IDS = ("prompt", "code")` est encore codé en dur),
  `sessions.py` isole les sessions par atelier (`sessions/<atelier>/`), le
  runtime partage providers, boucle tool-calling, compaction et HITL.
- **UI non mutualisée** : `custom_packs/nex/web/nex_agent/index.js`
  (~2 263 lignes) contient la coquille de la modale **et** l'UI de l'atelier
  Prompt ; `web/nex_agent/ateliers/code.js` (~1 118 lignes) a sa propre coquille
  (sélecteur de sessions `<select>`, explorer, approbations, viewer) ; pas de
  composant partagé pour sidebar, historique, notifications ou pièces jointes.
- **Notifications locales** : `nxa-status` dans `index.js`, `notice()` global
  dans `spaghui_app/web/app.js` non relié à la modale `nexAgent`.
- **Pièces jointes limitées aux images** (`POST /api/assets`, `data/assets`,
  max 4) ; le cœur expose déjà un upload générique `POST /api/files`
  (`spaghui_app/media_files.py`, hash + `data/files`, max 32 Mo) inutilisé par
  `nexAgent`, et il n'existe pas d'adaptateur par format.
- **Aucun outil web** dans `tools/` ; le registre d'outils et la boucle
  multi-tours acceptent de nouveaux `ToolSpec` et une allowlist par atelier.
- **Défauts/ordre** : `DEFAULT_ATELIER = "prompt"`, `normalize_atelier("")` →
  `prompt` ; l'onglet actif est porté par le paramètre de workflow
  `active_atelier` (PRD-026), la session active par `localStorage`
  (`spaghui.nex-agent.session.<atelier>.<nodeId>`).

Objectif unique et vérifiable : livrer un **socle d'ateliers déclaratif
(capacités + slots + notifications + pièces jointes)** et un **atelier Chat v1**
fonctionnel comme premier consommateur, avec **Chat en premier et défaut des
nouveaux nœuds**, **un PoC d'outil sans réseau**, **sans aucune régression** de
Prompt/Code. Les conversations existantes sont parquées hors du core dans un
espace `legacy` (repli et réinjection ultérieure éventuelle) ; le nouveau socle
ne porte aucune contrainte de compatibilité avec l'existant.

## 2. Périmètre

### Inclus

1. **Contrat d'atelier déclaratif et atelier Chat backend (T01)**
   - `Atelier` expose des **capacités explicites** (autoriser/interdire) dans
     un champ additif `capabilities` du payload `/api/nex_agent/providers`,
     tout en conservant les champs historiques (`id`, `label`, `description`,
     `tools`, `uses_prompt_profiles`, `sandbox_workspace`, `hitl`).
     Capacités prévues : `sessions`, `sidebar`, `attachments.images`,
     `attachments.text`, `tools`, `web.search`, `web.fetch`,
     `prompt_profiles`, `sandbox`, `hitl`, `validation`, `compaction`,
     `outputs.finalize`.
   - Nouvel atelier `Chat` (`ateliers/chat.py` + prompt système
     `prompts/ateliers/chat.md`) : `id="chat"`, `label="Chat"`, sans profils de
     prompt, sans sandbox/HITL/validation, allowlist d'outils initiale
     (`read_resource`, complétée par le PoC en T05), compaction héritée.
   - Ordre `chat`, `prompt`, `code` exposé par `list_ateliers_payload()` ;
     routes scopées `/api/nex_agent/chat/*` enregistrées automatiquement (plus
     de liste codée en dur divergente) ; sessions dans `sessions/chat/`.
   - Défaut du core : un atelier vide/omis normalise vers `chat` (plus de
     fallback `prompt` pour l'existant) ; `prompt` et `code` restent des
     ateliers valides.
2. **Espace legacy des sessions existantes (T02)**
   - Les conversations actuelles (`data/nex_agent/sessions/<atelier>/*.json`)
     sont migrées dans `data/nex_agent/legacy/sessions/` (hors de la racine de
     stockage du core) : **invisibles** de `SessionStore`, `/api/nex_agent/*`
     et des listes de sessions ; conservées intactes pour un repli manuel et
     une éventuelle réinjection ultérieure.
   - Migration idempotente, sans suppression ni écrasement (si `legacy` existe
     déjà, ne rien détruire), procédure de restauration documentée ; aucune
     compatibilité/fallback legacy n'est ajoutée au core.
3. **Compatibilité `active_atelier` et défaut des nouveaux nœuds (T03)**
   - Champ nœud `active_atelier` : options `chat`, `prompt`, `code` (Chat en
     premier), défaut `chat` pour les nouveaux nœuds.
   - Les workflows existants portant explicitement `"prompt"`/`"code"`
     conservent cette valeur (lecture normale du param) ; aucun traitement
     spécial des workflows legacy sans champ (ils suivent le défaut `chat`).
   - Front : normalisation/whitelist `active_atelier` étendue à `chat`, onglet
     restauré à la réouverture/au rechargement, persistance inchangée via
     `setParams`.
4. **Notifications pack-level (T04)**
   - Service commun testable sans DOM : niveaux `info`, `success`, `warning`,
     `error`/`alert`, émission/abonnement/cycle de vie, API souple.
   - Adaptateur DOM : **toasts globaux** (pile, autodismiss, fermeture,
     accessibilité `role`/`aria-live`) + hook de statut par atelier.
   - Réutiliser/envelopper `window.notice` du cœur **sans modifier le cœur** ;
     remplace progressivement `nxa-status`/`toolFlash` côté Chat.
4. **Pièces jointes : pipeline commun et adaptateurs texte (T05)**
   - Interface `AttachmentAdapter` + `AttachmentFactory` + registre par
     format/extension ; adaptateur **texte** v1 (`.txt`, `.md`, `.json`,
     `.csv`, `.yaml`, `.yml`, `.xml`, `.log`) et adaptateur **image**
     (enveloppe le pipeline existant PNG/JPEG/WebP sans le casser).
   - Upload/stockage : réutiliser `POST /api/files` du cœur (hash + extension,
     `data/files`, ≤ 32 Mo) et lecture via `media_files.upload_path` ; aucune
     modification du cœur. Refus explicites : type non supporté, PDF/binaire,
     taille texte > 1 Mo, plus de 4 pièces jointes par message.
   - Normalisation en texte (décodage UTF-8, refus si nul/binaire, en-tête
     nom/type) et métadonnées **additives** dans la session ; injection dans le
     contexte du message et références de ressources/compaction cohérentes avec
     les images (PRD-024/025).
5. **PoC outil bidon et allowlist Chat (T06)**
   - Nouveau `ToolSpec` de démonstration non mutant, déterministe, sans réseau
     ni secret (ex. `poc_echo`), enregistré dans le registre runtime quand il
     est autorisé par l'atelier ; ajouté à l'allowlist Chat.
   - Boucle tool-calling existante utilisée telle quelle (bornée) ; refus
     explicite si un outil hors allowlist est appelé.
   - Dégradation propre pour un modèle sans capacité `tools` : chat simple sans
     outils (avertissement/notice, pas de blocage).
6. **Coquille modale commune et registre d'ateliers frontend (T07)**
   - Extraire de `index.js` la **coquille modale** commune (backdrop/panneau,
     en-tête, barre provider/modèle/thinking, onglets générés depuis le payload
     `ateliers`, overlays globaux, cycle de vie) et un registre frontend
     d'ateliers déclaratif (capacités + slots).
   - Prompt et Code sont montés en **legacy via une façade/adaptateur** : DOM,
     classes, comportement et apparence inchangés ; aucun `if atelier === "code"`
     dans la nouvelle coquille.
7. **Gabarit commun d'atelier : sidebar, conversation, composer, slots (T08)**
   - Nouveau gabarit d'atelier piloté par les capacités : sidebar escamotable
     (sessions/historique + slot `sidebar-extra`), `toolbar`, zone de
     conversation (messages, Markdown/segments/thinking, auto-scroll,
     compaction, stats), composer + pièces jointes + slot `composer-extra`,
     slots `message-extensions`, `actions`, `notifications`.
   - Un atelier sans capacité `sidebar`/`attachments.*` ne rend pas les zones
     correspondantes ; Chat est le premier consommateur du gabarit ; Prompt et
     Code restent en legacy (migration progressive hors de ce PRD).
8. **Atelier Chat UI v1 (T09)**
   - Module d'atelier `chat` branché sur le gabarit : sidebar sessions/historique
     (liste, New session, Delete, session active), composer Envoyer/Arrêter,
     rendu des messages (Markdown/segments/thinking/stats), auto-scroll,
     notifications/toasts, statut.
   - Sélecteurs provider/modèle/thinking en **projection de la session**
     (PRD-026 : changement immédiat via `/api/nex_agent/chat/session/config`,
     verrou pendant un tour actif), clé de session active
     `spaghui.nex-agent.session.chat.<nodeId>`.
   - Pièces jointes images + texte (chips, retrait, erreurs explicites) via T04 ;
     ligne éphémère d'appel d'outil pour le PoC (T05) ; dégradations
     vision/outils signalées sans blocage.
   - Pas de profil de prompt, pas de validation/finalisation, pas de
     sandbox/HITL/viewer en v1.
9. **Documentation, tests, runtime et recette IRL (T10)**
   - README `nex_agent` (ateliers/capacités/slots, Chat, notifications,
     pièces jointes, PoC outil, compatibilité `active_atelier`), `CHANGELOG.md`,
     `STATUS.md`, `docs/prds/README.md`, PRD/tickets, `brain/` si connaissance
     durable.
   - Recopie runtime `custom_packs/nex/` → `data/custom_nodes/nex/` et recette
     IRL bornée ; gates complètes.

### Exclus (hors périmètre)

- **Outils web réels** (Ollama/Tavily, recherche/fetch, configuration,
  secrets, états/erreurs) : **PRD-030**, lot suivant.
- Migration complète de Prompt/Code vers le gabarit commun (façade legacy
  conservée ; lots ultérieurs) et ajout de la sidebar/notifications/pièces
  jointes texte à Prompt/Code.
- Adaptateurs PDF et formats complexes (interface prévue, refus explicite v1).
- Profils de prompt dans Chat, validation/finalisation dans Chat, sandbox/HITL
  dans Chat, atelier Workflow.
- Refonte visuelle complète de la modale, changement des contrats providers
  ou du schéma de session incompatible, modification du cœur SpaghUI
  (`spaghui_app/`, `nodes/`, `app.py`), nouvelle dépendance, build JS, PR amont.
- Téléchargement de modèles ou benchmarks longs.

## 3. Contraintes techniques

- **100 % dans `custom_packs/nex/`** (+ tests `custom_packs/tests`) ; UI vanilla
  ES modules sans build, Python stdlib-only, zéro dépendance nouvelle.
- **Aucune régression fonctionnelle** : Prompt/Code (DOM, classes, flux,
  `data-atelier`, tests statiques), sessions JSON v2 par atelier, compaction et
  ressources, propriété des sessions/configuration PRD-026, providers PRD-027/028,
  contrats `/api/nex_agent/<atelier>/*` restent fonctionnels. Les conversations
  existantes sont migrées dans `legacy` (T02), pas maintenues dans le core.
- **Point de vigilance tests UI** : 16 fichiers de tests lisent le source de
  `index.js`/`code.js` et vérifient des chaînes statiques. T07/T08 doivent
  préserver les marqueurs utiles ou adapter les assertions vers les nouveaux
  modules (tests de caractérisation), **sans affaiblir** la couverture.
- **Compatibilité `active_atelier` (sans contrainte existant)** :
  `context.getParams()` (`spaghui_app/web/node-extensions.js`) applique le
  défaut du champ quand le paramètre n'est pas stocké dans le nœud ; un ancien
  workflow sans `active_atelier` ouvrira donc le défaut `chat`. C'est assumé :
  les conversations actuelles sont dans `legacy` (T02) et aucun fallback
  `prompt` n'est requis.
- **Sécurité/taille** : validation stricte des types/tailles de pièces
  jointes ; aucun secret dans sessions/logs ; upload réutilisant le store cœur
  sans écriture arbitraire ; contenu modèle rendu via éléments + `textContent`
  (jamais `innerHTML` de contenu non fiable).
- **Accessibilité** : onglets `role="tablist"`/`tab`/`tabpanel` conservés,
  toasts `aria-live`, sidebar escamotable au clavier, focus non volé.
- **Langue** : les nouveaux modules UI (T07–T09) et toutes les nouvelles
  chaînes visibles sont écrits **en anglais** (English-first, aligné sur le
  cœur) ; Prompt/Code legacy ne sont pas traduits dans ce PRD (PRD séparé au
  `BACKLOG.md`).
- **Gates** : `custom_packs/tests` (unittest + tests Node `*.test.mjs`),
  `spaghui_app/tests` (179), `node --check` sur tous les JS `nex_agent`/shared,
  `scripts/check_install.py --mode cuda --require-cuda`, lint brain
  (`index.py`/`lint.py`), hook pré-commit. Tests GPU/IRL bornés et annoncés.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Fournisseurs d'outils web configurables (Ollama/Tavily) | reporté (PRD-030) | PoC bidon seulement ici |
| Migration Prompt/Code vers le gabarit commun et la sidebar | reporté | façade legacy en v1 |
| Pièces jointes texte pour Prompt/Code | reporté | Chat d'abord |
| Adaptateurs PDF/Office/archives | reporté | interface + factory seulement |
| Profils de prompt ou validation dans Chat | écarté | Chat reste un chat simple |
| Notifications intégrées au cœur (`window.notice`) | écarté | wrapper pack-level sans modifier le cœur |
| Slots supplémentaires (`header-extra`, `message-actions`) | reporté | ajout additif après usage |
| Réinjection de conversations `legacy` dans le nouvel écosystème | reporté | hors v1 ; fichiers conservés pour repli/réinjection manuelle ultérieure |

## 5. Décisions et points ouverts

Décisions issues d'ETUDE-006 (validée globalement le 2027-01-01). Les points
marqués « proposition » restent à confirmer explicitement à la validation de ce
PRD ; ils ne sont pas des ordres d'exécution.

| # | Sujet | Statut (tranché/ouvert) | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Base de conception | tranché (utilisateur) | ETUDE-006 §4–§5 validée globalement le 2027-01-01 ; PRD-029 = socle + Chat v1, PRD-030 = outils web. | 2027-01-01 |
| 2 | Sessions existantes et compatibilité `active_atelier` | tranché (utilisateur) | Les conversations actuelles migrent dans `data/nex_agent/legacy/sessions/` et deviennent invisibles du core `nexAgent` (aucune contrainte de compatibilité/fallback session) ; conservées pour repli et réinjection ultérieure éventuelle. `chat` premier, défaut des nouveaux nœuds et défaut core ; workflows existants avec `"prompt"`/`"code"` explicites inchangés ; workflows sans param suivent le défaut `chat`. | 2027-01-01 |
| 3 | Contrat capacités + slots | tranché (utilisateur) | `Atelier.capabilities` déclaratif exposé dans `/api/nex_agent/providers` (champs historiques conservés) ; slots `toolbar`, `sidebar-extra`, `message-extensions`, `composer-extra`, `actions`, `notifications` ; modules enregistrés via un contrat unique. | 2027-01-01 |
| 4 | Notifications | tranché (utilisateur) | Service pack-level niveaux `info/success/warning/error` + bus testable sans DOM ; adaptateur toasts globaux + statut atelier ; wrapper `window.notice` sans modification du cœur. | 2027-01-01 |
| 5 | Pièces jointes v1 | tranché (utilisateur, ok 2027-01-01) | Réutiliser `POST /api/files` (`data/files`, hash+extension) et `media_files.upload_path` (lecture) ; interface `AttachmentAdapter` + factory + registre ; texte `.txt/.md/.json/.csv/.yaml/.yml/.xml/.log` ≤ 1 Mo + images PNG/JPEG/WebP existantes ; max 4 pièces jointes/message ; PDF refusé explicitement ; métadonnées additives ; ressources/compaction comme les images. | 2027-01-01 |
| 6 | PoC outil bidon | tranché (utilisateur, ok 2027-01-01) | `ToolSpec` `poc_echo` non mutant, déterministe, sans réseau/secret, ajouté à l'allowlist Chat ; modèle sans capacité `tools` → chat simple dégradé avec notice, non bloquant. | 2027-01-01 |
| 7 | Découpage UI | tranché (utilisateur) | Coquille modale commune + registre (T07) puis gabarit d'atelier (T08) ; Prompt/Code legacy via façade sans changement visuel ; Chat premier consommateur (T09). | 2027-01-01 |
| 8 | Périmètre Chat v1 | tranché (utilisateur) | Sessions sidebar, composer, messages (Markdown/segments/thinking/stats/auto-scroll), config provider/modèle/thinking possédée par la session, pièces jointes images+texte, ligne tool éphémère, notifications ; pas de profil/validation/sandbox/HITL. | 2027-01-01 |
| 9 | Stockage/schéma session | tranché (utilisateur) | Aucun changement cassant du schéma v2 : champs de pièces jointes/métadonnées ajoutés de façon additive et tolérés absents par les sessions existantes. | 2027-01-01 |
| 10 | Découpage PRD | tranché (utilisateur) | PRD-029 (socle + Chat v1) puis PRD-030 (outils web) ; migration Prompt/Code ultérieure. | 2027-01-01 |
| 11 | Validation et séquencement | tranché (utilisateur) | PRD-029 validé le 2027-01-01 avec les propositions 3, 4, 7, 8, 9 ; exécution en **mode autonome** sur T01→T10, arrêt au dernier ticket et remise de la main pour tests IRL. | 2027-01-01 |
| 12 | Langue des nouveaux modules UI | tranché (utilisateur) | Anglais direct (English-first) pour les nouveaux modules/chaînes T07–T09 ; Prompt/Code legacy inchangés, traduction ultérieure via le PRD séparé inscrit au `BACKLOG.md`. | 2027-01-01 |
| 13 | Retour IRL Chat : parité visuelle legacy | tranché (utilisateur) | Tests IRL 2027-01-01 : Chat présent et fonctionnel (ajout texte/image OK) mais UI pas alignée sur les ateliers legacy → correction dans PRD-029 via **T11** (gabarit/Chat réutilisent structure+classes legacy) et **T12** (finitions, tests, runtime, revue IRL) ; ce n'est pas un report. **T11→T12 livrés le 2027-01-01**. Amendement post-capture : régression `.nxa-pane-host` sans CSS flex/hauteur (T07) corrigée, `grid-template-rows:minmax(0,1fr)` ajouté au gabarit, tests de régression ajoutés ; contrôle IRL visuel des 3 onglets à refaire. | 2027-01-01 |

**Points bloquants avant exécution** : aucun (PRD validé). **Non bloquants** :
libellé/nom exact du PoC (`poc_echo` proposé), styles précis des toasts, seuil de
troncature du texte adapté.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Contrat d'atelier déclaratif et atelier Chat backend](tickets/TICKET-01-contrat-capacites-chat-backend.md) | — | validé |
| T02 | [Espace legacy des sessions existantes](tickets/TICKET-02-legacy-sessions.md) | — | validé |
| T03 | [Compatibilité `active_atelier` et défaut des nouveaux nœuds](tickets/TICKET-03-active-atelier-compat.md) | T01 | validé |
| T04 | [Notifications pack-level : service, toasts et statut atelier](tickets/TICKET-04-notifications.md) | — | validé |
| T05 | [Pièces jointes : pipeline commun et adaptateurs texte](tickets/TICKET-05-pieces-jointes-adaptateurs.md) | — | validé |
| T06 | [PoC outil bidon et allowlist Chat](tickets/TICKET-06-poc-outil-bidon.md) | T01 | validé |
| T07 | [Coquille modale commune et registre d'ateliers frontend](tickets/TICKET-07-coquille-modale-registre.md) | T01, T03 | validé |
| T08 | [Gabarit commun d'atelier : sidebar, conversation, composer, slots](tickets/TICKET-08-gabarit-atelier.md) | T07 | validé |
| T09 | [Atelier Chat UI v1](tickets/TICKET-09-chat-ui-v1.md) | T04, T05, T06, T08 | validé |
| T10 | [Docs, tests, runtime et recette IRL](tickets/TICKET-10-docs-tests-irl.md) | T01→T09 | validé |
| T11 | [Parité structurelle et visuelle du gabarit/Chat avec les ateliers legacy](tickets/TICKET-11-parite-ui-gabarit-chat.md) | T08, T09 | validé |
| T12 | [Finitions Chat, tests de parité complémentaires, runtime et validation](tickets/TICKET-12-finitions-chat-validation.md) | T11 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2027-01-01).
- [x] Tous les tickets validés (gate au vert, commit référencé : T01 `7ee6cba`,
      T02 `3a7521c`, T03 `628116f`, T04 `15dfbfc`, T05 `11e9453`, T06 `85e2a59`,
      T07 `b9aea80`, T08 `f19cb9b`, T09 `ae04300`, T10 `ed9e650`,
      T11 `b000932`, T12 commit de clôture).
- [x] Critères de réussite observés hors navigateur : nouvel atelier Chat en
      premier/défaut backend + tabs dynamiques, workflow explicite
      `"prompt"`/`"code"` conservé, sessions legacy invisibles du core
      (`legacy/sessions/`, 75 fichiers migrés), Chat conversation + sessions +
      pièces jointes texte/images + PoC outil + notifications,
      Prompt/Code sans régression (façade legacy).
- [x] Tests IRL visuels du Chat aligné (T11/T12) validés par l'utilisateur le
      2027-01-01 (« Chat propre ») après redémarrage ; le premier passage IRL
      (2027-01-01) a validé le fonctionnement et signalé l'écart UI, corrigé
      par T11/T12 + amendement `.nxa-pane-host`.
- [x] Non-régression prouvée : `custom_packs/tests` **419/419**,
      `spaghui_app/tests` **183/183**, `node --check` OK,
      `check_install.py --mode cuda --require-cuda` OK, lint brain 13 notes/0
      erreur.
- [x] Documentation mise à jour (`README.md` pack, `CHANGELOG.md`,
      `STATUS.md`, PRD/tickets ; PRD anglais séparé laissé au `BACKLOG.md`).
- [x] Runtime recopié (`custom_packs/nex` → `data/custom_nodes/nex`, diff vide
      hors `__pycache__`) ; recette bornée hors navigateur consignée en §7.
- [x] Validation finale utilisateur et clôture le 2027-01-01 (« Chat propre »).
      Push `origin` volontairement différé (accord explicite ultérieur) ; aucun
      merge amont/PR (C-003/C-010).

## 7. Validation et clôture

PRD validé le 2027-01-01 (mode autonome, nouveaux modules UI en anglais direct).
**T01→T10 livrés** : contrat capacités + atelier Chat backend, migration legacy
des sessions existantes (75 fichiers), `active_atelier` défaut `chat`,
notifications pack-level, pièces jointes texte/images, PoC `poc_echo` +
dégradation `tools=false`, coquille modale + registre, gabarit d'atelier,
Chat UI v1 anglaise, docs/runtime.

### Gates (2027-01-01, après T11/T12)

- `custom_packs/tests` : **419/419** OK.
- `spaghui_app/tests` : **183/183** OK.
- `node --check` : OK (tous les JS `nex_agent`, ateliers, shared).
- `scripts/check_install.py --mode cuda --require-cuda` : OK (CUDA 13.2,
  kernel INT8 ConvRot OK, 370 types).
- Lint brain : 13 notes, 0 erreur.
- Runtime recopié `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide
  hors `__pycache__`).

### Recette bornée (hors navigateur)

- Suites offline : capacités/ateliers/Chat backend, migration `legacy` +
  invisibilité core, `active_atelier` + helper Node, notifications (service +
  bus sans DOM), pièces jointes (adaptateurs texte/images, refus PDF/binaire/
  taille, upload `/api/files`, contexte/historique/compaction), PoC outil
  boucle multi-tours + dégradation `tools=false`, gabarit/shell/registre
  (helpers Node), UI Chat statique + `node --check`.
- Tests IRL navigateur (premier passage 2027-01-01) : Chat présent, sessions,
  ajout texte/image et fonctions OK ; **écart UI signalé par l'utilisateur**
  (Chat trop différent des ateliers legacy) → correction T11/T12 (structure et
  classes CSS legacy réutilisées, sidebar style Code, chips/boutons/messages
  alignés). **Amendement 2027-01-01** : capture IRL montrant la zone messages
  à 0 px → cause `.nxa-pane-host` sans CSS de hauteur (T07) ; correctif CSS
  coquille + `grid-template-rows:minmax(0,1fr)` gabarit + test de géométrie
  réelle headless `test_nex_agent_ui_layout.py` (paneHost 638 px, messages
  472 px, composer/status en bas, sidebar étirée, Prompt non régressé).
  Tests IRL visuels du rendu corrigé **remis à l'utilisateur** (redémarrage
  SpaghUI requis pour le runtime recopié) pour validation finale.
