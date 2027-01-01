# PRD-033 — `nexAgent` Chat : recherche et pagination des sessions

- Référence : PRD-033
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé — validé IRL le 2027-01-01
- Date d'ouverture : 2027-01-01
- Validé par l'utilisateur le : 2027-01-01
- Branche : aucune PR — implémentation locale directe sur `main` avec validation autonomie
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-033/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé le 2027-01-01 après validation explicite des
> propositions par l'utilisateur (recherche titre/provider/modèle/aperçu,
> pagination/chargement incrémental, plafond `MAX_SESSIONS = 50` conservé) et
> consigne « passer aux tickets en mode autonome » ; exécution T01→T04, un
> commit par ticket, gates au vert par ticket, arrêt au dernier ticket et
> remise de la main pour validation IRL.

## 1. Contexte et objectif

La section `Sessions` du Chat (PRD-031) affiche toute la liste chargée d'un
coup, sans filtre. Le backend plafonne et prune à **50 sessions par atelier**
(`MAX_SESSIONS = 50` dans `sessions.py`, décision utilisateur maintenue), mais
la liste doit rester lisible et rapide même quand elle atteint ce plafond, et
l'utilisateur doit pouvoir retrouver une session par son titre, son
provider/modèle ou son aperçu.

Objectif vérifiable : recherche **côté serveur** (debounce UI, état sans
résultat, compteur) et **pagination/chargement incrémental** de la liste
sessions (page 30, `Load more` + sentinelle IntersectionObserver) sans casser
Prompt/Code legacy, le brouillon PRD-031 ni le plafond 50. Le backend expose un
index en mémoire des résumés de sessions (invalidé par mtime/taille et
save/delete/prune) pour éviter de parser tous les JSON à chaque requête.

## 2. Périmètre

### Inclus

1. **Backend : recherche, pagination et cache de résumés (T01)**
   - `SessionStore.list_page(atelier, query="", limit=None, offset=0)` :
     filtre les résumés (`title`, `provider`, `model`, `preview`) avec
     normalisation casse/accents et termes multiples (AND), tri
     `updated_at` desc, plafond `limit <= MAX_SESSIONS` (50), `offset >= 0` ;
     réponse `{sessions, total, has_more, limit, offset, query}` ; `list()`
     inchangé pour les appelants existants (Prompt/Code, tests).
   - Cache de résumés en mémoire (`SessionStore`) : clé = chemin, valeur =
     `(mtime_ns, size, summary)` ; relecture JSON seulement si le fichier a
     changé ; invalidation explicite sur `save`/`delete`/`prune` ; champs du
     résumé limités à `id`, `atelier`, `title`, `provider`, `model`,
     `prompt_profile`, `updated_at`, `message_count`, `preview`.
   - Runtime `list_sessions_page(...)` + route scopée
     `GET /api/nex_agent/<atelier>/sessions?q=&limit=&offset=` : params
     optionnels validés (entiers, bornes), réponse additive (champ `sessions`
     conservé, `total`, `has_more`, `limit`, `offset`, `query`) ; sans params,
     comportement legacy (toutes les sessions ≤50) ; refus 400 sur
     limit/offset invalides.
   - Tests offline : recherche titre/provider/modèle/aperçu, casse/accents,
     plusieurs termes, isolation atelier, pagination/total/has_more, bornes et
     erreurs, plafond 50 conservé, cache désactivé/invalidé après save/rename/
     delete/prune.
