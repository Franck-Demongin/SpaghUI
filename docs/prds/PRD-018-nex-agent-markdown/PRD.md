# PRD-018 — `nexAgent` : rendu Markdown incrémental des réponses

- Référence : PRD-018
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : en cours — implémentation livrée, validation IRL en attente
- Date d'ouverture : 2026-12-29
- Validé par l'utilisateur le : 2026-12-29
- Branche : aucune PR — implémentation locale directe sur `main` (précédent pack
  `nex`)
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-018/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2026-12-29. Les
> tickets restent `à faire` jusqu'à leur exécution.

## 1. Contexte et objectif

Les LLMs répondent souvent en Markdown (`# titres`, listes, blocs de code,
`**gras**`, tableaux, liens…). Dans les ateliers Prompt et Code de `nexAgent`,
les réponses assistant sont actuellement injectées en texte brut
(`textContent` + `white-space: pre-wrap`) : le balisage Markdown s'affiche tel
quel et nuit à la lecture, surtout pendant les tours d'outils longs (Code) où
les réponses contiennent listes, diagnostics et blocs de code.

Objectif : afficher les réponses de l'agent en **HTML valide et sûr**, avec un
**rendu incrémental pendant le streaming** : un buffer conserve les constructions
Markdown incomplètes (balise ouverte, ligne en cours, fence de code non fermée)
et ne les formate qu'une fois complètes (fermeture ou fin de ligne), afin
d'éviter le HTML cassé et le clignotement.

Faits observés :

- `custom_packs/nex/web/nex_agent/index.js` (Prompt) et
  `custom_packs/nex/web/nex_agent/ateliers/code.js` affichent les messages
  assistant via `document.createTextNode(message.content)` dans `.nxa-msg` avec
  `white-space: pre-wrap` ; aucun parsing Markdown.
- Le cœur possède seulement `spaghui_app/web/node-notes.js` :
  `renderNotePreview(panel, node, text)` pour le nœud `Note` (case « Markdown
  preview ») — parseur minimal non exporté comme module ES, non incrémental,
  sous-ensemble limité (titres `#`→`h3`, `##`→`h4`, listes simples,
  `**gras**`, `` `code` ``), rendu DOM direct, sans liens/tableaux/blocs de
  code/échappement complet. Il n'est pas réutilisable tel quel par le pack.
- Aucune bibliothèque JS Markdown n'est présente dans
  `spaghui_app/web/` (pas de vendor, pas de build Node). `marked`,
  `markdown-it`, `DOMPurify` ne sont pas embarqués.
