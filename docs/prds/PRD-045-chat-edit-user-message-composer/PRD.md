# PRD-045 — `nexAgent` Chat : édition des messages utilisateur avec composeur unifié

- Référence : PRD-045
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé — validé définitif
- Date d'ouverture : 2027-01-02
- Validé par l'utilisateur le : 2027-01-02 (validé IRL, ajustement bordure inclus)
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-045/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2027-01-02, mode
> autonomie explicitement accordé pour l'exécution des tickets T01→T04.

## 1. Contexte et objectif

L'édition d'un message utilisateur Chat (PRD-035) utilise aujourd'hui une
fenêtre inline distincte du composeur PRD-044 :

- `chat.js` (`userEditorElement`, l. ~356–415) construit
  `.nxa-user-turn` > `.nxa-msg.user.nxa-msg-editing` (largeur 75 %, marge rail
  héritée) avec : textarea `.nxa-msg-edit-input` (bordure, `min-height:64px`,
  `resize:vertical`), mention `.nxa-msg-edit-hint`, erreur
  `.nxa-msg-edit-error`, puis `.nxa-msg-edit-actions` contenant un bouton
  `paperclip` en **lecture seule** (`createAttachmentAction`) + `Save &
  regenerate` + `Cancel` ;
- les pièces jointes de la cible sont copiées telles quelles et non
  modifiables (PRD-035 décision 7 : ajout/suppression reportés en v2) ;
- côté backend, `SessionRuntime.edit_user_message` (`session_ops.py`)
  reconserve `target["attachments"]` et `POST /api/nex_agent/<atelier>/session/edit`
  ne lit que `{session_id, entry_id, message}` ;
- côté composeur (PRD-044), la présentation et le comportement sont déjà en
  place : carte `.nxa-compose-main`, badges `.nxa-atelier-attachments`
  au-dessus du champ (alignés sur le retrait texte, hauteur uniforme 30 px),
  bouton `+` rond centré verticalement sur la rangée de badges, sélecteur unique
  images/textes avec classification automatique, quota 4 (bouton/input
  désactivés à `4/4`), viewer partagé (`openAttachmentViewer`), neutralisation
  du `button { min-height:32px }` du CSS hôte ; en revanche, l'essentiel de la
  logique d'upload/rendu des badges reste dans `chat.js` et les styles dans
  `.nxa-atelier-composer`, non réutilisables tels quels par l'éditeur.

**Objectif unique** : donner à la fenêtre d'édition d'un message utilisateur la
**même présentation et les mêmes fonctionnalités de pièces jointes que le
composeur** (ajout/suppression dans la limite de 4, types et règles vision
identiques, badges au-dessus, bouton `+`, viewer partagé), en **mutualisant le
contrôle et les styles** avec le composeur, tout en conservant la sémantique
d'édition PRD-035 (troncature, régénération, titre inchangé, rollback).

### Mesure du gap

| Aspect | Édition actuelle (PRD-035) | Cible (PRD-045) | Modification |
|---|---|---|---|
| Carte | `.nxa-msg-edit-input` simple textarea dans `.nxa-msg-editing` | Même carte/contrôle que le composeur PRD-044 | Extraire contrôle + styles partagés ; réutiliser dans `userEditorElement` |
| Pièces jointes | `paperclip` lecture seule, badge/popover PRD-038 | Badges au-dessus du champ, bouton `+` unique, picker mixte, ajout/suppression | Contrôleur partagé de pièces jointes (état, upload, badges, quota, vision) |
| Limites / vision | Conservées côté backend uniquement | Mêmes règles que le composeur : max 4, types PNG/JPEG/WebP + textes, refus non supportés, vision off | Upload côté UI + validation backend sur la liste finale |
| API édition | `{session_id, entry_id, message}` ; pièces jointes copiées | `attachments` optionnel : omis = conservées, fourni = remplace (dont `[]`) | Extension `edit_user_message` + route + validation avant mutation |
| Viewer | Viewer PRD-038 via `paperclip` | Même viewer partagé via clic sur badge `.nxa-attachment-open` | Réutiliser `openAttachmentViewer`/`closeAttachmentViewer` |
| Géométrie / hôte | Styles édit spécifiques ; harnais avec CSS hôte simulé inline | Alignement identique au composeur ; harnais charge `spaghui_app/web/style.css` | Scripts partagés + mise à jour du check headless édition |

## 2. Périmètre

### Inclus

