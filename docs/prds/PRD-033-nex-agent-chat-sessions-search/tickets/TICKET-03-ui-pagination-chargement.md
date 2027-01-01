# TICKET-03 — UI : pagination, chargement incrémental et compteur

- PRD : `PRD-033-nex-agent-chat-sessions-search`
- Statut : validé
- Dépend de : T01, T02
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : PRD-033 validé le 2027-01-01 (mode autonome).

## Objectif (atomique)

Afficher les sessions par pages de 30 avec chargement incrémental (sentinelle
IntersectionObserver + bouton `Load more` de repli) et compteur `Showing X of Y`.

## Périmètre

- `chat.js` / `atelier-template.js` :
  - constantes page 30 ; état `sessionsTotal`, `sessionsHasMore`,
    `sessionsLoadingMore`, offset, séquence de requête ;
  - `loadMoreSessions()` : requête offset = nombre déjà chargé avec `q` actif,
    déduplication par id, concaténation, mise à jour total/has_more, préservation
    du scroll de la liste, gestion erreur/loading, désactivation pendant tour
    actif si nécessaire ;
  - rendu : bouton `Load more` (`Loading…`/disabled) + sentinelle
    `IntersectionObserver` (root = liste scrollable, marge ~60 px), compteur
    discret `Showing X of Y`, liste scrollable à hauteur bornée ; aucun
    doublon ; suppression ajuste `total` (session active supprimée → brouillon
    PRD-031) ; renommage/recherche cohérents ; nettoyage observer/timers au
    dispose ;
  - CSS associé dans le gabarit (recherche fixe, compteur, bouton, sentinelle,
    masquage sidebar repliée, pas de débordement).
- Tests headless Playwright : jeu de 50 sessions (plafond) → page 1 = 30,
  `Load more` charge les 20 restantes, sentinel/scroll, compteur, recherche
  paginée, `has_more` faux à la fin, aucun doublon, clic/renommage/suppression
  après pagination, suppression active → brouillon sans sélection de la
  première, sidebar ouverte/repliée sans débordement, non-régression
  sessions/draft/a11y/layout/optimistic.
- Tests statiques + `node --check`.

Hors périmètre : backend (T01), recherche initiale (T02), plafond 50 (T01),
Prompt/Code legacy, docs/runtime/IRL (T04).

## Plan d'attaque

- Contexte / faits observés : T01 `has_more`/`total`/`offset`, T02 search
  query/sequence guard, PRD-031 liste lignes/menu/suppression/brouillon.
- Étapes : état pagination + `refreshSessions` page 1 → `loadMoreSessions` +
  bouton/sentinel → compteur/CSS → tests headless 50 sessions.
- Vérification prévue : test headless qui échoue si la page 1 dépasse 30, si
  `Load more` duplique/perd des sessions, si le compteur est faux, ou si la
  suppression active resélectionne une autre session.

## Critères d'acceptation

- [x] PRD-033 validé par l'utilisateur avant exécution.
- [x] Pages de 30, `Load more` + sentinel, compteur `Showing X of Y`, scroll
      préservé, déduplication, suppression/brouillon et recherche cohérents.
- [x] Tests headless (50 sessions) et non-régression au vert.
- [x] Traces mises à jour ; commit atomique `[PRD-033/TICKET-03]`.

## Notes / décisions

- `IntersectionObserver` skippé proprement si indisponible ; bouton reste le
  fallback fonctionnel.

## Notes / décisions (exécution)

- État pagination : `sessionsTotal`, `sessionsHasMore`, `sessionsLoadingMore`,
  `sessionsRequestSeq` ; `refreshSessions` repart offset 0 et réinitialise
  `sessionsLoadingMore`.
- `loadMoreSessions()` : offset = nombre déjà chargé, `q` courant, séquence
  dédiée, déduplication par id, mise à jour total/has_more, restauration du
  `scrollTop` avant/après rendu, erreur → état erreur + statut ; `refreshSessions`
  au changement de recherche réinitialise la pagination.
- Rendu : compteur `.nxa-session-list-meta` `Showing X of Y` (total borné au
  chargé), bouton `.nxa-session-load-more` (`Load more`/`Loading…`, disabled)
  et sentinelle `.nxa-session-sentinel` observée via `IntersectionObserver`
  (root = liste scrollable, `rootMargin: 60px`) ; si l'observer est absent, le
  bouton reste le fallback ; déconnexion au dispose.
- Actions : renommage avec recherche active recharge la page filtrée ; suppression
  décrémente `sessionsTotal` (active supprimée → brouillon PRD-031, non-active
  conserve la session active) ; `Load more`/sentinel conservent la recherche.
- CSS : compteur, bouton, sentinelle dans le gabarit ; `node --check` OK.
- Tests : `test_nex_agent_ui_session_pagination.py` +
  `nex_agent_chat_pagination_check.mjs` (Playwright, 50 sessions : page 1=30,
  compteur, Load more + scroll préservé, clic session, renommage, suppression
  non-active/active→brouillon, recherche paginée 30→33 via sentinel, aucun
  doublon) + non-régression 17 tests OK.
