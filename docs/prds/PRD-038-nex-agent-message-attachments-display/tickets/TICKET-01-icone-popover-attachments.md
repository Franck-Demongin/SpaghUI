# TICKET-01 — Icône, badge, popover des pièces jointes et suppression inline

- PRD : `PRD-038-nex-agent-message-attachments-display`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-038 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Ajouter l'icône/badge « pièces jointes » et sa popover de liste dans la barre
d'actions des messages Chat, et supprimer l'affichage inline des pièces jointes
dans les messages.

## Périmètre

- Icône : `custom_packs/nex/web/assets/icons/paperclip.svg` + `.nxi-paperclip`
  dans `icons.css` + `examples/icons.html` (catalogue/conventions PRD-036).
- Module partagé `custom_packs/nex/web/nex_agent/shared/message-attachments.js` :
  construction du bouton icône `paperclip` + badge circulaire compteur, popover
  portail fixed ancrée au bouton (liste images via `/api/assets/<asset>/preview`,
  documents avec placeholder rectangle blanc + label/métadonnées), fermeture
  clic extérieur/Échap, une seule popover, nettoyage listeners.
- `custom_packs/nex/web/nex_agent/shared/message-actions.js` : option additive
  `attachments` créant le bouton à gauche de `Copy`/`Edit`, badge/count,
  `aria-expanded`/tooltip, intégration popover ; styles discrets cohérents
  (hover couleur seule, sans fond/bordure).
- `custom_packs/nex/web/nex_agent/ateliers/chat.js` : passer les pièces jointes
  des messages (historique user/assistant, pending user, éditeur inline) à la
  barre d'actions ; supprimer l'appel/apparition des vignettes inline
  `.nxa-msg-attachments` dans les messages Chat ; conserver `renderAttachments`
  du composer et les pièces jointes en lecture seule lors de l'édition.
- Tests statiques/headless : asset/icône, ordre bouton attachments→copy→edit,
  badge/count, présence uniquement si pièces jointes, ouverture/fermeture
  popover, contenu images/documents (rectangle blanc), absence de vignettes
  inline dans les messages, popover non rognée, non-régression copie/édition.

Hors périmètre : zoom/visionneuse d'image (T02), docs/runtime/gates (T03),
backend/stockage, chips composer, Prompt/Code legacy.

## Plan d'attaque

- Contexte / faits observés : `messageAttachments()` dans `chat.js` rend
  actuellement `.nxa-msg-attachments` dans les bulles user/assistant et
  l'éditeur ; `createMessageActions()` gère déjà les boutons icône/tooltips et
  l'injection CSS ; le scroller `.nxa-msgs` a `overflow:auto` donc une popover
  interne serait rognée → portail `document.body` en `position:fixed`.
- Étapes :
  1. Ajouter l'asset `paperclip.svg` (+ CSS/catalogue) et le helper/bouton badge.
  2. Implémenter le popover liste (images `preview`, documents placeholder
     blanc, labels) avec ancrage/clamp viewport et fermeture outside/Échap.
  3. Étendre `createMessageActions` (`attachments`) et câbler Chat
     (user/assistant/pending/éditeur), supprimer les rendus inline dans les
     messages.
  4. Ajouter les tests statiques/headless et vérifier non-régression.
- Vérification prévue : tests ciblés + `custom_packs/tests`, `node --check`,
  harnais headless Playwright (mocks images/assets, clics, géométrie).

## Critères d'acceptation

- [x] PRD-038 validé par l'utilisateur (2027-01-02) avant exécution.
- [ ] Icône `paperclip` asset pack + badge compteur circulaire coloré ; bouton
      à gauche de `Copy`/`Edit`, seulement si pièces jointes.
- [ ] Popover liste images (vignette `preview`) et documents (rectangle blanc +
      label), portail non rogné, fermeture clic extérieur/Échap.
- [ ] Plus de vignettes/chips de pièces jointes inline dans les messages Chat ;
      composer et pièces jointes à l'édition inchangés fonctionnellement.
- [ ] Tests ajoutés/mis à jour + gates ciblées/full au vert ; commit atomique
      `[PRD-038/TICKET-01]`.

## Notes / décisions

- Asset `paperclip.svg` + CSS/catalogue, module partagé `message-attachments.js` (bouton/badge, popover portail, liste images/documents, fallback), extension `message-actions.js` (`attachments`), câblage Chat/éditeur et suppression des vignettes inline, tests headless/statiques ; commit `762abec`.
