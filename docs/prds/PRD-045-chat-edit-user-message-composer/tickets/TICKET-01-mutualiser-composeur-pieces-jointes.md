# TICKET-01 — Mutualiser le contrôleur et les styles du composeur de pièces jointes

- PRD : `PRD-045-chat-edit-user-message-composer`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : PRD-045 validé le 2027-01-02 (mode autonomie).

## Objectif (atomique)

Extraire de `chat.js` et de `.nxa-atelier-composer` un contrôleur de pièces
jointes et des styles de carte/badges/bouton partagés, réutilisables par le
composeur Chat et la future fenêtre d'édition, sans changer le comportement du
composeur PRD-044.

## Périmètre

- `custom_packs/nex/web/nex_agent/shared/composer-attachments.js` :
  - conserver les exports actuels (`MAX_ATTACHMENTS`, listes, `ATTACHMENT_ACCEPT`,
    `classifyAttachmentFile(s)`) ;
  - ajouter un contrôleur réutilisable (nom/API exacts à définir dans le ticket
    lors de l'implémentation) qui possède : liste des pièces jointes, bouton `+`
    et input unique, classification, file d'upload `/api/assets` et
    `/api/files`, quota 4, règles vision, rendu des badges `.nxa-attachment`
    avec bouton d'aperçu `.nxa-attachment-open` et compteur `N/4`, ouverture du
    viewer partagé (`openAttachmentViewer`), état disabled/busy, reset et
    payload (`attachmentPayload`).
  - options/callbacks injectés (`fetchJSON`, `notify`, `setStatus`, `getVision`,
    `onChange`, `onBusyChange`, `disabled`) pour éviter tout couplage au runtime
    Chat ; la logique upload/rendu ne doit plus être dupliquée dans `chat.js`.
- `custom_packs/nex/web/assets/nex-ui.css` :
  - extraire les règles communes carte `.nxa-compose-main`-like, rangée de
    badges (30 px, retrait 40 px, masquée vide), champ/textarea
    (`padding-left:40`), bouton `+` 26 px centré sur la rangée de badges
    (`top:calc(var(--nex-space-8) + var(--nex-space-2))`), badges
    `.nxa-attachment-open`/`.nxa-attachment-remove` avec `min-height:0` contre
    le style hôte, focus/disabled, sous des classes partagées (ex.
    `.nxa-composer-card`, `.nxa-composer-field`, `.nxa-composer-attach`,
    `.nxa-composer-attachments`) ;
  - le composeur Chat conserve ses sélecteurs publics et son rendu visuel ;
    styles Prompt/Code legacy et marqueurs `test_legacy_css_markers_stay_intact`
    inchangés ; aucune couleur littérale.
- `custom_packs/nex/web/nex_agent/ateliers/chat.js` :
  - remplacer la logique locale d'upload/rendu des badges par le contrôleur
    partagé ; conserver le slot `composer-extra`, le bouton d'envoi, le statut,
    le compteur et l'état `uploading`/`syncControls` existants ;
  - `renderAttachments`, `uploadFiles`, `openComposerAttachmentViewer` et la
    gestion de `state.attachments` migrent sans changement de comportement.
- `custom_packs/nex/web/nex_agent/atelier-template.js` : appliquer les classes
  partagées nécessaires (sans casser le slot `composer-extra` ni les sélecteurs
  `.nxa-atelier-input` / `.nxa-atelier-attachments`).
- Tests ciblés :
  - `custom_packs/tests/nex_agent_composer_attachments.test.mjs` /
    `test_nex_agent_composer_attachments.py` (classification + éventuels
    helpers purs du contrôleur) ;
  - `test_nex_web_structure.py` (liste `NEX_AGENT_SHARED` inchangée ou nouveau
    module ajouté, imports résolus) ;
  - `test_nex_design_tokens.py` ;
  - `test_nex_agent_ui_chat_parity.py` et `test_nex_agent_ui_chat.py` migrés si
    sélecteurs/classes changent ;
  - `test_nex_agent_chat_composer_attachments.py` +
    `nex_agent_chat_composer_attachments_check.mjs` (non-régression complète du
    composeur PRD-044, CSS hôte réel).

Hors périmètre : fenêtre d'édition UI (T03), backend `session/edit` (T02),
changement de comportement ou de libellés du composeur, Prompt/Code legacy.

## Plan d'attaque

- Contexte / faits observés : logique d'upload/rendu dans `chat.js`
  (`renderAttachments`, `uploadFiles`, `openComposerAttachmentViewer`) ; styles
  Chat scopés `.nxa-atelier-composer` ; `composer-attachments.js` ne contient
  que constantes/classification ; viewer déjà partagé dans
  `message-attachments.js`.
- Étapes : définir l'API minimal du contrôleur avec callbacks ; l'implémenter
  dans `composer-attachments.js` ; migrer `chat.js` et le gabarit ; extraire
  les styles partagés en conservant le rendu ; mettre à jour tests statiques et
  vérifier le headless composeur ; `node --check` des JS modifiés.
- Vérification prévue (commandes ciblées) :
  - `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_composer_attachments.py'`
  - `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_web_structure.py'`
  - `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_design_tokens.py'`
  - `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_chat.py'`
  - `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_chat_parity.py'`
  - `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_chat_composer_attachments.py'`
  - `node --check custom_packs/nex/web/nex_agent/shared/composer-attachments.js custom_packs/nex/web/nex_agent/ateliers/chat.js custom_packs/nex/web/nex_agent/atelier-template.js`
  - `.venv/bin/python scripts/check_status.py`

## Critères d'acceptation

- [x] PRD-045 validé par l'utilisateur le 2027-01-02.
- [x] Contrôleur de pièces jointes partagé dans
      `shared/composer-attachments.js` ; `chat.js` ne duplique plus upload/rendu.
- [x] Styles carte/badges/bouton partagés (classes communes, tokens seulement,
      `min-height` hôte neutralisé), Prompt/Code legacy intacts.
- [x] Composeur Chat PRD-044 strictement inchangé (headless composeur + tests
      Chat/parité/tokens/statique au vert).
- [x] Notes du ticket et `STATUS.md` à jour.
- [x] Commit atomique référencé `[PRD-045/TICKET-01]`.

## Notes / décisions

- Implémenté le 2027-01-02 : contrôleur réutilisable
  `createComposerAttachments` dans `shared/composer-attachments.js` (bouton
  `+`/input unique, rendu badges + compteur, upload `/api/assets`/`/api/files`,
  quota 4, vision, viewer partagé, payload, disabled/dispose) ; `chat.js`
  migré sans duplication et conserve les wrappers `renderAttachments()`,
  `uploadFiles()`, `attachmentPayload()` ; styles communs `.nxa-composer-card`,
  `.nxa-composer-attachments`, `.nxa-composer-field`, `.nxa-composer-attach`
  (tokens uniquement, `min-height` hôte neutralisé), gabarit Chat migré avec
  classes partagées, rendu PRD-044 inchangé ; tests ciblés migrate/au vert
  (`test_nex_agent_composer_attachments.py`, `test_nex_web_structure.py`,
  `test_nex_design_tokens.py`, `test_nex_agent_ui_chat.py`,
  `test_nex_agent_ui_chat_parity.py`,
  `test_nex_agent_chat_composer_attachments.py`), `node --check` OK,
  `check_status.py` OK.
