# TICKET-02 — Actions premier/précédent/suivant/dernier et intégration auto-scroll

- PRD : `PRD-034-nex-agent-chat-message-navigation`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : PRD-034 validé avant exécution.

## Objectif (atomique)

Câbler le rail dans l'atelier Chat : navigation réelle entre messages et
articulation avec le sticky auto-scroll et le streaming, en conservant PRD-020.

## Périmètre

- `ateliers/chat.js` : instancier/mettre à jour `message-nav` après
  `renderMessages`, ajout du live/streaming, changement de session,
  redimensionnement ; actions :
  - `first`/`prev`/`next` : `template.scroll.setSticky(false)` puis scroll ancre
    (haut + marge ~8px) ; bornes désactivées en premier/dernier ;
  - `last` : `template.scroll.scrollToBottom({ stick: true })` (même chemin que
    `.nxa-jump-bottom`) ;
  - conserver `.nxa-jump-bottom` et `autoscroll.js` inchangés ; le scroll
    programmatique ne doit pas être pris pour un scroll utilisateur.
- États du rail : désactivation `first/prev` au premier message, `next/last` au
  dernier ; masquage/désactivation si un seul message ou pas de débordement ;
  mise à jour pendant le stream (le message live devient dernière ancre ;
  sticky suit si actif, lecture figée si pause).
- Tests headless : conversation multi-messages (user+assistant), navigation
  premier/précédent/suivant/dernier, pause sticky en nav, dernier → reprise
  sticky + suivi du stream, scroll manuel bas → reprise sticky, changement
  session, un seul message, non-régression badge horizontal/autoscroll PRD-020.

Hors périmètre : structure/CSS initiale (T01), accessibilité/responsive/tests
globaux (T03), docs/runtime/IRL (T04).

## Critères d'acceptation

- [ ] PRD-034 validé par l'utilisateur avant exécution.
- [x] 4 actions fonctionnelles sur ancres réelles ; sticky pause/reprise
      conforme ; badge/autoscroll PRD-020 non régressés ; tests headless OK ;
      commit atomique `[PRD-034/TICKET-02]`.

## Notes / décisions (exécution)

- Câblage Chat + tests headless actions/sticky/streaming/géométrie ; commit `14e4e00`.
