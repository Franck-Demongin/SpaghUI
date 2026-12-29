# TICKET-01 — CoT en accordéon partagé Prompt/Code

- PRD : `PRD-019-nex-agent-chat-compact`
- Statut : à faire
- Dépend de : —
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-019 soit
> validé et que ce ticket soit validé par l'utilisateur.

## Objectif

Remplacer les encadrés `Thinking` toujours ouverts par un accordéon une ligne
réutilisable dans Prompt et Code, pour l'historique et le live.

## Périmètre

- Nouveau helper partagé `custom_packs/nex/web/shared/thinking.js` (vanilla ES
  module) rendant un `<details class="nxa-thinking">` :
  - `<summary class="nxa-thinking-summary">▸ Thinking</summary>` sur une ligne
    (ellipsis, flèche ▸/▾ CSS comme les accordéons d'outils, `list-style:none`) ;
  - corps `.nxa-thinking-body` en texte brut (`textContent`, `white-space:
    pre-wrap`), hauteur bornée à ~10 lignes (168 px) puis scroll vertical ;
  - état ouvert/fermé mémorisé par clé stable (message/index historique, id de
    tour/segment live) dans un `Set` fourni par l'appelant, restauré lors des
    re-rendus ; accessible clavier via `<details>/<summary>`.
- Intégration Prompt (`web/nex_agent/index.js`) et Code
  (`web/nex_agent/ateliers/code.js`) :
  - historique : remplace `appendReasoning(div, message.reasoning)` par
    l'accordéon replié par défaut ;
  - live : remplace le bloc `.nxa-reason` toujours ouvert par le même accordéon,
    mis à jour pendant le stream en conservant l'état ouvert/fermé (si ouvert,
    le contenu continue de défiler ; pas de reconstruction perdant l'ouverture) ;
  - suppression/remplacement des styles `.nxa-reason` devenus inutiles sans
    casser les autres blocs (stats, footer).
- Données inchangées : `message.reasoning` / `turn.reasoning` restent en texte
  brut, persistés et envoyés tels quels ; pas de changement backend/session.
- Tests : test Node du helper avec faux DOM (replié par défaut, clic/toggle
  conserve l'état, texte échappé, hauteur/classes/attribut `open`) si
  extractible ; tests statiques UI Prompt/Code (`from ...thinking.js`,
  `nxa-thinking`, plus d'ancien `.nxa-reason` permanent) ; `node --check`.

Hors périmètre : Markdown dans le raisonnement, modification du backend, PRD-020
(auto-scroll), outils éphémères (T02).

## Plan d'attaque

- Faits : Prompt et Code ont chacun leur `appendReasoning` local ; styles
  `.nxa-msg .nxa-reason` actuels ; raisonnement disponible dans
  `message.reasoning` (historique) et `state.turn.reasoning` (live).
- Étapes :
  1. Créer `shared/thinking.js` avec rendu `<details>` + gestion d'état ouverte.
  2. Brancher Prompt puis Code (historique + live) ; supprimer les doublons
     `appendReasoning` et adapter la signature d'historique/live si nécessaire
     (le raisonnement doit continuer à rafraîchir le live).
  3. Ajouter les styles CSS `.nxa-thinking*` dans `ensureStyle()`.
  4. Écrire les tests Node/statiques et vérifier `node --check`.
- Vérification prévue : test Node du toggle/état ouvert/échappement ; tests
  statiques Prompt/Code ; non-régression des 203 tests existants.

## Critères d'acceptation

- [ ] PRD-019 et ce ticket validés par l'utilisateur (date).
- [ ] Un seul accordéon `Thinking` replié par défaut par réponse, lisible au
      clic, corps borné + scroll, dans Prompt et Code (historique + live).
- [ ] L'état ouvert/fermé est conservé pendant les mises à jour du stream.
- [ ] Le raisonnement reste persisté et affiché en texte brut, sans changement
      backend.
- [ ] Tests Node/statiques et `node --check` au vert ; commit
      `[PRD-019/TICKET-01]`.
