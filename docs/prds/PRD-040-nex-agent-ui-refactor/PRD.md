# PRD-040 — `nexAgent` UI : dégraissage de `index.js` et mutualisation des ateliers

- Référence : PRD-040
- Nature : `tech` (destination : `docs/prds/`) — évolution locale du fork
- État : auto-validé (super autonome — validation IRL finale en attente)
- Date d'ouverture : 2027-01-02
- Validé par l'utilisateur le : 2027-01-02 (auto-validé en super autonome ; validation définitive après IRL et accord explicite)
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-040/TICKET-NN]`.
>
> **Gate PRD (C-003)** : ce PRD est une **proposition** (`brouillon`, tickets
> `à faire`). L'agent s'arrête après sa rédaction et attend la validation
> explicite de l'utilisateur avant toute branche, tout code ou tout commit de
> ticket.

## 1. Contexte et objectif

Le frontend `nexAgent` est devenu un ensemble de **trois implémentations
partiellement concurrentes** du même écran de conversation (Prompt, Code,
Chat), avec un monolithe d'orchestration et de la logique dupliquée. Faits
observés le 2027-01-02 :

- **Tailles** (`custom_packs/nex/web`, 18 fichiers JS, ~10 145 lignes) :
  `nex_agent/index.js` **2 483 lignes**, `ateliers/chat.js` **1 842**,
  `ateliers/code.js` **1 120**, `atelier-template.js` 700,
  `selection-bar.js` 698, `nex_loader/index.js` 649.
- **Responsabilités mélangées dans `nex_agent/index.js`** :
  1. cycle de vie de la mini-carte du nœud (`render`, `getState`,
     `updateMini`, watcher de run, `cleanupState`, migration sessions legacy) ;
  2. **l'atelier Prompt complet** (création/chargement/listing/suppression de
     sessions, rendu des messages, pièces jointes images, envoi/poll/stop,
     validation de prompt, compaction, profils) — `createLegacyPromptPane`
     et ~25 fonctions associées ;
  3. le shell de la modale (`createModal`, ~200 lignes de câblage DOM/events),
     les onglets, le montage de Code et Chat, les branches `legacy: true` ;
  4. la configuration providers/modèles/Thinking historique : `fillThinking`,
     `fillModels`, `paintConfig`, `paintConfigFromActive`,
     `readConfigFromControls`, `handleSelectorChange`,
     `applySelectionBarConfig`, `renderBadges`, tandis que la barre de
     sélection (PRD-032) porte désormais l'UI — le bloc `.nxa-config` est
     masqué (`hidden`) mais le code de peuplement/paint subsiste ;
  5. **tout le CSS** de Prompt, Code, Chat, shell et markdown (bloc
     `ensureStyle()`, ~268 lignes), y compris les styles des panneaux Code
     (`.nxa-code-*`, `.nxa-hitl-*`) et du template d'atelier.
- **Duplication inter-fichiers** (relevée par comptage) :
  `fetchJSON` ×3 (`index.js`, `chat.js`, `code.js`), `postJSON` ×3,
  `formatDuration` ×3 (copies identiques), `statsLine` ×3 (variantes FR/EN),
  `appendStats` ×3, `esc` ×2, `turnStatusText` ×3 (variantes FR/EN et
  libellés de phase différents). Chaque atelier réimplémente son cycle
  session/tour : chargement de session, envoi optimiste, polling, streaming,
  stop, compaction, édition, pièces jointes, rendu des segments/thinking,
  autoscroll, états busy/erreur.
- **Code spaghetti / mal pensé repéré** :
  - état global `NODE_STATES` (Map) + objet `state` fourre-tout de plusieurs
    dizaines de champs ad hoc mutés par des fonctions libres ;
  - `createModal` et `renderMessages` (~100 lignes chacun) mêlent requêtes DOM,
    écouteurs, état et règles métier ; nombreux `querySelector` répétés ;
  - logique de conversation dupliquée et divergente entre Prompt (FR),
    Code (FR) et Chat (EN) — pas de source commune pour les libellés/états ;
  - branches spéciales par atelier dans le shell (`legacy`, `atelier ===
    "chat"`, panes cachées, `syncModalTabs`) au lieu de laisser le registre
    d'ateliers piloter le montage ;
  - CSS ownership incohérent : `code.js`/`chat.js` n'ont aucun style propre,
    tout est dans `index.js` (et dans `atelier-template.js` pour Chat/sidebar),
    ce qui empêche de raisonner par module (PRD-039 sort le CSS en feuilles).
- **Code mort / résiduel vérifié** :
  - `web/nex_agent/ateliers/registry.js::unregisterAtelier` : export jamais
    utilisé ni testé ;
  - `web/nex_agent/shared/segments.js::segmentsSignature` : utilisé
    uniquement par un test Node/statique (API sans consommateur produit) ;
  - résidus de configuration legacy à confirmer au ticket T05 (fonctions de
    peuplement de `.nxa-config` masquée, contrôles/branches devenus
    inatteignables) ;
  - côté tests : ~60 fichiers lisent les sources JS et asservissent des
    chaînes de code/CSS — chaque extraction doit migrer ces assertions sans
    perdre la couverture de comportement (les tests headless, eux, testent le
    comportement via faux DOM et doivent rester la référence).

**Objectif unique** : réduire `nex_agent/index.js` à un **orchestrateur mince**
(mini-carte nœud + ouverture modale + onglets + glue sélection), en extrayant
l'atelier Prompt et en **mutualisant les utilitaires et le cycle
session/tour/rendu** entre Prompt, Code et Chat, avec **zéro changement de
comportement ni de rendu**.

## 2. Périmètre

### Inclus

1. **Utilitaires partagés** (`web/nex_agent/shared/`) :
   - `http.js` (`fetchJSON`, `postJSON` — un seul comportement d'erreur,
     capable de gérer la tolérance `providers` de l'appel initial si elle est
     encore nécessaire, documentée) ;
   - `format.js` (`esc`, `formatDuration`, `statsLine`, `appendStats`,
     `turnStatusText`) avec jeu de libellés par atelier (FR pour Prompt/Code,
     EN pour Chat) pour préserver strictement l'UI actuelle ;
   - suppression des copies dans `index.js`, `ateliers/chat.js`,
     `ateliers/code.js`.

2. **Atelier Prompt extrait** : `web/nex_agent/ateliers/prompt.js` (montage
   du pane Prompt, sessions, inputs, pièces jointes, envoi/poll/compact/
   validation, messages) ; `index.js` ne contient plus le HTML ni la logique
   du pane Prompt ; le registre déclare `mount: mountPromptAtelier`.

3. **Cycle session/tour mutualisé** : module(s) partagé(s) (proposition :
   `shared/session-turns.js` ou découpage `shared/session-client.js` +
   `shared/turn-polling.js`) fournissant :
   - CRUD/chargement/recherche/pagination de sessions et restauration de
     config ;
   - envoi optimiste, création/suivi de tour (`start`/`poll`/`stop`),
     streaming live, compaction, édition utilisateur (`Save & regenerate`),
     garde busy, gestion erreurs/statuts ;
   - consommé par Prompt, Code et Chat ; chaque atelier garde uniquement ses
     spécificités (Chat : sidebar/sessions/recherche, outils web ; Code :
     sandbox, explorer fichiers, HITL, approbations ; Prompt : profils,
     validation, sortie `finalize`).

4. **Rendu des messages mutualisé** : module(s) partagé(s) (proposition :
   `shared/message-view.js` + réutilisation de `segments.js`, `thinking.js`,
   `markdown.js`, `autoscroll.js`, `message-actions.js`,
   `message-attachments.js`, `context-stats.js`, `compaction.js`) pour :
   - rendu d'un message user/assistant (bulles, markdown, segments,
     thinking, stats, actions copie/édition, pièces jointes popover,
     marqueurs de compaction, footer) ;
   - gestion du bloc live (`pendingUser`, live timeline, flash tool call) et
     de l'autoscroll ;
   - Prompt/Code/Chat partagent le même rendu ; options par atelier
     (affichage actions, pièces jointes, validation errors, etc.).

5. **Dégraissage de `index.js`** :
   - cible **≤ ~600 lignes** (proposition) : `render`/mini-carte nœud,
     `createModal` (shell + onglet montage piloté par registre),
     sélection provider/modèle/Thinking + barre de sélection, badges d'état
     providers, watcher de run, cleanup/migration legacy ;
   - suppression des branches special-case par atelier quand le registre
     d'ateliers peut porter le montage ;
   - suppression du code de configuration legacy devenu inatteignable
     (`.nxa-config`/peuplement/`paintConfig` si plus utilisé par aucun
     chemin, vérifié par inventaire des références et tests) ; garder un
     fallback uniquement s'il est requis par un atelier legacy.

6. **Chasse au code mort UI pack** :
   - inventaire automatique (script/test stdlib ou Node sans dépendance)
     des exports/fonctions/CSS/classes non référencés dans `web/` et hors
     tests ;
   - décisions documentées : suppression de `unregisterAtelier`,
     `segmentsSignature` (supprimer export + test si aucun consommateur, ou
     documenter comme API testée — proposition : supprimer) ;
   - suppression des règles CSS devenues orphelines (en lien avec PRD-039) et
     des commentaires/imports obsolètes ;
   - gate légère : liste des symboles exportés non consommés (allowlist
     explicite pour les points d'entrée `render`/`mount*`/constantes d'API).

7. **Garde-fous et docs** :
   - tests headless de non-régression des trois ateliers (Prompt/Code/Chat) :
     sessions, envoi/poll/stop, édition, pièces jointes, compaction, HITL
     Code, sidebar Chat ;
   - test structurel : taille max de `index.js` (~600 lignes, seuil documenté
     et justifié), absence de duplication des helpers partagés (pas de
     redéfinition locale de `fetchJSON`/`formatDuration`/`statsLine`…),
     registre d'ateliers = point d'entrée unique des montages ;
   - migration des tests statiques lisant `index.js` vers les nouveaux
     modules/fichiers CSS (sans perte d'assertion) ;
   - doc (README pack/nex_agent, architecture web des ateliers), `CHANGELOG.md`,
     `STATUS.md`, runtime recopié, gates complètes, validation IRL.

### Exclus (hors périmètre)

- Changement de comportement, de rendu visuel, de libellés (FR/EN conservés),
  d'API HTTP ou de format de session ; unification English-first différée.
- Refonte des gabarits Prompt/Code vers `atelier-template.js` (parité
  d'abord ; convergence visuelle éventuelle dans un PRD ultérieur).
- Backend Python / runtime (`PRD-041`) ; design tokens/css (`PRD-039`, ici on
  consomme les feuilles extraites sans les modifier fonctionnellement).
- Ajouts de fonctionnalités (nouvelles actions, nouveaux ateliers).

## 3. Contraintes techniques

- JS vanilla ES modules sans build ni dépendance ; faux DOM des tests
  headless (Node) et stubs Python existants à préserver.
- **Comportement strictement conservé** : les tests headless existants
  (28 fichiers `.mjs` + tests Python statiques/headless) sont la référence ;
  toute migration d'assertion doit rester équivalente en sens.
- Dépend de PRD-039 (feuilles `tokens.css`/`nex-ui.css` et helper de
  chargement) : ce PRD n'ajoute pas de CSS embarqué et ne modifie pas les
  valeurs de style.
- Ordre d'extraction « étrangleur » : on déplace d'abord sans réécrire la
  logique (copie → suppression des copies quand le consommateur migre), puis
  on simplifie l'orchestrateur. Chaque ticket reste exécutable et testable
  seul, avec parité de comportement.
- Gates de référence : `custom_packs/tests` (≥ 513 avant PRD), `spaghui_app/tests`
  183, `node --check` tous JS, `check_install.py --mode cuda --require-cuda`,
  lint brain.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Unifier Prompt/Code sur `atelier-template.js` (sidebar/sections, look Chat) | différé | Après stabilisation du contrôleur partagé ; changement visuel à valider séparément. |
| Un module i18n pack-local (English-first) | différé | Déjà au BACKLOG ; ici libellés par atelier paramétrés dans `format.js`. |
| Découper `ateliers/chat.js`/`code.js` en sous-modules | différé | À réévaluer après mutualisation (les fichiers devraient beaucoup maigrir). |
| Supprimer `atelier-template.js` au profit des seuls ateliers | différé | Le template reste utile pour Chat et les nouveaux ateliers. |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Périmètre de refactoring | ouvert | **Proposition** : extraction behavior-preserving (Prompt → atelier, helpers partagés, contrôleur session/tour + rendu messages partagés, `index.js` orchestrateur) ; aucune refonte visuelle. | 2027-01-02 |
| 2 | Cible de taille `index.js` | ouvert | **Proposition** : ≤ ~600 lignes après T05 (contre 2 483 aujourd'hui), seuil verrouillé par test. | 2027-01-02 |
| 3 | Granularité du partage | ouvert | **Proposition** : petits modules composables (`http.js`, `format.js`, contrôleur session/tour, rendu messages) plutôt qu'un nouveau gros `shared/conversation.js`. | 2027-01-02 |
| 4 | Gabarits Prompt/Code vs Chat | ouvert | **Proposition** : conserver les gabarits actuels (Prompt/Code legacy, Chat template sidebar) dans ce PRD ; convergence plus tard. | 2027-01-02 |
| 5 | Code de config legacy `.nxa-config` | ouvert | **Proposition** : supprimer les fonctions devenues inatteignables après inventaire (références + tests), sans casser le chargement initial des providers. | 2027-01-02 |
| 6 | `segmentsSignature` / `unregisterAtelier` | ouvert | **Proposition** : supprimer `unregisterAtelier` ; supprimer `segmentsSignature` (export + test) si aucun consommateur produit n'émerge de l'inventaire. | 2027-01-02 |
| 7 | Langue des libellés partagés | ouvert | **Proposition** : `format.js`/contrôleur acceptent un jeu de libellés par atelier pour préserver FR (Prompt/Code) et EN (Chat) à l'identique. | 2027-01-02 |
| 8 | Exécution | ouvert | **Proposition** : validation explicite puis T01→T06 (mode autonome si accordé), arrêt au dernier ticket et validation IRL. | 2027-01-02 |

**Points bloquants avant exécution** : validation du PRD et arbitrage des points
1 à 7 (propositions fournies).
**Non bloquants** : noms exacts des modules partagés.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Helpers partagés `http.js`/`format.js` et suppression des doublons](tickets/TICKET-01-helpers-partages.md) | — | validé (366810c) |
| T02 | [Extraire l'atelier Prompt de `index.js` vers `ateliers/prompt.js`](tickets/TICKET-02-extraction-atelier-prompt.md) | T01 | validé (e289a57) |
| T03 | [Mutualiser le cycle session/tour (Prompt, Code, Chat)](tickets/TICKET-03-controleur-session-turn.md) | T02 | validé (5162109) |
| T04 | [Mutualiser le rendu des messages et pièces jointes](tickets/TICKET-04-rendu-messages-partage.md) | T03 | validé (commit T04) |
| T05 | [Dégraisser `index.js` en orchestrateur, purger le code mort et poser les garde-fous](tickets/TICKET-05-degraissage-index-code-mort.md) | T04 | validé (1cbc9e7) |
| T06 | [Documentation, runtime, gates complètes et validation IRL](tickets/TICKET-06-docs-runtime-gates-irl.md) | T05 | validé (IRL finale en attente) |

### Vérification finale du PRD

- [ ] PRD validé par l'utilisateur avant l'exécution des tickets (date : …).
- [ ] Tous les tickets validés (gate au vert, commit référencé).
- [ ] Critères de réussite observés : `index.js` ≤ ~600 lignes orchestrateur,
      atelier Prompt extrait, helpers/contrôleur/rendu partagés sans doublon,
      code mort purgé, tests headless des 3 ateliers au vert, rendu identique
      (IRL).
- [ ] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, README pack,
      `docs/prds/README.md`) ; runtime recopié.
- [ ] Merge vers la branche stable **après accord explicite** (main local
      uniquement, pas de push sans accord).

## 7. Validation et clôture

Implémentation livrée le 2027-01-02 en **super autonome** (T01→T06), PRD
**auto-validé** : `index.js` passé de 2 483 à ~567 lignes (orchestrateur),
atelier Prompt extrait (`ateliers/prompt.js`), helpers HTTP/format/session-tour/
rendu messages/config providers mutualisés, code mort UI supprimé
(`unregisterAtelier`, `segmentsSignature`), garde-fous taille/structure,
tests statiques/headless migrés, docs/README/CHANGELOG/STATUS à jour, runtime
recopié, gates complètes au vert.

**Validation IRL finale en attente** (passage en `validé définitif` après IRL
et accord explicite) : non-régression complète de la modale Prompt/Code/Chat,
pièces jointes, compaction, HITL Code, sidebar Chat, sélection
provider/modèle/Thinking, mini-carte nœud et badges providers.

### Retour IRL (2027-01-02)

Tests utilisateur :
- **Chat** : toutes les fonctionnalités sauf compaction auto — **VERT** ;
- **Code** : usage intensif des tools (lecture/écriture/édition) — **VERT** ;
- **Prompt** : test minimaliste ; erreur isolée à l'ajout d'une image, acceptée
  (atelier à reconstruire avec les briques récentes) ;
- changement provider/modèle, sessions, sidebar : aucune régression constatée.

Réserve acceptée : l'erreur d'ajout d'image de l'atelier Prompt n'est pas
bloquante pour ce PRD et relève de la future reconstruction de l'atelier.
Reste : compaction auto (Chat) et accord explicite pour le passage en
`validé définitif`.
