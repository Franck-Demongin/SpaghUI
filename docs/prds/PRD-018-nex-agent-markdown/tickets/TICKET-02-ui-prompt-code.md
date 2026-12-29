# TICKET-02 — Intégration UI Prompt et Code

- PRD : `PRD-018-nex-agent-markdown`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-018 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Afficher les réponses assistant en Markdown incrémental dans les ateliers
Prompt et Code, sans changer le contenu brut utilisé par Copier/Utiliser.

## Périmètre

- Importer `web/shared/markdown.js` dans `web/nex_agent/index.js` (Prompt) et
  `web/nex_agent/ateliers/code.js` (Code).
- Rendu Markdown des messages assistant persistés (`final=true`) et du message
  live en streaming (`final=false`), puis `final=true` à la fin du tour ; mise
  à jour ciblée du message live sans reconstruire toute la liste à chaque poll.
- Messages utilisateur, raisonnement/`Thinking`, cartes d'outils, pièces
  jointes et stats conservés ; **Copier** et **Utiliser** continuent sur le
  Markdown brut ; validation/finalisation des prompts inchangée.
- CSS sombre dédié (titres, listes, citations, hr, blocs de code scrollables,
  code inline, tableaux scrollables, liens) limité aux conteneurs Markdown de
  la modale ; scroll de la conversation préservé.
- Tests statiques UI + non-régression des tests existants ; `node --check`.

Hors périmètre : parseur (T01), rendu Markdown du raisonnement ou des messages
utilisateur, autres ateliers, cœur.

## Plan d'attaque

- Étapes :
  1. Ajouter les conteneurs/styles Markdown et brancher le helper partagé sur
     les messages assistant Prompt/Code.
  2. Gérer le live streaming (buffer/final) et le rechargement des sessions.
  3. Vérifier Copier/Utiliser/validation et la non-régression UI.
- Vérification prévue : tests statiques (imports, pas de régression), check
  `node --check`, inspection IRL T03.

## Critères d'acceptation

- [x] PRD-018 validé par l'utilisateur (2026-12-29) avant exécution.
- [x] Prompt et Code affichent les réponses assistant en Markdown valide/sûr,
      en live et à la relecture.
- [x] Copier/Utiliser gardent le Markdown brut ; aucun comportement existant
      cassé (Prompt profiles, tool cards, approbations, stats).
- [x] CSS/structure UI propres ; tests/`node --check` au vert ; commit
      `[PRD-018/TICKET-02]`.

## Notes / décisions

- Décision PRD : seules les réponses assistant sont rendues ; Copier/Utiliser
  bruts.
- Décision PRD : `final=false` pendant le stream, `final=true` à la fin.

- Implémentation : import `web/shared/markdown.js` et rendu `.nxa-md` dans Prompt et Code (historique + live, `final=false` pendant le stream), CSS Markdown sombre, mémoïsation historique/live pour ne pas reconstruire toute la liste, Copier/Utiliser bruts inchangés.
