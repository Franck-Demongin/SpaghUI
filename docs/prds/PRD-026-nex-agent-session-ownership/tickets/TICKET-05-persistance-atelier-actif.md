# TICKET-05 — Persistance de l'atelier actif par nœud

- PRD : `PRD-026-nex-agent-session-ownership`
- Statut : validé
- Dépend de : T02
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : PRD-026 validé le 2026-12-30 (mode autonome).

## Objectif (atomique)

Restaurer l'atelier actif (Prompt/Code) à la réouverture de l'éditeur ou après rechargement de la page, par nœud.

## Périmètre

- `nex_agent/__init__.py` : champ de nœud `active_atelier` (`select`
  `prompt|code`, défaut `prompt`) — état d'éditeur appartenant au nœud et
  persisté dans le workflow.
- `index.js` : `activeAtelier` initialisé depuis `context.getParams().active_atelier` ;
  `setAtelierTab` écrit `active_atelier` via `context.setParams` ; le modal
  s'ouvre sur le dernier atelier utilisé (onglet actif + panneau visible) et
  repeint la config de cet atelier.
- Aucun stockage navigateur pour l'atelier actif.
- Tests test UI statique + recette IRL navigateur (changement Code,
  Close/Open, rechargement workflow simulé avec params du nœud).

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
- Correction hiérarchique (retour utilisateur) : un stockage localStorage est
  hors chaîne de propriété du workflow ; `active_atelier` est un paramètre du
  nœud (donc du workflow), posé à chaque changement d'onglet et restauré à
  l'ouverture. Plusieurs nœuds `nex_agent` gardent donc chacun leur atelier actif
  dans le workflow, sans état navigateur partagé.
- Recette headless : changement Code → `params.active_atelier === "code"` ;
  Close/Open → Code ; réouverture avec params du nœud restaurés → Code.