- `markdown-it-py==4.3.0` figure dans `pyproject.toml` / `requirements.txt`
  (dépendance Python côté serveur, présente pour l'environnement) mais n'est
  **pas utilisée** dans le code SpaghUI et ne résout pas le rendu incrémental
  navigateur.
- Les réponses sont disponibles de façon cumulée dans l'état du tour
  (`turn.content`) et rendues à chaque poll (~120–220 ms) ; les messages
  persistés sont rechargés dans les mêmes zones, et les boutons **Copier** /
  **Utiliser** doivent continuer à travailler sur le **Markdown brut**.

## 2. Périmètre

### Inclus

1. **Module Markdown pack-local partagé** (T01) :
   - nouveau module ES vanilla `custom_packs/nex/web/shared/markdown.js`
     (importable par Prompt et Code via `/nodes/nex_agent/web/shared/...`),
     sans dépendance externe, sans build ;
   - parseur incrémental avec buffer de constructions incomplètes + rendu DOM
     sûr (`document.createElement` / `textContent`, jamais `innerHTML` de
     contenu modèle) ;
   - sous-ensemble v1 : titres `#`–`######`, paragraphes et retours à la ligne,
     listes à puces/numérotées (y compris imbrication simple), citations `>`,
     séparateurs `---`/`***`, blocs de code ``` / ~~~ (langage optionnel),
     code inline, gras `**`/`__`, italique `*`/`_`, barré `~~`, liens
     `[texte](url)` et autolinks, tableaux GFM simples, échappements ;
   - **HTML brut traité comme texte littéral** (pas de passthrough HTML) ;
   - liens limités aux schémas sûrs (`http`, `https`, `mailto`) et ouverts avec
     `rel="noopener noreferrer"` ;
   - `final=true` force le flush des constructions restantes en texte littéral
     à la fin du tour ;
   - API pure testable (AST/tokens + rendu DOM) et tests Node dédiés.
2. **Intégration UI Prompt + Code** (T02) :
   - réponses assistant (historique persisté et message live en streaming)
     rendues en Markdown dans les deux ateliers ; `final=false` pendant le
     stream, `final=true` à la fin du tour / rechargement ;
   - messages utilisateur et raisonnement (`Thinking`) restent en texte brut ;
   - mise à jour du rendu live sans reconstruire toute la liste des messages
     à chaque chunk ; scroll conservé ;
   - styles sombres cohérents (titres, listes, blocs de code scrollables,
     code inline, tableaux, citations, liens) ;
   - **Copier** et **Utiliser** conservent le contenu Markdown brut ; la
     validation/finalisation des prompts n'est pas affectée ;
   - buffer : une balise/ligne incomplète reste affichée en texte échappé
     jusqu'à fermeture (fin de balise ou saut de ligne), jamais de balise HTML
     ouvrante non fermée.
3. **Documentation, tests et validation IRL** (T03) :
   - README `nex_agent` (Markdown supporté, limites, streaming/sécurité),
     `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md` ;
   - tests Node du parseur + checks statiques UI + `node --check` + non-régression
     des tests existants ;
   - recopie runtime `data/custom_nodes/nex/` et recette IRL (Prompt et Code,
     stream avec code fence/liste/tableau, copie/utilisation brute, XSS).

### Exclus (hors périmètre v1)

- Ajout ou vendoring d'une bibliothèque Markdown/JS (marked, markdown-it,
  DOMPurify…) ou dépendance Python ; pas de build Node.
- Modification du cœur SpaghUI (`spaghui_app/web/node-notes.js`, `style.css`)
  ou unification avec le rendu du nœud `Note` (pourra être réévaluée plus tard).
- HTML brut, images/embeds, math/LaTeX, footnotes, diagrammes Mermaid,
  coloration syntaxique, task lists interactives, rendu Markdown dans les
  messages utilisateur ou le raisonnement.
- Rendu Markdown côté serveur / nouvelle route API ; changement du protocole de
  streaming/polling ou des prompts.

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/` (module web partagé, tests, docs) ; aucune
  nouvelle dépendance, JS vanilla ES modules, offline.
- Sécurité : le contenu LLM est non fiable ; jamais d'injection HTML/JS, pas de
  `javascript:`/`data:`/`file:` dans les liens, pas d'images/iframes/scripts,
  pas d'attributs d'événements ; DOM construit avec `textContent` et attributs
  whitelistés.
- Performance : parsing d'un message de plusieurs Ko à chaque mise à jour live
  sans bloquer l'UI ; buffer incrémental par ligne/délimiteur ; pas de
  reconstruction complète de la liste des messages à chaque chunk.
- Compatibilité : comportement Prompt/Code existant conservé (Copier/Utiliser,
  stats, attachments, tool cards, approbations, sessions, prompt profiles).
- Tests sans GPU/réseau : tests Node du parseur (cas partiels/streaming,
  sécurité, tableaux/code/liens), tests statiques UI, `node --check` ;
  gates `custom_packs/tests` (198+), `spaghui_app/tests`, `check_install.py`.
- Hook pré-commit brain actif ; ne pas reformater massivement.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Vendre `marked`/`markdown-it` + `DOMPurify` | écarté v1 | dépendance externe, poids, licence/maintenance, inutile pour le sous-ensemble visé |
| Réutiliser/extraire `node-notes.js` du cœur | écarté v1 | parseur non incrémental et trop limité, toucherait le cœur ; à reconsidérer si le besoin devient commun |
| Rendu Markdown côté serveur via `markdown-it-py` | écarté v1 | latence/aller-retour par chunk, sanitisation à assurer, pas de bénéfice vs parseur local |
| Coloration syntaxique des blocs de code | reporté | nécessiterait un highlighter JS ou Pygments côté client |
| Math/LaTeX, Mermaid, images, HTML brut | reporté | hors besoin et surface de sécurité trop large |
| Markdown dans le raisonnement `Thinking` | reporté | v1 le garde en texte brut replié |

## 5. Décisions et points ouverts

| # | Sujet | Statut (tranché/ouvert) | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Dépendance | tranché (cadrage) | Aucune : parseur Markdown vanilla pack-local, pas de lib JS/Python supplémentaire. | 2026-12-29 |
| 2 | Emplacement | tranché (cadrage) | Module partagé `custom_packs/nex/web/shared/markdown.js` utilisé par Prompt et Code. | 2026-12-29 |
| 3 | Sécurité | tranché (cadrage) | DOM API uniquement (`textContent`), HTML brut échappé, liens `http`/`https`/`mailto`, pas d'images/scripts. | 2026-12-29 |
| 4 | Streaming | tranché (cadrage) | Parseur incrémental avec buffer : constructions incomplètes en texte échappé, flush final en texte littéral ; `final=true` en fin de tour. | 2026-12-29 |
| 5 | Périmètre syntaxe v1 | tranché (cadrage) | Titres, paragraphes, listes, citations, hr, fences ```/~~~, inline code, gras/italique/barré, liens/autolinks, tableaux GFM simples ; pas de HTML/images/math. | 2026-12-29 |
| 6 | Contenu brut | tranché (cadrage) | Copier/Utiliser et finalisation gardent le Markdown brut ; seules les réponses assistant sont rendues. | 2026-12-29 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Parseur Markdown incrémental partagé](tickets/TICKET-01-parseur-markdown.md) | — | validé |
| T02 | [Intégration UI Prompt et Code](tickets/TICKET-02-ui-prompt-code.md) | T01 | validé |
| T03 | [Docs, tests, runtime et validation IRL](tickets/TICKET-03-docs-tests-irl.md) | T02 | validé (gates ; IRL en attente) |
| T04 | [Réponses JSON brutes en bloc de code](tickets/TICKET-04-json-brut.md) | T02 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2026-12-29).
- [x] Tickets T01–T03 exécutés (gates au vert, commits référencés).
- [x] Critères observés hors IRL : parseur Node (streaming/sécurité/render),
      intégration Prompt/Code, Copier/Utiliser bruts, tests/gates au vert.
- [x] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`,
      `docs/prds/README.md`, README pack).
- [x] Runtime recopié dans `data/custom_nodes/nex/`.
- [ ] Validation IRL utilisateur (Prompt + Code, stream, XSS, copie brute)
      avant clôture.

## 7. Validation et clôture

- **Livré** : parseur/renderer Markdown incrémental `web/shared/markdown.js`,
  intégration Prompt/Code (historique + live), CSS sombre, sécurité DOM/liens,
  tests Node + UI, docs. Commits `f550015`, `ffa4891`, `[PRD-018/TICKET-03]`.
- **Tests** : `custom_packs/tests` 200/200 OK ; `spaghui_app/tests` 179/179 OK ;
  `node --check` OK ; `check_install.py --mode cuda --require-cuda` OK.
- **Réserves** : validation IRL utilisateur en attente (non exécutée en mode
  autonome) ; pas de coloration syntaxique/math/HTML brut (hors v1).
