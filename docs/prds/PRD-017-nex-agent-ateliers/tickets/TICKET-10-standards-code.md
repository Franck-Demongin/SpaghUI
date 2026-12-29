# TICKET-10 — Mode d'emploi des standards de code SpaghUI

- PRD : `PRD-017-nex-agent-ateliers`
- Statut : validé
- Dépend de : T07
- Dernière maj : 2026-12-29

## Objectif

Fournir à l'agent Code un mode d'emploi général de codage SpaghUI et l'obliger à
le lire avant toute opération de code.

## Livré

- Guide `guides/standards.md` (anglais) : réutilisation des helpers/constantes
  du core, validation fail-fast, gestion d'erreurs étroite, garde-fous pixels
  avant allocation, conventions images (`Image.Resampling`), UI accessible et
  nettoyée, pas de fichiers morts, checklist pré-code obligatoire.
- Sujet `read_guide("standards")` ajouté au registre ; constitution Code rend
  sa lecture **obligatoire avant toute création/édition de code**.
- README mis à jour ; tests du guide étendus ; 203/203 OK.

## Critères d'acceptation

- [x] `read_guide("standards")` disponible et documenté.
- [x] Prompt Code impose la lecture du guide avant de coder.
- [x] Tests/gates au vert ; commit `[PRD-017/TICKET-10]`.
