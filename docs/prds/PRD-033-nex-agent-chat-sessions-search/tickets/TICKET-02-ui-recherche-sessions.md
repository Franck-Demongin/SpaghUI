# TICKET-02 — UI : barre de recherche et filtrage serveur des sessions

- PRD : `PRD-033-nex-agent-chat-sessions-search`
- Statut : à faire
- Dépend de : T01
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : PRD-033 validé le 2027-01-01 (mode autonome).

## Objectif (atomique)

Ajouter dans la section Sessions du Chat une barre de recherche fixe qui
filtre les sessions côté serveur avec debounce, effacement et états dédiés.

## Périmètre

- `chat.js` / `atelier-template.js` :
  - barre de recherche sous l'en-tête `Sessions` (fixe au-dessus de la liste
    scrollable, masquée sidebar repliée) : loupe, input `Search sessions…`
    (`aria-label`), bouton `×` `Clear search` masqué à vide, Échap efface/ferme ;
  - debounce ~200 ms, requête `/api/nex_agent/chat/sessions?q=…&limit=30&offset=0`,
    sequence guard (réponses obsolètes ignorées), `state.sessionsQuery`,
    restauration liste complète à l'effacement ;
  - états : chargement, `No matching sessions.` distinct de `No sessions yet.`,
    erreur existante (`Unable to load sessions: …`) ; brouillon PRD-031 et
    session active préservés (ne pas désélectionner la session active absente
    de la page filtrée) ;
  - compteur de résultats (peut être finalisé avec T03 si nécessaire) et
    nettoyage timer/requêtes au dispose.
- Tests statiques + headless Playwright : saisie+filtre serveur, debounce,
  clear, Échap, état sans résultat, réponse obsolète ignorée, session active/
  brouillon préservés, barre masquée sidebar repliée ; mocks existants mis à
  jour pour les URLs `/sessions?...`.
- `node --check`.

Hors périmètre : pagination/chargement incrémental (`Load more`/sentinel) et
compteur `Showing X of Y` complets (T03), backend (T01), modification des
lignes/menu PRD-031.

## Plan d'attaque

- Contexte / faits observés : `chat.js` `refreshSessions`/`renderSidebar`/
  `newSession`/`loadSession` PRD-031, section `sessions` du gabarit, tests
  headless sessions/draft/a11y/optimistic.
- Étapes : construire la barre de recherche et les handlers → adapter
  `refreshSessions` (query/seq/états) → préserver session active/brouillon →
  mettre à jour les mocks/tests headless.
- Vérification prévue : test headless qui échoue si la recherche ne passe pas
  par le serveur, si une réponse obsolète écrase la requête courante, si
  `No matching sessions.` manque, ou si la session active/brouillon est perdue.

## Critères d'acceptation

- [ ] PRD-033 validé par l'utilisateur avant exécution.
- [ ] Barre de recherche fixe sous l'en-tête (masquée repliée), debounce,
      clear/Échap, sequence guard, états sans résultat/erreur, session active
      et brouillon préservés.
- [ ] Tests headless/statiques ajoutés ou mis à jour ; gates au vert.
- [ ] Traces mises à jour ; commit atomique `[PRD-033/TICKET-02]`.

## Notes / décisions

- Anglais-first ; aucune recherche côté client sur une liste partielle.
