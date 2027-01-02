# TICKET-01 — Sélecteur unique et classification automatique des pièces jointes

- PRD : `PRD-044-chat-composer-attachments-ui`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-044 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Remplacer les deux boutons et les deux inputs fichiers du composeur Chat par un
seul bouton déclencheur et un seul sélecteur mixte, avec classification
automatique images/documents et upload conforme aux endpoints et limites
existants.

## Périmètre

- Nouveau module `custom_packs/nex/web/nex_agent/shared/composer-attachments.js` :
  - constantes `MAX_ATTACHMENTS = 4`, `IMAGE_TYPES`/`IMAGE_EXTENSIONS`,
    `TEXT_EXTENSIONS` (alignées backend), `ATTACHMENT_ACCEPT` combiné ;
  - fonction(s) pure(s) de classification d'un fichier/sélection
    (`image` / `text` / `unsupported`) par MIME + extension, insensible à la
    casse, ordre conservé.
- `custom_packs/nex/web/nex_agent/ateliers/chat.js` :
  - slot `composer-extra` : un seul bouton rond `iconSvg("plus")` (classes
    `nxa-btn nxa-composer-attach`, `aria-label`/`title` anglais « Add
    attachments ») + un seul `input` caché `type="file" multiple` avec
    `accept` combiné ; le compteur `state.attachmentCount` est créé pour la
    rangée de badges (son placement final est T02) ;
  - supprimer les deux boutons (`nxa-chat-add-image` / `nxa-chat-add-text`) et
    les deux inputs (`nxa-chat-image-input` / `nxa-chat-text-input`) ;
  - remplacer `uploadFiles(files, kind)` par un traitement unique de sélection :
    classer les fichiers, vérifier la limite `4 - attachments` sur les fichiers
    supportés, refuser les non supportés avec statut/notification explicite,
    refuser les images si `config.vision === false` avec le message
    « does not support vision » existant tout en acceptant les textes du lot
    mixte, uploader séquentiellement dans l'ordre (images → `POST /api/assets`,
    textes → `POST /api/files` + `X-File-Name`), conserver `state.uploading`,
    `renderAttachments()`, `attachmentPayload()` et le comportement d'erreur
    (arrêt du lot, pièces déjà ajoutées conservées) ;
  - input réinitialisé après sélection (`value = ""`), bouton et retrait
    désactivés pendant upload/tour en cours (via `syncControls`).
- Tests :
  - nouveau test Node `custom_packs/tests/nex_agent_composer_attachments.test.mjs`
    pour la classification pure (images MIME/ext, textes, PDF/autres,
    casse, ordre, accept combiné) ;
  - `custom_packs/tests/test_nex_web_structure.py` : ajouter
    `composer-attachments.js` à l'ensemble exact `NEX_AGENT_SHARED` ;
  - `custom_packs/tests/test_nex_agent_ui_chat.py` : adapter les assertions
    (bouton unique, input unique, accept combiné, classification, absence des
    deux anciens boutons/inputs, conservation du message de limite et de vision) ;
  - `custom_packs/tests/test_nex_agent_ui_chat_parity.py` : retirer les attentes
    des deux boutons/inputs Chat (garder les marqueurs legacy Prompt/Code) ;
  - éventuel nouveau test Python wrapper ou test statique associé.

Hors périmètre : modification du gabarit du composeur / CSS de carte / placement
des badges au-dessus du champ (T02), docs/version/runtime (T03), backend,
Prompt/Code legacy, nouveaux formats.

## Plan d'attaque

- Contexte / faits observés : `chat.js` l. 220–257 (deux boutons/inputs),
  `uploadFiles(files, kind)` l. 1419–1478, `renderAttachments` l. 938–971 ;
  endpoints `/api/assets` et `/api/files` inchangés ; `test_nex_web_structure.py`
  liste exacte des modules shared.
- Étapes : créer le module de constantes/classification + test Node ; remplacer
  le slot `composer-extra` par bouton/input uniques ; unifier l'upload et la
  classification ; adapter les tests statiques ; vérifier `node --check` et la
  suite pack.
- Vérification prévue : test Node de classification qui échoue si le tri ou
  l'accept change ; test statique qui échoue si les deux anciens boutons/inputs
  reviennent ou si la limite 4/vision disparaît ; `custom_packs/tests` complet.

## Critères d'acceptation

- [x] PRD-044 validé par l'utilisateur (date) avant exécution.
- [x] Un seul bouton `+` rond et un seul input fichier multimodal dans Chat ;
      les deux anciens boutons/inputs ont disparu.
- [x] Sélection mixte correctement classée et uploadée vers les bons endpoints
      dans l'ordre ; non supportés refusés explicitement ; limite 4 et règle
      vision respectées.
- [x] `renderAttachments()` / `attachmentPayload()` / métadonnées inchangés.
- [x] Tests ajoutés/migrés, gates du pack au vert (`custom_packs/tests`,
      `node --check`), `STATUS.md` à jour.
- [x] Commit atomique référencé `[PRD-044/TICKET-01]`.

## Notes / décisions

- Implémenté le 2027-01-02 : module `composer-attachments.js` (constantes
  `MAX_ATTACHMENTS=4`, `ATTACHMENT_ACCEPT` combiné images + textes,
  classification pure MIME/extension ordonnée) ; slot `composer-extra` Chat
  remplacé par un bouton rond `nxa-composer-attach` (`plus.svg`) + un seul
  input `nxa-composer-file-input` ; `uploadFiles(files)` unifié (limite 4 sur
  fichiers supportés, non supportés refusés explicitement avec statut/notif,
  images refusées sans vision mais textes du lot mixte acceptés, endpoints
  `/api/assets` et `/api/files` inchangés) ; compteur `N/4` rendu dans
  `renderAttachments()` ; bouton/input désactivés via `syncControls()` ;
  tests Node `nex_agent_composer_attachments.test.mjs` + wrapper Python,
  `test_nex_web_structure.py` (module ajouté à `NEX_AGENT_SHARED`),
  `test_nex_agent_ui_chat.py` et `test_nex_agent_ui_chat_parity.py` migrés.
  Gates : `custom_packs/tests` 532/532 OK, `node --check` OK, checks headless
  draft et layout OK.
