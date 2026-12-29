# TICKET-01 — Parseur Markdown incrémental partagé

- PRD : `PRD-018-nex-agent-markdown`
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-018 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Créer le module ES pack-local `web/shared/markdown.js` : parseur incrémental
avec buffer et rendu DOM sûr d'un sous-ensemble Markdown documenté.

## Périmètre

- Module `custom_packs/nex/web/shared/markdown.js` sans dépendance ni build,
  exportant une API testable (tokens/AST + rendu DOM `renderMarkdown(container,
  text, {final})`) et un parseur ligne/délimiteur avec buffer de constructions
  incomplètes.
- Blocs : titres `#`–`######`, paragraphes/retours, listes ul/ol (imbrication
  simple), citations `>`, hr `---`/`***`, fences ```/~~~ avec langage optionnel,
  tableaux GFM simples.
- Inline : code `` ` ``, gras `**`/`__`, italique `*`/`_`, barré `~~`, liens
  `[texte](url)`, autolinks, échappements.
- Sécurité : HTML brut littéral, DOM API `textContent`, liens limités à
  `http`/`https`/`mailto`, `rel="noopener noreferrer"`, classes/attributs
  whitelistés, aucun `innerHTML` de texte modèle.
- Streaming : `final=false` garde les constructions ouvertes en texte échappé ;
  `final=true` flush en texte littéral ; robustesse aux chunks coupés
  (délimiteur inline, fence, ligne, lien, tableau).
- Tests Node dédiés (cas complets, partiels/streaming, CRLF, imbrication,
  injection `<script>`, liens `javascript:`/`data:`, fences non fermées).

Hors périmètre : intégration UI (T02), coloration syntaxique, HTML brut,
images, math, changement du cœur ou de `node-notes.js`.

## Plan d'attaque

- Contexte / faits observés : pas de lib Markdown JS dans le core ;
  `node-notes.js` minimal non incrémental ; `markdown-it-py` Python inutilisé
  côté UI ; réponses assistant affichées en `textContent` pre-wrap.
- Étapes :
  1. Définir les tokens/AST et le parseur de blocs avec buffer de ligne/fence.
  2. Ajouter le parseur inline avec buffer de délimiteurs et validation des
     liens.
  3. Implémenter le rendu DOM sûr dans le conteneur fourni.
  4. Écrire les tests Node (complétude, streaming, sécurité) et brancher
     `node --check`.
- Vérification prévue : tests Node couvrant chaque syntaxe + cas partiels et
  XSS ; aucun test existant cassé.

## Critères d'acceptation

- [x] PRD-018 validé par l'utilisateur (2026-12-29) avant exécution.
- [x] Module partagé vanilla testable, sans dépendance ni `innerHTML` de modèle.
- [x] Constructions incomplètes jamais rendues comme HTML cassé ; flush final
  correct.
- [x] Tests Node + `node --check` au vert ; commit `[PRD-018/TICKET-01]`.

## Notes / décisions

- Décision PRD : parseur pack-local, pas de lib externe.
- Décision PRD : DOM API + schémas de liens limités.

- Implémentation : `web/shared/markdown.js` (parseMarkdown/parseInline/renderMarkdown/isSafeLink), tests Node `nex_agent_markdown.test.mjs` + wrapper Python.
