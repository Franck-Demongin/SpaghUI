# TICKET-04 — Réponses JSON brutes en bloc de code

- PRD : `PRD-018-nex-agent-markdown`
- Statut : validé
- Dépend de : T02
- Dernière maj : 2026-12-29

## Objectif

Afficher les prompts JSON bruts (`ideogram46_json`, `fibo2_vgl`, ou contenu
`{...}`/`[...]`) comme bloc de code JSON préformaté, sans parsing Markdown
inline qui abîmerait indentation, `_`/`*` etc.

## Livré

- `renderCodeBlock`, `shouldRenderAsJson`, `renderAssistantMarkdown` dans
  `web/shared/markdown.js` ; fences ```json laissées au parseur Markdown.
- Prompt (historique + live) et Code utilisent `renderAssistantMarkdown` ;
  le message assistant stocke `prompt_profile` en session pour le re-rendu.
- Aucun changement de données : Copier/Utiliser/finalize travaillent toujours
  sur le contenu brut.
- Tests Node (JSON profil/textuel, partiel streaming, clés `_`/`*`, fences) +
  test backend `prompt_profile` ; 200/200 OK.

## Critères d'acceptation

- [x] JSON brut rendu en `pre/code.language-json` préservant le texte exact.
- [x] JSON fencé rendu en bloc de code sans backticks visibles.
- [x] `{`/`[` détectés hors fence ; aucun lien/em phase parasites.
- [x] Prompt/Code utilisent le helper ; tests/gates au vert.
- [x] Commit `[PRD-018/TICKET-04]`.