1. **Mutualisation du composeur de pièces jointes (T01)**
   - Étendre `web/nex_agent/shared/composer-attachments.js` (déjà propriétaire
     des constantes et de la classification) avec un contrôleur réutilisable
     `createComposerAttachments(...)` (nom exact à fixer au ticket) couvrant :
     liste des pièces jointes, input fichier unique, bouton `+`, classification,
     file d'upload `/api/assets` et `/api/files`, quota 4, règles vision,
     rendu des badges `.nxa-attachment` avec bouton d'aperçu
     `.nxa-attachment-open`, compteur `N/4`, ouverture du viewer partagé,
     état désactivé/busy et payload `{asset,label}` / `{store_key,label}`.
   - Callbacks/options injectés par l'appelant (`fetch`, `notify`, `setStatus`,
     `getVision`, `onChange`, `onBusyChange`, `disabled`) pour que Chat
     composeur et éditeur partagent le même comportement sans coupler le module
     au runtime Chat.
   - Extraire les styles communs (carte, rangée de badges, champ, bouton `+`,
     badges 30 px, neutralisation `button { min-height:32px }`, focus) dans des
     classes partagées (ex. `.nxa-composer-card`, `.nxa-composer-field`,
     `.nxa-composer-attach`, `.nxa-composer-attachments`) utilisées par le
     gabarit Chat et la carte d'édition ; les styles Prompt/Code legacy restent
     inchangés et les tokens restent la seule source de couleurs.
   - Le comportement du composeur Chat PRD-044 est strictement inchangé
     (mêmes sélecteurs publics `.nxa-atelier-input`, `.nxa-atelier-attachments`,
     `.nxa-composer-attach`, `.nxa-composer-file-input`).
   - Tests ciblés (voir ticket) : classification Node, structure web, design
     tokens, parité Chat, check headless composeur. Aucune duplication de la
     logique d'upload/rendu entre composeur et éditeur.

2. **Backend : édition avec liste de pièces jointes (T02)**
   - `AgentRuntime.edit_user_message(..., attachments=...)` et route
     `POST /api/nex_agent/<atelier>/session/edit` acceptent un champ
     **optionnel** `attachments` :
     - champ **absent** → comportement PRD-035 conservé (pièces jointes de la
       cible recopiées telles quelles) ;
     - champ **fourni** (liste, y compris `[]`) → remplace la liste de pièces
       jointes du message utilisateur édité.
   - Validation **avant toute mutation** (mêmes règles que le composeur/la
     pipeline d'attachements) : liste de descripteurs valides, **max 4**,
     formats images PNG/JPEG/WebP et textes `.txt/.md/.json/.csv/.yaml/.yml/.xml/.log`,
     existence/validité des assets et `store_key`, refus explicite des formats
     non supportés/PDF ; capacité `vision` : images refusées si le modèle ne la
     porte pas (un texte ou une liste vide reste accepté), cohérent avec le
     serveur ; erreurs de validation → 400 sans mutation de la session.
   - Persistance des métadonnées cohérente avec les messages existants
     (`asset`/`label`/dimensions/mime pour les images, `kind:"text"`,
     `store_key`, `label`, taille pour les textes), troncature à partir de
     l'entrée cible, nouveau message utilisateur, `start_turn` sur ce message,
     audit `edit_message`, titre inchangé, `updated_at`/cache de sessions,
     rollback si le démarrage du tour échoue, message édité + nouvelles pièces
     conservés si la génération échoue ensuite — sémantique PRD-035 inchangée.
   - Réponse `{session, turn}` inchangée ; aucun changement de schéma v2.
   - Tests Python ciblés (voir ticket) sur préservation (champ omis),
     remplacement mixte, suppression (`[]`), limite 4, asset/store_key invalide,
     vision off, rollback/échec génération, audit/liste/cache, route API et
     compatibilité du body PRD-035.

3. **UI : fenêtre d'édition unifiée et pièces jointes éditables (T03)**
   - `userEditorElement` réutilise le contrôleur et les classes partagées T01 :
     même carte que le composeur, badges `.nxa-atelier-attachments` au-dessus
     du textarea (alignés sur le texte, hauteur 30 px), bouton `+` centré sur
     la rangée de badges, `padding-left: var(--nex-space-40)`, compteur `N/4`,
     badges cliquables ouvrant le viewer partagé, bouton/input désactivés à
     `4/4`, sélection mixte et tri automatique, refus explicites, règles vision
     identiques.
   - La carte d'édition conserve son périmètre propre : largeur max 75 % et
     marge rail `.nxa-user-turn`, mention `Saving removes later messages and
     regenerates the response.`, erreur `role="alert"`, boutons `Save &
     regenerate` / `Cancel`, `Ctrl/Cmd+Entrée` = sauver, `Échap` = annuler,
     focus initial et restitué, désactivation pendant `editing.busy`.
   - État d'édition initialisé avec les pièces jointes du message cible
     (copie modifiable) ; ajout/suppression avant sauvegarde ; la sauvegarde
     envoie `{session_id, entry_id, message, attachments}` (payload mappé
     `asset`/`store_key` + `label`) ; annulation restaure la bulle d'origine
     sans modifier l'historique (les fichiers déjà uploadés restent dans les
     stores, comme pour un brouillon de composeur annulé) ; erreur de validation
     conserve l'éditeur, son contenu et ses pièces jointes sans muter
     l'historique.
   - Suppression de l'ancien bouton `paperclip` lecture seule de l'éditeur
     (remplacé par le contrôle unifié) ; le rendu des messages envoyés
     (paperclip/popover PRD-038) reste inchangé.
   - Tests : contrats statiques mis à jour, check headless édition migré pour
     charger le **vrai** CSS hôte (`spaghui_app/web/style.css`, suppression du
     `<style>` simulé inline) et couvrir : géométrie/carte identiques au
     composeur (centres bouton/badges, alignement au-dessus du champ),
     ajout/suppression mixte image+document, quota 4 (bouton/input désactivés),
     viewer image/document/`Échap`/focus, vision off, payload d'édition avec
     `attachments`, conservation des pièces sur erreur, annulation, largeur
     75 %/rail, clavier/focus, non-régression composeur et messages.