2. **UI : recherche dans la section Sessions (T02)**
   - Barre de recherche fixe sous l'en-tête `Sessions` (non scrollable,
     masquée quand la sidebar est repliée), icône loupe, input `Search
     sessions…`, `aria-label`, bouton d'effacement `×` (`Clear search`),
     touche Échap pour effacer/fermer.
   - Debounce ~200 ms, requête serveur `/api/nex_agent/chat/sessions?q=…&limit=30&offset=0`,
     **sequence guard** pour ignorer les réponses obsolètes, état
     `No matching sessions.` (distinct de `No sessions yet.`), conservation du
     brouillon PRD-031 et de la session active (pas de désélection si absente
     d'une page filtrée), effacement = retour liste complète.
   - Tests statiques + headless Playwright (debounce/filtre, clear, Échap, état
     sans résultat, réponse obsolète ignorée, brouillon/session active
     préservés, barre masquée sidebar repliée).
3. **UI : pagination, chargement incrémental et compteur (T03)**
   - Page de **30 sessions** ; état `sessionsTotal`, `sessionsHasMore`,
     `sessionsLoadingMore` ; bouton `Load more` / `Loading…` de repli **et**
     sentinelle `IntersectionObserver` (root = liste scrollable, chargement des
     pages suivantes avec `offset=len(loaded)`, déduplication par id,
     préservation du scroll et de la recherche active).
   - Compteur discret `Showing X of Y` (ou équivalent anglais), liste
     scrollable à hauteur bornée, lignes deux lignes + séparateur + menu `⋮`
     conservés, actions désactivées pendant un tour actif, suppression d'une
     session ajuste `total` (session active supprimée → brouillon vierge),
     renommage/recherche conservent la cohérence des ids/pages.
   - Tests headless (50 sessions de test : page 1 = 30, `Load more`/sentinel
     charge 20 restantes, compteur, scroll préservé, recherche paginée, plus de
     `has_more`, aucune session dupliquée, clic ligne/renommage/suppression
     après pagination, sidebar ouverte/repliée sans débordement).
4. **Documentation, runtime et validation (T04)**
   - README pack/`nex_agent`, `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`,
     PRD/tickets ; runtime recopié (`custom_packs/nex` → `data/custom_nodes/nex`,
     diff vide hors `__pycache__`) ; gates complètes ; recette hors navigateur
     consignée ; validation IRL utilisateur (redémarrage SpaghUI) remise.

### Exclus (hors périmètre)

- Élévation/suppression du plafond `MAX_SESSIONS = 50` (conservé par décision
  utilisateur) ; archivage/export ; recherche plein texte dans le contenu des
  messages au-delà de l'aperçu ; regroupement par date, tags, favoris,
  glisser-déposer ; modification Prompt/Code legacy ; cœur SpaghUI ; push/PR.

## 3. Contraintes techniques

- Backend stdlib uniquement ; aucun nouveau fichier persistant (cache mémoire
  uniquement) ; plafond 50 par atelier conservé (`_prune`/`MAX_SESSIONS`) ;
  réponse liste additive et rétrocompatible avec Prompt/Code legacy et les
  tests existants.
- Frontend `custom_packs/nex/web/nex_agent/ateliers/chat.js` +
  `atelier-template.js` + tests ; JS vanilla sans build ; DOM/textContent
  (jamais `innerHTML` de contenu session) ; anglais-first ; pas de régression
  PRD-031 (brouillon, titres, menu `⋮` carré, modales, a11y, sidebar).
- Requêtes de recherche/pagination : debounce, sequence guard, gestion
  erreur/chargement, nettoyage timers/observer au `dispose`.
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda`, lint brain ; tests headless
  Playwright skippables si absent.

## 4. Décisions et points ouverts

| # | Sujet | Statut (tranché/ouvert) | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Plafond sessions | tranché (utilisateur) | Conserver `MAX_SESSIONS = 50` par atelier (prune inchangé). | 2027-01-01 |
| 2 | Recherche | tranché (utilisateur) | Côté serveur, champs titre/provider/modèle/aperçu, insensible casse/accents, termes multiples AND ; UI debounce + clear + état sans résultat. | 2027-01-01 |
| 3 | Pagination / affichage | tranché (utilisateur) | Pages de 30, chargement incrémental (`IntersectionObserver` + `Load more` de repli), compteur `Showing X of Y`, liste scrollable à hauteur bornée, lignes/actions PRD-031 conservées. | 2027-01-01 |
| 4 | Cache résumés | tranché (proposition validée) | Cache mémoire par fichier `(mtime_ns, size, summary)` invalidé sur save/delete/prune ; aucun format disque nouveau ni fallback spécifique. | 2027-01-01 |
| 5 | Validation / mode | tranché (utilisateur) | Propositions validées le 2027-01-01 ; PRD validé et exécution en **mode autonome** T01→T04. | 2027-01-01 |
| 6 | Amendement UI post-livraison : superposition loupe/texte | tranché (utilisateur) | Icône loupe et bouton `×` en surimpression dans le champ, sans fond/bordure : loupe `position:absolute; left:16px; top:50%; z-index:2; pointer-events:none`, input `padding:4px 32px 4px 26px`, `×` `right:10px` 18×18 `min-height:0` ; géométrie vérifiée en headless (icône/texte/clear sans chevauchement, largeur input constante). | 2027-01-01 |

**Points bloquants** : aucun.

## 5. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Backend : recherche, pagination et cache de résumés](tickets/TICKET-01-backend-recherche-pagination.md) | — | validé |
| T02 | [UI : barre de recherche et filtrage serveur des sessions](tickets/TICKET-02-ui-recherche-sessions.md) | T01 | validé |
| T03 | [UI : pagination, chargement incrémental et compteur](tickets/TICKET-03-ui-pagination-chargement.md) | T01, T02 | validé |
| T04 | [Docs, tests, runtime et validation IRL](tickets/TICKET-04-docs-tests-irl.md) | T01→T03 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2027-01-01).
- [x] Tous les tickets validés (gate au vert, commit référencé : T01 `548e2a7`,
      T02 `c995a31`, T03 `8344772`, T04 commit de clôture).
- [x] Backend `q`/`limit`/`offset` + cache résumés + plafond 50 conservé
      (validation 400, réponse additive, legacy `sessions` inchangé).
- [x] UI : recherche debounce/clear/Échap, états, pagination 30,
      `Load more` + sentinelle, compteur `Showing X of Y`, brouillon/PRD-031
      préservés (tests headless Playwright, jeu de 50 sessions).
- [x] Non-régression : `custom_packs/tests` **472/472**, `spaghui_app/tests`
      **183/183**, `node --check` OK, `check_install.py --mode cuda
      --require-cuda` OK, lint brain **13 notes / 0 erreur**.
- [x] Docs/runtime/recette hors navigateur consignés ; runtime recopié
      (diff vide hors `__pycache__`) ; amendement loupe/input corrigé et vérifié
      (icône et input sans chevauchement en headless) ; 50 sessions fictives
      locales générées pour la recette IRL (hors git).
- [x] Validation IRL navigateur utilisateur le 2027-01-01 (« Validé ») et
      clôture finale ; correction indépendante du hover des lignes de sessions
      appliquée (toute la ligne) ; push/PR : accord explicite requis (non
      effectué).

## 6. Validation et clôture

PRD validé le 2027-01-01 (propositions validées, mode autonome accordé).
**T01→T04 livrés** :

- T01 `548e2a7` : `normalize_search` + `SessionStore.list_page` (recherche
  titre/provider/modèle/aperçu, termes AND, pagination, plafond 50) + cache
  mémoire de résumés invalidé save/delete/prune ; `runtime.list_sessions_page` ;
  route `GET /sessions?q/limit/offset` additive + 400 invalides.
- T02 `c995a31` : barre de recherche fixe sous l'en-tête Sessions (loupe,
  clear, Échap, masquée repliée), debounce 200 ms, sequence guard, état
  `No matching sessions.`, session active/brouillon préservés.
- T03 `8344772` : pagination 30, compteur `Showing X of Y`, `Load more` +
  sentinelle `IntersectionObserver`, scroll préservé, déduplication, recherche
  paginée, suppression/renommage/brouillon cohérents.
- T04 : docs, runtime, gates et recette hors navigateur.
- **Amendement post-livraison** : superposition loupe/texte signalée IRL →
  barre de recherche en layout flex (icône hors flux absolu, input sans grand
  padding gauche, bouton clear frère flex) + assertion géométrique headless ;
  fixtures locales de 50 sessions fictives générées dans
  `data/nex_agent/sessions/chat/` (hors git, sauvegarde de l'ancienne session
  dans `data/nex_agent/backups/chat-sessions-before-fake-20270101/`) pour la
  recette IRL des longues listes.

### Gates (2027-01-01)

- `custom_packs/tests` : **472/472** OK (dont headless Playwright
  recherche/pagination/sessions/draft/a11y/layout/optimistic).
- `spaghui_app/tests` : **183/183** OK.
- `node --check` : OK (tous les JS `custom_packs/nex/web`).
- `scripts/check_install.py --mode cuda --require-cuda` : OK.
- Lint brain : 13 notes, 0 erreur.
- Runtime recopié `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide
  hors `__pycache__`).

