# TICKET-03 — UI : éditeur inline avec composeur unifié et pièces jointes éditables

- PRD : `PRD-045-chat-edit-user-message-composer`
- Statut : validé
- Dépend de : T01, T02
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : PRD-045 validé le 2027-01-02 (mode autonomie).

## Objectif (atomique)

Remplacer la fenêtre d'édition inline de Chat par la même carte/contrôle de
pièces jointes que le composeur (ajout/suppression, quota, vision, badges,
viewer), avec sauvegarde de `attachments` vers la route d'édition, en conservant
la sémantique PRD-035.

## Périmètre

- `custom_packs/nex/web/nex_agent/ateliers/chat.js` (`userEditorElement` et
  état `editing`) :
  - réutiliser le contrôleur partagé T01 et les classes/styles partagés T01
    pour la carte : badges `.nxa-atelier-attachments` au-dessus du textarea
    (`padding-left:var(--nex-space-40)`), bouton `+` centré sur la rangée de
    badges, input unique mixte, compteur `N/4`, badges cliquables
    `.nxa-attachment-open` ouvrant le viewer partagé, bouton/input désactivés à
    `4/4`, règles vision et refus non supportés identiques au composeur ;
  - initialiser la liste éditable depuis `message.attachments` (copie) ;
    ajout/suppression avant sauvegarde ;
  - conserver la carte d'édition : `.nxa-user-turn` (marge rail 22 px),
    `.nxa-msg.user.nxa-msg-editing` largeur max 75 %, hint `Saving removes later
    messages and regenerates the response.`, erreur `role="alert"`, boutons
    `Save & regenerate` / `Cancel`, focus initial/restitué, `Ctrl/Cmd+Entrée` =
    sauver, `Échap` = annuler, disabled pendant `editing.busy` ;
  - supprimer l'ancien bouton `paperclip` lecture seule de l'éditeur ;
  - `saveEdit` envoie `{session_id, entry_id, message, attachments}` (payload
    `{asset,label}` / `{store_key,label}` dans l'ordre) ; une erreur conserve
    éditeur, contenu et pièces jointes sans muter l'historique ; annulation
    restaure la bulle d'origine (les fichiers déjà uploadés restent dans leurs
    stores) ;
  - conserver le rendu des messages envoyés (paperclip/popover PRD-038) et le
    composeur PRD-044 inchangés.
- `custom_packs/nex/web/assets/nex-ui.css` : réutiliser les classes partagées
  T01 pour la carte d'édition ; conserver les règles spécifiques édition
  (largeur 75 %, marge rail, hint/error/actions) sans littéral couleur.
- Tests ciblés :
  - `custom_packs/tests/test_nex_agent_chat_edit_ui.py` (contrats statiques
    migrés : plus de paperclip lecture seule dans l'éditeur, présence du
    contrôle partagé, payload `attachments`) ;
  - `custom_packs/tests/nex_agent_chat_edit_check.mjs` : **supprimer le `<style>`
    hôte simulé inline et servir le vrai `spaghui_app/web/style.css`** ;
    couvrir ouverture/annulation/erreur/clavier, géométrie carte et
    alignement bouton/badges identiques au composeur (centres < 1 px, CSS hôte
    réel), ajout/suppression image+document, quota 4 (bouton/input désactivés
    puis réactivés), viewer image/document/`Échap`/focus, vision off, payload
    d'édition avec `attachments`, conservation des pièces sur erreur,
    largeur 75 %/rail, focus/busy, non-régression messages ;
  - `test_nex_agent_chat_composer_attachments.py` +
    `nex_agent_chat_composer_attachments_check.mjs` (non-régression composeur
    après mutualisation) ;
  - `test_nex_agent_ui_chat_parity.py`, `test_nex_design_tokens.py`,
    `test_nex_agent_ui_chat.py` si classes/sélecteurs partagés touchés ;
  - `test_nex_agent_message_edit.py` (non-régression contrat backend T02).