4. **Documentation, runtime, version, gates complètes et validation IRL (T04)**
   - Docs : READMEs pack/`nex_agent` (édition unifiée + pièces jointes
     éditables + API `attachments`), `CHANGELOG.md`, `STATUS.md`,
     `docs/prds/README.md`, PRD/tickets ; note de supersession PRD-035
     décision 7/backlog édition des pièces jointes dans PRD-045.
   - Version pack-local `nexAgent` **0.3.0** (MINOR : nouvelle capacité
     d'édition des pièces jointes + champ API additif), runtime recopié
     `custom_packs/nex/` → `data/custom_nodes/nex/` (`diff -rq -x '__pycache__'`
     vide).
   - **Batterie complète de clôture** (selon `docs/prds/README.md`) :
     `custom_packs/tests`, `spaghui_app/tests`, `node --check` sur tous les JS,
     `scripts/check_install.py --mode cuda --require-cuda`, lint brain,
     `scripts/check_status.py` ; recette IRL Chat (ajout/suppression image +
     document, quota 4, viewer, vision off, sauvegarde/régénération, annulation,
     erreur, largeur étroite/sidebar repliée) ; aucun push.

### Exclus (hors périmètre)

- Prompt/Code legacy : aucune édition inline ni barre d'actions unifiée.
- Édition/régénération des réponses assistant, branches/fork de session,
  édition d'autres messages que l'utilisateur cible, changement du titre.
- Nettoyage des assets/fichiers orphelins après suppression d'une pièce ou
  annulation d'édition ; nouvel onglet/route de stockage ; PDF et formats non
  supportés.
- Modification du schéma de session v2, du protocole `/poll`/`/chat`, de la
  sémantique de troncature/rollback PRD-035, ni du rendu des messages
  (paperclip/popover PRD-038).
- Glisser-déposer, collage presse-papiers, réordonnancement des badges,
  prévisualisation hors viewer partagé, barre de progression/annulation
  d'upload.
- Cœur SpaghUI, dépendances, build JS, push/PR amont, i18n runtime (English-first
  seulement ; PRD-042 non mêlé).

## 3. Contraintes techniques

- 100 % `custom_packs/nex/` + `custom_packs/tests` ; JS vanilla sans build,
  Python stdlib-only, aucune modification cœur ; nouveaux libellés anglais.
- Mutualisation obligatoire : le contrôleur de pièces jointes et les styles de
  carte/badges/bouton doivent être partagés entre composeur et éditeur ; pas de
  copie de `uploadFiles`/`renderAttachments` dans `userEditorElement` ; si un
  nouveau module `shared/` est créé, l'ajouter à la liste exacte
  `NEX_AGENT_SHARED` de `test_nex_web_structure.py` ; `index.js` reste ≤ 600
  lignes.
- Style hôte : `spaghui_app/web/style.css` impose `button { min-height:32px }` ;
  les boutons internes des badges et le bouton `+` doivent neutraliser ce
  minimum dans les styles partagés ; tout harnais headless concerné charge le
  CSS hôte réel (pas de copie inline approximative).
- API : `attachments` optionnel additif et rétrocompatible (body PRD-035 sans
  `attachments` conservé) ; validation complète avant mutation ; session v2
  inchangée ; audit `edit_message` conservé ; erreurs explicites en anglais
  cohérentes avec l'existant.
- CSS : tokens `--nex-*` exclusivement pour les couleurs et dimensions
  existantes ; styles Prompt/Code legacy et marqueurs de
  `test_legacy_css_markers_stay_intact` intacts ; `prefers-reduced-motion`
  respecté.
- Accessibilité : badges cliquables (`aria-label` Preview …), bouton `+`
  aria-label/title, focus viewer restitué, `role="alert"` erreur, `Échap` et
  `Ctrl/Cmd+Entrée`, focus initial/restitué, disabled pendant busy.
- **Gates** (stratégie validée, `docs/prds/README.md`) : chaque ticket liste
  ses commandes ciblées ; la batterie complète est réservée à T04 et aux
  changements de contrat partagé (T01/T02 touchent des contrats partagés →
  inclure les tests des consommateurs concernés dans leur set ciblé).
- Gates de référence avant PRD : `custom_packs/tests` **536**, `spaghui_app/tests`
  **183**, `node --check`, `check_install.py --mode cuda --require-cuda`, lint
  brain 13 notes / 0 erreur, `scripts/check_status.py`.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Glisser-déposer / collage presse-papiers dans l'éditeur | différé | Non demandé ; même limite que le composeur (aucun handler actuel). |
| Réordonnancement des badges en édition | différé | Ordre conservé. |
| Nettoyage des assets/fichiers uploadés lors d'une annulation | différé | Risque de partage d'assets entre sessions ; hors périmètre comme PRD-035. |
| Migration de l'édition/actions vers Prompt/Code legacy | différé | Nécessite l'adaptation de leur architecture. |
| Édition des réponses assistant / régénération seule | différé | Contrat de troncature assistant distinct. |
| Barre de progression / annulation d'upload | différé | Statut texte existant conservé. |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Périmètre UI/API | validé (utilisateur, 2027-01-02) | Édition inline Chat uniquement ; route `/session/edit` reste générique scopée atelier ; Prompt/Code legacy inchangés. | 2027-01-02 |
| 2 | Pièces jointes éditables | tranché (utilisateur, 2027-01-02) | Oui, mêmes fonctionnalités que le composeur : ajout et suppression dans les limites fixées (max 4, types images/textes, refus non supportés, règles vision). | 2027-01-02 |
| 3 | Contrat API `attachments` | validé (utilisateur, 2027-01-02) | Champ optionnel : absent = pièces de la cible conservées (compat PRD-035) ; fourni (liste, dont `[]`) = remplace la liste ; validation avant mutation. | 2027-01-02 |
| 4 | Mutualisation | validé (utilisateur, 2027-01-02) | Contrôleur partagé dans `shared/composer-attachments.js` + classes/styles de carte/badges/bouton partagés entre composeur et éditeur ; aucune duplication d'upload/rendu. | 2027-01-02 |
| 5 | Présentation éditeur | validé (utilisateur, 2027-01-02) | Même carte/contrôle que le composeur (badges au-dessus, `+` centré sur la rangée, `padding-left:40`, viewer, quota) ; mention/erreur/`Save & regenerate`/`Cancel` conservés dans la carte ; largeur 75 % et marge rail conservées. | 2027-01-02 |
| 6 | Sémantique d'édition | tranché | PRD-035 conservé : troncature + régénération, titre inchangé, audit, rollback si démarrage échoue, message édité conservé si génération échoue. | 2027-01-02 |
| 7 | Version / runtime | validé (utilisateur, 2027-01-02) | `nexAgent` **0.3.0** (MINOR : nouvelle capacité d'édition des pièces jointes + champ API additif), runtime recopié, aucun push. | 2027-01-02 |
| 8 | Gates de test | validé (utilisateur, 2027-01-02) | Set ciblé par ticket (commandes exactes dans les tickets) ; batterie complète au ticket de finalisation T04 et sur changement de contrat partagé ; harnais headless fidèles (CSS hôte réel). | 2027-01-02 |

**Points bloquants avant exécution** : aucun — PRD validé le 2027-01-02,
propositions 1, 3, 4, 5 et 7 confirmées (« Choix validé »).

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Mutualiser le contrôleur et les styles du composeur de pièces jointes](tickets/TICKET-01-mutualiser-composeur-pieces-jointes.md) | — | validé |
| T02 | [Backend : accepter et valider les pièces jointes à l'édition](tickets/TICKET-02-backend-ajout-suppression-pieces-jointes.md) | — | validé |
| T03 | [UI : éditeur inline avec composeur unifié et pièces jointes éditables](tickets/TICKET-03-ui-editeur-composeur-unifie.md) | T01, T02 | validé |
| T04 | [Documentation, version 0.3.0, gates complètes et validation IRL](tickets/TICKET-04-docs-runtime-gates-irl.md) | T01, T02, T03 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (2027-01-02).
- [x] Contrôleur et styles des pièces jointes mutualisés entre composeur et
      éditeur, sans duplication ni régression composeur/messages.
- [x] Édition : ajout/suppression image/document dans la limite 4, quota
      (bouton/input désactivés à 4/4), vision off, badges cliquables + viewer,
      géométrie/carte identiques au composeur (headless avec CSS hôte réel).
- [x] Backend : `attachments` optionnel validé avant mutation, rétrocompatibilité
      body PRD-035, rollback/échec génération, audit/session v2 inchangés.
- [x] Documentation et `CHANGELOG.md`/`STATUS.md` à jour, `nexAgent` 0.3.0,
      runtime recopié diff vide.
- [x] Validation IRL utilisateur le 2027-01-02 (ajustement : suppression de l'outline focus du textarea d'édition) ; aucun push.

## 7. Validation et clôture

Implémentation exécutée en mode autonome le 2027-01-02 (T01 `abb880f`, T02
`b1e9c8c`, T03 `9cc31d4`, T04 à ce commit) :

- **T01 — mutualisation** : `createComposerAttachments` dans
  `shared/composer-attachments.js` (bouton `+`/input unique, upload, quota 4,
  vision, badges/compteur, viewer partagé, payload, disabled/dispose) ;
  `chat.js` migré sans duplication ; styles partagés `.nxa-composer-card`,
  `.nxa-composer-attachments`, `.nxa-composer-field`, `.nxa-composer-attach`
  (tokens uniquement, `min-height` hôte neutralisé), composeur PRD-044
  strictement inchangé.
- **T02 — backend** : `edit_user_message` accepte `attachments` optionnel
  (absent = conservé PRD-035 ; liste dont `[]` = remplace), validation via
  `attachment_factory().adapt_all` avant mutation (max 4, types/PDF, vision),
  métadonnées adaptées persistées, troncature/audit/rollback/échec génération
  inchangés, route `/session/edit` ne transmet la clé que si présente.
- **T03 — UI** : éditeur inline avec contrôleur/carte partagés (badges
  au-dessus, bouton `+` centré, `padding-left:40`, viewer/quota/vision),
  ajout/suppression de pièces jointes, `saveEdit` envoie `attachments`,
  hint/erreur/Save/Cancel/clavier/focus/largeur 75 %/rail conservés, paperclip
  lecture seule retiré ; check headless migré sur `spaghui_app/web/style.css`
  (suppression du `<style>` simulé) et étendu (géométrie/alignement, mixte,
  quota, viewer image/document, vision off, payload, erreur avec pièces
  conservées, annulation, étroit/sidebar).
- **T04 — docs/runtime/gates** : READMEs pack/agent, CHANGELOG, index PRD,
  `STATUS.md` à jour ; `nexAgent` **0.3.0** (MINOR) ; runtime recopié
  (`diff -rq -x '__pycache__'` vide).

Preuves gates complètes T04 : `custom_packs/tests` **541/541**, `spaghui_app/tests`
**183/183**, `node --check` sur tous les JS du pack et tests `.mjs` OK,
`scripts/check_install.py --mode cuda --require-cuda` OK (CUDA 13.2, INT8
ConvRot), lint brain 13 notes / 0 erreur, `scripts/check_status.py` OK ;
checks ciblés T01/T02/T03 au vert.

Validation IRL utilisateur Chat le 2027-01-02 : **OK** (édition, ajout/
suppression image+document, quota 4, viewer, vision off, sauvegarde/
régénération, annulation, erreur, étroit/sidebar) avec un ajustement
cosmétique appliqué (`e526928`) — suppression de
`.nxa-msg-edit-input:focus-visible` (outline clair autour du textarea) pour ne
conserver que la bordure accent de carte au focus ; assertion headless ajoutée
(`border: 0px`, `outline-style: none`), runtime recopié, non-régression
design tokens/composeur/parité/actions au vert. **PRD clos.** Aucun push
effectué.
