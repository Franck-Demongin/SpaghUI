# TICKET-05 — Persistance de l'atelier actif par nœud

- PRD : `PRD-026-nex-agent-session-ownership`
- Statut : validé
- Dépend de : T02
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : PRD-026 validé le 2026-12-30 (mode autonome).

## Objectif (atomique)

Restaurer l'atelier actif (Prompt/Code) à la réouverture de l'éditeur ou après rechargement de la page, par nœud.

## Périmètre

- `web/shared/session-state.js` : helpers `getActiveAtelier(nodeId)` /
  `setActiveAtelier(nodeId, atelier)` (clé workspace
  `spaghui.nex-agent.atelier.<nodeId>`, valeurs `prompt|code` seulement).
- `index.js` : initialisation `activeAtelier` depuis le stockage, sauvegarde à
  chaque `setAtelierTab` ; le modal s'ouvre sur le dernier atelier utilisé
  (onglet actif + panneau visible) et repeint la config de cet atelier.
- Tests helper JS + test UI statique + recette IRL navigateur
  (changement Code, Close/Open, rechargement page).

Hors périmètre : aucune autre donnée d'atelier/session, aucun changement backend.

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur (2026-12-30) avant exécution.
- [x] Fermer l'éditeur depuis Code puis le rouvrir réaffiche l'onglet et le
      panneau Code avec la config de sa session active.
- [x] Un rechargement de page/éditeur sur le même nœud restaure aussi Code.
- [x] Chaque nœud a son propre atelier actif persisté ; valeurs invalides
      normalisées sur `prompt`.
- [x] Gates au vert (`custom_packs/tests`, `node --check`) et recette IRL
      navigateur.
- [x] Traces mises à jour (`PRD.md`, `STATUS.md`, `CHANGELOG.md`, README).
- [x] Commit atomique `[PRD-026/TICKET-05]`.

## Notes / décisions

- Bug IRL remonté par l'utilisateur après T04 : `activeAtelier` n'était que
  dans `NODE_STATES` (perdu au reload) et le modal retombait sur Prompt.
- Livré : clé localStorage par nœud `spaghui.nex-agent.atelier.<nodeId>` ;
  `setAtelierTab` persiste, `getState` restaure. Recette headless : Code →
  Close/Open → Code ; rechargement page → Code ; nettoyage de la clé de test.