- Docs/traces du ticket : `STATUS.md`, notes ticket, décisions PRD.

Hors périmètre : backend T02 (déjà livré), contrôleur partagé T01 (déjà livré),
Prompt/Code legacy, édition assistant, nettoyage assets, nouveaux formats.

## Plan d'attaque

- Contexte / faits observés : `userEditorElement` construit actuellement
  textarea + paperclip `createAttachmentAction` + Save/Cancel ; styles édit
  `.nxa-msg-edit-*` ; le harnais `nex_agent_chat_edit_check.mjs` injecte un
  `<style>` hôte simulé au lieu de charger `spaghui_app/web/style.css` ;
  l'API T02 accepte `attachments`.
- Étapes : brancher le contrôleur partagé dans `userEditorElement` et l'état
  d'édition ; adapter CSS/carte ; envoyer `attachments` dans `saveEdit` ;
  migrer les tests statiques/headless et charger le CSS hôte réel ; vérifier
  la géométrie et la non-régression composeur/messages.
- Vérification prévue (commandes ciblées) :
  - `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_chat_edit_ui.py'`
  - `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_message_edit.py'`
  - `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_chat_composer_attachments.py'`
  - `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_chat_parity.py'`
  - `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_design_tokens.py'`
  - `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_message_attachments.py'`
  - `node --check custom_packs/nex/web/nex_agent/ateliers/chat.js`
  - `node --check custom_packs/tests/nex_agent_chat_edit_check.mjs`
  - `.venv/bin/python scripts/check_status.py`

## Critères d'acceptation

- [x] PRD-045 validé par l'utilisateur le 2027-01-02.
- [x] Éditeur = même carte/contrôle que le composeur (badges au-dessus, bouton
      centré sur la rangée, `padding-left:40`, viewer partagé, quota, vision),
      avec hint/erreur/Save & regenerate/Cancel, largeur 75 %/rail et
      clavier/focus conservés.
- [x] `saveEdit` envoie la liste `attachments` éditée ; erreur sans mutation ;
      annulation restaure l'original ; paperclip lecture seule retiré de
      l'éditeur ; messages envoyés/composeur inchangés.
- [x] Check headless édition migré sur le CSS hôte réel, géométrie et
      fonctionnalités au vert ; tests ciblés au vert.
- [x] Notes ticket + `STATUS.md` à jour.
- [x] Commit atomique référencé `[PRD-045/TICKET-03]`.

## Notes / décisions

- Implémenté le 2027-01-02 : `userEditorElement` utilise le contrôleur partagé
  `createComposerAttachments` et la carte `.nxa-composer-card` (badges au-dessus,
  bouton `+` centré, `padding-left:40`, viewer partagé, quota/vision) ;
  `edit.attachments` initialisé depuis le message cible, ajout/suppression
  avant sauvegarde, `saveEdit` envoie `attachments` (payload
  `asset`/`store_key` + `label`) ; hint/erreur/`Save & regenerate`/`Cancel`,
  largeur 75 %/rail, clavier/focus et busy conservés ; paperclip lecture seule
  retiré ; `disposeEditing` ferme le viewer et nettoie le contrôleur ;
  `nex_agent_chat_edit_check.mjs` migré sur le CSS hôte réel
  (`spaghui_app/web/style.css`, suppression du `<style>` simulé) et étendu
  (carte/alignement, ajout mixte, quota 4, viewer image/document, vision off,
  payload, erreur avec pièces conservées, annulation, largeur étroite) ;
  tests ciblés au vert (`test_nex_agent_chat_edit_ui.py`,
  `test_nex_agent_message_edit.py`,
  `test_nex_agent_chat_composer_attachments.py`,
  `test_nex_agent_ui_chat_parity.py`, `test_nex_design_tokens.py`,
  `test_nex_message_attachments.py`, `test_nex_message_actions.py`,
  `test_nex_agent_ui_chat.py`), `node --check` OK, `check_status.py` OK.
