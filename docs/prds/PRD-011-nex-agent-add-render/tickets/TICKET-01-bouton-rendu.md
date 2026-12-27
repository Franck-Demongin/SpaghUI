# TICKET-01 — Bouton « Ajouter le rendu » et ajout comme pièce jointe

- PRD : PRD-011-nex-agent-add-render
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter avant validation du PRD-011.

## Objectif (atomique)

La modale `nexAgent` expose à côté de « + Ajouter une image » un bouton
« Ajouter le rendu » actif si un résultat image du dernier run du workflow actif
est présent, et l'ajoute aux pièces jointes via le flux existant.

## Périmètre

- `web/nex_agent/index.js` :
  - bouton `.nxa-add-render` adjacent à `.nxa-add-image` sous le textarea ;
  - détection du rendu courant depuis l'éditeur (onglet actif) :
    `activeTab.previews` (image `url` du graphe courant, priorité au nœud de
    `activeTab.viewer` s'il correspond, sinon dernière preview image) puis
    fallback `activeTab.viewer` si `viewer.image` et nœud du graphe courant ;
    aucun résultat d'un autre onglet ; comparaison/valeurs texte exclues ;
  - bouton désactivé avec titre explicite sans rendu / 4 images / modèle non
    vision / opération en cours ;
  - clic : fetch du blob/URL de preview, `POST /api/assets`, ajout à
    `state.attachments` (label `rendu.png` ou `rendu-<n>.png`), déduplication
    par asset avec feedback, `renderAttachments`/`syncControls` ; erreurs
    explicites ;
  - rafraîchissement de l'état actif pendant que la modale est ouverte (poll
    léger ou événement, nettoyé à la fermeture/cleanup) ;
  - aucune régression PRD-010 (upload/retrait/limite 4/vision/historique).
- Tests statiques/headless (bouton, activation/désactivation, ajout asset,
  déduplication, onglet sans rendu, erreur upload).

Hors périmètre : backend, capture `save_image`, sélection multiple de rendus,
docs/runtime (T02).

## Plan d'attaque

- Faits : `activeTab.previews` contient `{url, ...}` pour les previews ;
  `activeTab.viewer` contient l'image affichée ; `uploadFiles`/`/api/assets`
  existent depuis PRD-010 ; globals éditeur accessibles aux extensions web du
  pack (`nex_loader`).
- Étapes :
  1. Ajouter le bouton + helper de détection du rendu courant + refresh état.
  2. Brancher clic → fetch → upload asset → `state.attachments`.
  3. Tests statiques/headless et vérification JS.
- Vérification prévue : `node --check`, unittest statique, smoke headless.

## Critères d'acceptation

- [ ] PRD validé et tickets vérifiés (date).
- [ ] Bouton présent à côté de « Ajouter une image », désactivé sans rendu,
      actif après un run avec image de l'onglet actif.
- [ ] Clic : asset uploadé, vignette ajoutée, retrait possible, pas de doublon,
      limite 4/vision respectées ; erreurs explicites.
- [ ] Tests JS/headless verts ; aucun rendu d'un autre onglet.

## Notes / décisions

Implémenté dans `web/nex_agent/index.js` : bouton `.nxa-add-render` à côté de « Ajouter une image », détection `currentRender` (cacheId de l'onglet, `activeTab.previews` image du graphe, priorité au viewer, fallback viewer), polling 700 ms modale ouverte, upload `/api/assets` + ajout `state.attachments` (`rendu.png`/`rendu-<n>.png`, déduplication), titres/erreurs explicites, JS check OK, tests statiques complétés.
