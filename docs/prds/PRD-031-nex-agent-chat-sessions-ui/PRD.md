# PRD-031 — `nexAgent` Chat : finaliser la section Sessions et l'historique

- Référence : PRD-031
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé — validé IRL le 2027-01-01
- Date d'ouverture : 2027-01-01
- Validé par l'utilisateur le : 2027-01-01
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-031/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2027-01-01 avec les
> options retenues (titre v1 déterministe sans fallback, métadonnées ligne 2
> date/heure + nb de messages + provider/model en tooltip/compact, route rename
> scopée, pas de rétrocompatibilité anciennes sessions). Exécution lancée le
> 2027-01-01 (tickets T01→T05, un commit par ticket, gates au vert par ticket,
> arrêt au dernier ticket et remise de la main pour validation IRL).

## 1. Contexte et objectif

PRD-029 a livré le socle d'ateliers, le gabarit et l'atelier Chat v1 ; les
amendements IRL ont ajouté la sidebar à sections exclusives, les icônes, les
animations et un message utilisateur optimiste. La section **Sessions** et le
cycle de vie des sessions restent à finir :

- les actions **New session** et **Delete** sont encore dans la toolbar du
  panneau principal ; `Delete` n'a plus de sens comme action globale ;
- la liste actuelle est une pile de boutons collés (provider/model + aperçu),
  sans titre de session, sans métadonnées aérées ni menu d'actions par entrée ;
- cliquer **New session** vide le chat mais **crée immédiatement une session
  backend vide**, avant le premier message : paradoxal, pollue l'historique
  avec des sessions vides et complique la génération du titre de session ;
- aucune notion de **titre/renommage** de session n'existe côté stockage.

Objectif vérifiable : une sidebar **Sessions** sobre et complète (bouton
Nouvelle session icône + tooltip, liste aérée à deux lignes, menu `…` avec
Renommer/Supprimer + modal de confirmation), et un **cycle de vie de session
différé** : le clic Nouvelle session crée un **brouillon local** ; la session
n'est persistée qu'au premier message, avec un titre généré à partir de ce
premier message ; renommage/suppression persistés sans casser les sessions
existantes ni Prompt/Code.

## 2. Périmètre

### Inclus

1. **Titre de session additif et renommage backend (T01)**
   - Ajouter le champ `title` au schéma de session (pas de logique de
     rétrocompatibilité pour les anciennes sessions sans titre) ;
     `SessionStore.new_session(..., title=...)` ; titre normalisé (trim,
     espaces compactés, longueur bornée ~120 chars, pas de secret).
   - Route scopée de renommage `POST /api/nex_agent/<atelier>/session/rename`
     (`{session_id, title}`), propriétaire atelier uniquement, validation,
     refus pendant un tour actif, audit additif éventuel ; réponse = record
     décoré.
   - Payload `/api/nex_agent/<atelier>/sessions` expose `title` ; **aucun
     fallback** ni dérivation pour les anciennes sessions sans titre (elles ne
     sont pas prises en charge, pas de migration).
   - Tests backend offline : création avec titre, titre vide/refusé, renommage
     (scope atelier, session absente, tour actif), sérialisation du champ.
2. **Section Sessions : bouton, liste aérée et menu par entrée (T02)**
   - **Bouton « Nouvelle session »** déplacé dans la **sidebar** (section
     Sessions) : bouton **icône** (ex. `+`) avec **tooltip** (`New session`),
     pas de texte redondant ; le bouton **Delete** est **supprimé** (plus de
     sens au niveau global) et la toolbar principale de Chat est nettoyée.
   - **Liste sobre et aérée** : chaque entrée sur **deux lignes** —
     - ligne 1 : **nom/titre de la session** (tronqué proprement, `title`) ;
     - ligne 2 : **métadonnées** (date/heure relative ou absolue, nombre de
       messages ; provider/model éventuellement en tooltip/compact selon place).
   - **Icône discrète à droite** (`⋯` / vertical ellipsis) ouvrant un **menu**
     avec **Renommer** et **Supprimer** :
     - **Renommer** : édition via petit champ/modal (prérempli, validation
       1–120 chars) → route rename → mise à jour liste/titre/en-tête actif ;
     - **Supprimer** : **modal de confirmation** (nom de la session, Annuler/
       Supprimer) ; jamais de suppression directe sans confirmation ;
     - actions désactivées pendant un tour actif ; clic sur la ligne charge la
       session ; session active mise en évidence discrètement (sans bouton
       massif) ; menu accessible clavier (Échap, focus).
   - État vide/chargement/erreur, feedback création/renommage/suppression/erreur
     via statut/toasts ; sidebar fermée : l'icône Sessions rouvre la sidebar et
     déplie Sessions ; footer/icônes et accordéon exclusif préservés.