### Validation IRL (2027-01-01)

Validation IRL utilisateur **OK à 100%** (« Parfait ! Je valide à 100% ! »)
après la série complète d'amendements UI, dont la loupe intégrée en
surimpression dans le champ de recherche : recherche,
clear/Échap, pagination/chargement incrémental sur 50 sessions fictives
locales, compteur, brouillon après suppression, bordures de sections,
recherche `×` en surimpression (`padding-right:32px`, input 28 px, `min-height:0`
sur le clear) et fonds/hover/sélection sidebar conformes. Corrections indépendantes appliquées :
le hover d'une ligne de session couvre toute la ligne (fond/bordure sur
`.nxa-session-row:hover`) et le hover d'un en-tête de section couvre tout
l'en-tête (`.nxa-sidebar-section-header:hover`, `+` et chevron inclus) ; le
`button:hover` global du cœur est neutralisé sur `.nxa-session-open` et
`.nxa-sidebar-section-head`, tests headless avec règle `button:hover` simulée
+ runtime recopié ; séparateur `border-top` ajouté au-dessus de chaque section
suivante (`#3a4d63`), fond d'en-tête aligné sur la sidebar (`#111a24`, hover
`rgba(255,255,255,.045)`) et en-tête de section active/ouverte `#0d151e`
(hover `#16212e`) ; lignes de sessions sur fond sidebar (`#111a24`, hover
`#172230`, sélection `#1b2a3a`, titre actif `#f0f6fc`). Architecture des bordures corrigée :
header sans `border-bottom`, wrapper repliable
`.nxa-sidebar-section-content` porteur du `border-top` header/contenu (et
contenant la barre de recherche, masquage structurel par `hidden`), bordures
inter-sections uniquement sur les sections suivantes et masquées en sidebar
repliée ; `.nxa-sidebar-section:last-child` porte la bordure basse quand aucune
section n'est ouverte (dernière section repliée avec espace libre dessous), et
la perd via `has-expanded-section` dès qu'une section est ouverte (dernière
section repoussée au-dessus du footer) ; le footer garde son `border-top` ;
plus de double trait quand la section supérieure est repliée, quand la
dernière section est poussée en bas dessus le footer ou quand aucune section
n'est ouverte. Push `origin` volontairement différé (accord explicite requis).
