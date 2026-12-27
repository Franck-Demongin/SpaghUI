# TICKET-04 — Sélecteur et pièces jointes dans l'éditeur

- PRD : PRD-010-nex-agent-image-input
- Statut : validé
- Dépend de : TICKET-03
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter avant validation du PRD-010.

## Objectif (atomique)

L'éditeur permet d'ajouter 1–4 images via le sélecteur fichier navigateur/OS
(ou glisser-déposer), de les prévisualiser/retirer, de les envoyer avec un
message et de les retrouver dans l'historique rechargé, avec blocage explicite
si le modèle sélectionné n'a pas la vision.

## Périmètre

- `web/nex_agent/index.js` : sous le champ de saisie (colonne gauche de
  `.nxa-compose`), bouton « Ajouter une image » ouvrant
  `<input type="file" accept="image/*" multiple>` (dialogue navigateur/OS,
  **pas** `/api/assets/pick` Tkinter) + barre de vignettes et glisser-déposer ;
  bouton Envoyer/Arrêter conservé à droite ;
  upload `POST /api/assets` ; vignettes (`/api/assets/<id>/preview`), nom,
  retrait, limite 4, badge compteur ; envoi avec `attachments` dans `/chat` ;
  vider les pièces jointes après envoi ; affichage des vignettes dans les
  messages utilisateur (rechargement session inclus) ; sélection modèle →
  badge `vision: yes/no` ; si modèle sans vision : message d'erreur bloquant
  explicite, ajout d'image et envoi désactivés (les images existantes de
  l'historique restent affichées).
- Styles associés (`.nxa-attachments`, vignettes, `nxa-msg-attachments`) ;
  gestion erreurs upload/asset manquant.
- Tests/validations : JS check ; smoke headless (upload via `input[type=file]`,
  1–4, retrait, envoi avec images mockées, historique rechargé, erreur
  bloquante modèle non vision, pas de bouton Tkinter).

Hors périmètre : capture automatique de rendu, port nœud, refonte de la modale.

## Plan d'attaque

- Faits : `nex_loader` utilise `/api/assets` en octet-stream ; la modale a
  `state.inputValues`, `renderMessages`, `syncControls`, `refreshModal`.
- Étapes :
  1. Ajouter la barre de pièces jointes + upload/vignettes/retrait.
  2. Brancher `attachments` dans `sendMessage` et l'affichage historique.
  3. Ajouter le badge vision et le blocage modèle non vision.
  4. JS check + smoke headless.
- Vérification prévue : smoke headless contre serveur local/mocké.

## Critères d'acceptation

- [ ] PRD validé et tickets vérifiés (date).
- [ ] Sélecteur navigateur/OS + drag-drop, 1–4 images, vignettes/retrait,
      affichage historique ; aucun appel `/api/assets/pick`.
- [ ] Modèle sans vision : erreur bloquante, envoi/ajout désactivés.
- [ ] JS valide ; smoke headless OK ; non-régression chat/Valider/Copier/
      stats/sessions.

## Notes / décisions

Implémenté : bouton « + Ajouter une image » et barre de vignettes sous le textarea (colonne gauche), input fichier navigateur/OS PNG/JPEG/WebP + drag-drop, upload `/api/assets`, limite 4, retrait, vignettes dans les messages utilisateur, envoi `attachments`, badge vision + avertissement bloquant/envoi bloqué si modèle non vision ou historique avec images, JS check OK, test statique `test_nex_agent_ui_images.py`.