3. **Cycle de vie différé : brouillon local puis création au premier message
   (T03)**
   - Clic **Nouvelle session** : vide la zone de chat/composer/pièces jointes
     et passe en **état brouillon local** (`state.draft`/session non
     persistée) — **aucun** `POST /session/new`, aucune session vide dans la
     liste, aucun appel au backend.
   - En état brouillon : les sélecteurs provider/model/thinking affichent les
     défauts du payload providers (ou la config par défaut courante) sans
     créer de session ; la configuration choisie est utilisée à la création.
   - **Premier envoi** : crée la session (`/session/new`) avec la config
     sélectionnée **et** le titre auto généré à partir du premier message
     (déterministe v1 : première ligne/texte normalisé, tronqué ~60 chars,
     fallback `New session` ; pas d'appel LLM supplémentaire en v1), puis envoie
     le message (message optimiste déjà en place) ; la session apparaît dans
     la liste avec son titre ; plus de session vide.
   - Si l'utilisateur change de session, clique à nouveau Nouvelle session ou
     ferme sans envoyer : le brouillon est abandonné, rien n'est persisté.
   - `refreshSessions`/chargement initial ne remplacent pas un brouillon actif
     par une session existante ; sélection d'une session existante quitte le
     brouillon ; persistance `localStorage` PRD-026 inchangée (pas de clé pour
     le brouillon).
   - Cycles : `Delete`/`New` utilisent les routes existantes ; `/compact` sans
     session ne crée pas de session ; pas de logique de compatibilité avec les
     sessions existantes sans titre.
   - Tests statiques + headless (aucun POST session/new avant le premier
     message ; création+envoi+liste+titre au premier message ; abandon brouillon ;
     nouvelle session suivante sans session vide ; reprise session existante).
4. **États, accessibilité, responsive et tests headless (T04)**
   - Menu `⋯` accessible (`aria-haspopup`, `aria-expanded`, rôles menu/
     menuitem, navigation flèches/Échap, focus restitué), modales Renommer/
     Supprimer (focus trap/Échap, `aria-modal`, labels), `aria-current` sur la
     session active, contrastes/discrets, réduction de mouvement.
   - Responsive sidebar ouverte/repliée : liste scrollable, titre/meta tronqués
     sans casser le footer, icône Nouvelle session + tooltip alignés ; pas de
     débordement à 250 px/39 px.
   - Tests statiques + headless Playwright (skippable si absent) : liste deux
     lignes + menu, rename, delete modal (annuler/confirmer), focus clavier,
     sidebar repliée, brouillon ; aucune régression Prompt/Code/géométrie.
5. **Documentation, runtime et validation IRL (T05)**
   - README pack (section Sessions, cycle brouillon → premier message, titre/
     renommage, menu/modal), `CHANGELOG.md`, `STATUS.md`, PRD/tickets.
   - Runtime recopié `custom_packs/nex/` → `data/custom_nodes/nex/` ; gates
     complètes ; recette IRL bornée (créer brouillon, vérifier absence de
     session vide, premier message → session titrée, renommer, supprimer avec
     modal, fallback, sidebar ouverte/fermée, Prompt/Code intacts).

### Exclus (hors périmètre)

- Recherche/filtre dans l'historique, épinglage, export/import, tags,
  suppression multiple, glisser-déposer de sessions.
- Rétrocompatibilité/fallback des sessions existantes sans titre (choix
  explicite : pas de fallback).
- Génération de titre par LLM (v1 simple et déterministe ; génération LLM au
  backlog), édition de la config provider/model/thinking dans la sidebar
  (→ PRD-032), refonte Prompt/Code legacy, cœur SpaghUI, push/PR amont.

## 3. Contraintes techniques

- Backend : `sessions.py`/`routes.py` (champ `title`, route `rename` scopée) ;
  **aucune rétrocompatibilité ni fallback** pour les sessions existantes sans
  titre ; propriété atelier PRD-026 conservée ; aucun secret dans les
  titres/sessions.
- Frontend : `custom_packs/nex/web/nex_agent/` (Chat/template/notifications/
  shell si toolbar), JS vanilla sans build, DOM + `textContent` (jamais
  `innerHTML` de contenu session), pas de nouvelle dépendance.
- Le brouillon ne doit **jamais** créer de session côté serveur avant le
  premier message ; `/session/new` reste la seule création ; la conversation
  optimiste et le streaming actuels restent compatibles.
- `Delete` global retiré ; menu/modal remplacent l'action directe ; le cycle
  suppression → fallback (session suivante ou brouillon) et le titre sont
  testés. Accessibilité clavier/`aria-*` ; `prefers-reduced-motion`.
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda`, lint brain ; tests headless
  Playwright skippables si absent.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Génération de titre par LLM (résumé premier échange) | reporté | v1 : titre déterministe depuis le premier message |
| Recherche/filtre et tags dans l'historique | reporté | après PRD |
| Actions par entrée supplémentaires (dupliquer/exporter) | reporté | menu extensible plus tard |
| Tri alternatif / épinglage | reporté | tri plus récent d'abord en v1 |

## 5. Décisions et points ouverts

| # | Sujet | Statut (tranché/ouvert) | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Bouton Nouvelle session / Delete | tranché (utilisateur) | Nouvelle session déplacé dans la sidebar (icône + tooltip) ; bouton Delete supprimé (plus de sens). | 2027-01-01 |
| 2 | Liste des entrées | tranché (utilisateur) | Liste sobre et aérée, deux lignes : titre + métadonnées (date, nb messages…) ; icône discrète à droite `⋯` ouvrant un menu Renommer/Supprimer (modal de confirmation pour Supprimer). | 2027-01-01 |
| 3 | Cycle de vie session | tranché (utilisateur) | Clic Nouvelle session = brouillon local (chat vidé, pas de session créée) ; session persistée seulement au premier message ; génération du titre à partir du premier message. | 2027-01-01 |
| 4 | Titre : stockage/auto | tranché (utilisateur) | v1 **simple** : génération déterministe depuis le premier message (normalisé/tronqué ~60 chars, fallback `New session` si message vide impossible) ; génération LLM pour un titre plus signifiant = backlog/évolution. **Aucun fallback** pour anciennes sessions sans titre. | 2027-01-01 |
| 5 | Renommage/Suppression backend | tranché (utilisateur) | Schéma proposé validé : route scopée `POST /api/nex_agent/<atelier>/session/rename` ; suppression via route existante ; refus pendant tour actif ; sélection de remplacement après suppression de l'active (session suivante ou brouillon). Pas de rétrocompatibilité sessions existantes. | 2027-01-01 |
| 6 | Métadonnées exactes ligne 2 | tranché (utilisateur) | Date/heure relative ou absolue + nombre de messages ; provider/model en tooltip ou compact si place ; pas de surcharge visuelle. | 2027-01-01 |
| 7 | Validation et mode | tranché (utilisateur) | PRD validé et lancé le 2027-01-01 avec les options retenues ; validé IRL le 2027-01-01, amendements UI appliqués. | 2027-01-01 |
| 8 | Amendement UI post-IRL | tranché (utilisateur) | Trait discret entre sessions ; menu `⋮` vertical avec zone cliquable carrée 24×24 ; bouton `+` devant le chevron (chevrons alignés, padding des titres aéré, bouton au bord avant chevron). | 2027-01-01 |
| 9 | Amendement IRL : suppression de l'active | tranché (utilisateur) | Après suppression d'une session active, afficher un **brouillon vierge** (chat/composer vidés, indice brouillon, aucune autre session auto-sélectionnée) au lieu de la première session de la liste ; les autres sessions restent dans la liste. | 2027-01-01 |

**Points bloquants avant exécution** : aucun (PRD validé et lancé).
**Non bloquants** : format exact de date, libellé des actions de modal.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Titre de session additif et renommage backend](tickets/TICKET-01-titre-session-backend.md) | — | validé |
| T02 | [Section Sessions : bouton icône, liste aérée et menu Renommer/Supprimer](tickets/TICKET-02-section-sessions-ui.md) | T01 | validé |
| T03 | [Cycle de vie différé : brouillon local et création au premier message](tickets/TICKET-03-brouillon-cycle-vie.md) | T01, T02 | validé |
| T04 | [États, accessibilité, responsive et tests headless](tickets/TICKET-04-etats-accessibilite-headless.md) | T02, T03 | validé |
| T05 | [Docs, runtime et validation IRL](tickets/TICKET-05-docs-tests-irl.md) | T01→T04 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2027-01-01).
- [x] Tous les tickets validés (gate au vert, commit référencé : T01 `c20ff16`,
      T02 `5154ca6`, T03 `d62059b`, T04 `69f7623`, T05 commit de clôture).
- [x] Critères observés hors navigateur : bouton Nouvelle session icône+tooltip
      dans la sidebar, Delete disparu, liste deux lignes aérée avec menu `⋯`
      (Renommer/Supprimer + modal), brouillon sans session vide jusqu'au
      premier message, titre auto généré, renommage/suppression persistés,
      états/accessibilité/responsive, Prompt/Code non régressés (tests
      headless Playwright + statiques).
- [x] Non-régression : `custom_packs/tests` **461/461**, `spaghui_app/tests`
      **183/183**, `node --check` OK, `check_install.py --mode cuda
      --require-cuda` OK, lint brain **13 notes / 0 erreur**.
- [x] Docs/runtime/recette hors navigateur consignés ; runtime recopié (diff
      vide hors `__pycache__`).
- [x] Validation IRL navigateur utilisateur le 2027-01-01 : « C'est bien, ça
      fonctionne comme attendu » ; amendements UI post-IRL appliqués (trait
      entre sessions, `⋮` vertical carré 24×24, `+` devant le chevron avec
      chevrons alignés et titres aérés) ; suppression de l'active → brouillon
      vierge au lieu de la première session restante ; contrôle visuel des
      retouches remis à l'utilisateur. push/PR : accord explicite requis (non
      effectué).

## 7. Validation et clôture

PRD validé et lancé le 2027-01-01 avec les options retenues. **T01→T05 livrés** :

- T01 `c20ff16` : `title` normalisé + `title_from_message` + liste, route
  scopée `session/rename`, refus tour actif (rename/delete) ; sans fallback
  anciennes sessions.
- T02 `5154ca6` : gabarit (`addAction`, toolbar vide masquée), section Sessions
  refondue (bouton `+` icône/tooltip, suppression Delete global, lignes deux
  lignes, menu `⋯`, modales Renommer/Supprimer, fallback).
- T03 `d62059b` : brouillon local (`state.draft`) sans `/session/new`, création
  au premier message avec titre auto déterministe, abandon/erreur/compact sans
  session vide.
- T04 `69f7623` : états chargement/erreur/brouillon, verrou tour actif, clavier
  menu/modales, focus trap/Échap/restauration, responsive, tests headless
  Playwright.
- T05 : docs (README pack + `nex_agent`, CHANGELOG, STATUS, PRD/tickets),
  runtime recopié, gates complètes, recette bornée.

### Gates (2027-01-01)

- `custom_packs/tests` : **461/461** OK (dont tests headless Playwright
  sessions/draft/a11y/layout/optimistic).
- `spaghui_app/tests` : **183/183** OK.
- `node --check` : OK (tous les JS `custom_packs/nex/web`).
- `scripts/check_install.py --mode cuda --require-cuda` : OK (CUDA 13.2,
  kernel INT8 ConvRot OK, 370 types ; tesseract absent non bloquant).
- Lint brain : 13 notes, 0 erreur.
- Runtime recopié `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide
  hors `__pycache__`).

### Validation IRL (2027-01-01)

Validation IRL utilisateur **OK** (« C'est bien, ça fonctionne comme attendu ») :
Nouvelle session/brouillon, premier message titré, liste, menu, renommage,
suppression, sidebar et Prompt/Code conformes. **Retouches UI demandées et
appliquées (amendement)** : trait de séparation discret entre sessions ; menu
d'action en ellipse **verticale `⋮`** avec zone cliquable **carrée 24×24**
(même correctif que le toggle) ; bouton **`+` placé devant le chevron** de
section pour aligner les chevrons entre sections, padding des titres aéré et
bouton au bord avant le chevron. **Dernier ajustement IRL** : suppression de
la session active → brouillon vierge (plus de sélection automatique de la
première session restante). Tests headless étendus (glyphe, zones carrées,
ordre `+`/chevron, alignement des chevrons, séparateur, brouillon après
suppression) ; runtime recopié. Contrôle visuel final des retouches remis à
l'utilisateur. Push `origin` volontairement différé (accord explicite requis).
