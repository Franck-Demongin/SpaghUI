# PRD-047 — `nexAgent` : barre de recherche mutualisée, recherche de modèles et header du menu

- Référence : PRD-047
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé — validé définitif
- Date d'ouverture : 2027-01-02
- Validé par l'utilisateur le : 2027-01-02 (validé IRL, ajustements inclus)
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-047/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2027-01-02
> (propositions validées, mode « super autonome » accordé pour l'exécution
> des tickets).

## 1. Contexte et objectif

Le menu de sélection providers/models (`web/nex_agent/selection-bar.js`,
PRD-032) a deux limites d'ergonomie identifiées par l'utilisateur :

- les headers de colonnes (`.nxa-provider-menu-heading`, l. ~552 CSS) sont
  petits (`font-size: 10px`, padding `6px 8px`, icône 12px) et se distinguent
  peu du contenu des options (`11px`) ; l'utilisateur demande un header **plus
  large avec un texte un peu plus gros** pour marquer la hiérarchie ;
- la colonne Models n'offre aucun filtre alors que la liste peut être longue
  (Ollama/OpenCode Go) ; l'utilisateur demande une **loupe à droite du header
  de la colonne Modeles** qui ouvre une **zone de saisie similaire à celle de
  la sidebar** (Chat, `.nxa-session-search` / `.nxa-session-search-input` /
  `.nxa-session-search-clear`, l. 158–219 de `chat.js`, CSS l. 479–496), à
  **mutualiser via un composant** car cette forme de barre de recherche
  apparaîtra plusieurs fois dans l'app.

**Objectif unique** : extraire la barre de recherche de la sidebar Chat en un
composant partagé réutilisable, l'utiliser pour filtrer les modèles dans le
menu providers/models via une loupe dans le header Models, et renforcer la
hiérarchie visuelle des headers du menu, sans régression du comportement
existant.

### Mesure du gap

| Aspect | Aujourd'hui | Cible PRD-047 | Ticket |
|---|---|---|---|
| Barre de recherche | Construite ad hoc dans `chat.js` (DOM + debounce + clear + Échap), CSS `.nxa-session-search*` | Composant partagé `createSearchBar` (DOM/aria/debounce/clear/Échap/dispose) + CSS générique tokens ; Chat l'utilise | T01 |
| Recherche modèles | Aucune ; colonne Models liste tous les modèles du provider | Loupe à droite du header Models ; zone de recherche sous le header ; filtre local id/label/name/alias ; état vide ; clavier/Échap/focus | T02 |
| Header du menu | 10px, padding 6×8, icône 12 | Header plus large (12px proposé, padding 8×10, icône 14) pour se distinguer du contenu 11px | T03 |

## 2. Périmètre

### Inclus

1. **Composant partagé de barre de recherche (T01)**
   - Extraire de `chat.js` la construction et le comportement de la barre de
     recherche vers `custom_packs/nex/web/nex_agent/shared/search-bar.js`
     (ou `web/shared/` si l'utilisateur préfère pack-level dès maintenant —
     voir §5) :
     `createSearchBar({ placeholder, ariaLabel, clearLabel, debounceMs, onInput, onClear, onEscapeEmpty, ... })`
     retournant `{ root, input, clear, value(), setValue, clear, focus, dispose }`.
   - DOM : racine `.nxa-search-bar`, icône loupe `iconSvg("search")`,
     `input` texte (autocomplete/spellcheck off), bouton `×` masqué si vide,
     labels/aria identiques à l'existant ; debounce configurable (200 ms pour
     la barre Chat, 0 pour un filtre local immédiat) ; `clear()` réinitialise
     et focus l'input ; `Escape` efface si valeur sinon rappelle/blur ;
     `dispose()` annule le timer et retire les listeners. Les couleurs viennent
     uniquement des tokens `--nex-*` ; CSS générique extrait de
     `.nxa-session-search*` (le wrapper Chat peut garder `.nxa-session-search`
     comme crochet contextuel si utile aux tests).
   - Migrer la recherche de sessions Chat sur ce composant sans changer son
     comportement observable (placeholder `Search sessions…`, aria
     `Search sessions`, debounce 200 ms, requête/refresh sessions, bouton
     clear, Échap, focus, état vide) ; mettre à jour les tests statiques et
     headless existants (`test_nex_agent_ui_session_search.py`,
     `test_nex_web_structure.py`, `nex_agent_chat_search_check.mjs`,
     `nex_agent_chat_sessions_check.mjs`, `nex_agent_chat_pagination_check.mjs`)
     et ajouter un test dédié du composant.

2. **Recherche de modèles dans le menu providers/models (T02)**
   - Ajouter dans le header Models (colonne de droite) un bouton loupe
     (`iconSvg("search")`, `.nxa-model-search-toggle`) aligné à droite du
     label, avec `aria-label`/`title` `Search models`, `aria-expanded`,
     `aria-controls` vers la zone de recherche.
   - Le clic ouvre/ferme une zone de recherche placée entre le header Models
     et la liste des modèles, construite avec le composant T01
     (`createSearchBar`, `debounceMs: 0` car filtre local) ; à l'ouverture le
     focus va dans l'input ; à la fermeture la requête est vidée et le filtre
     retiré ; l'état ouvert/requête est inclus dans l'état du menu sans
     reconstruire l'input pendant la saisie.
   - Filtrage local **insensible à la casse** (sous-chaîne, `trim`) sur `id`,
     `label`/`name`, `alias` du modèle (les autres champs/capacités ne sont
     pas recherchés sauf décision §5) ; la liste filtrée conserve l'ordre,
     l'état sélectionné/actif, les icônes de capacités et la ligne de
     métadonnées (PRD-046) ; un modèle en échec reste désactivé.
   - État vide : `.nxa-menu-empty` avec message explicite (ex. `No models
     match “<requête>”.`) ; pas de changement des dimensions du menu
     (`width min(560px, calc(100vw - 60px))`, `height 360px`, colonne providers
     214px) ni du scroll.
   - Clavier/accessibilité : saisie non interceptée par la navigation du menu
     (`ArrowDown` depuis l'input va au premier modèle visible ; `Échap` dans
     l'input efface la requête si non vide, sinon ferme la zone et rend le
     focus à la loupe ; `Échap` ailleurs ferme le menu comme avant ; Tab/Shift
     Tab et clic extérieur conservent le comportement existant) ; le changement
     de provider vide la recherche et met à jour la liste ; les mises à jour
     périodiques du menu ne reconstruisent pas l'input ni ne perdent le focus.
   - Tests headless du menu (extension de `nex_agent_selection_bar_check.mjs`
     ou check dédié) chargeant le **vrai CSS hôte**
     (`spaghui_app/web/style.css`) + tokens + `nex-ui.css` : présence/position
     de la loupe, ouverture/fermeture, focus, filtrage id/label/alias,
     insensibilité à la casse, état vide, clear, Échap, changement de provider,
     clavier/navigation, géométrie fixe, non-régression sélection/thinking.

3. **Header du menu plus lisible (T03)**
   - Agrandir les headers `.nxa-provider-menu-heading` des deux colonnes tout
     en gardant l'alignement et le thème : `font-size` 10px → **12px**
     (contenu 11px), padding `6px 8px` → **8px 10px** (ou tokens équivalents),
     icône 12px → **14px**, poids semibold conservé ; la hauteur accrue reste
     compatible avec la zone de recherche T02 et la hauteur fixe du menu.
   - Aucun littéral de couleur/typographie hors `tokens.css` ; réutiliser les
     tokens existants ou en ajouter proprement si nécessaire ; vérifier le
     rendu en thème clair/sombre et en étroit.
   - Test headless : `font-size` header > contenu, padding/hauteur/icône
     conformes, headers Provider/Models alignés, non-régression recherche et
     colonnes.

4. **Documentation, runtime, version, gates complètes et IRL (T04)**
   - Docs : READMEs pack/`nex_agent` (composant barre de recherche, loupe et
     filtre modèles, header), `CHANGELOG.md`, `STATUS.md`,
     `docs/prds/README.md`, PRD/tickets ; note de version.
   - Version `nexAgent` **0.5.0** (MINOR proposé : composant partagé + nouvelle
     capacité de recherche ; si PRD-046 est exécuté avant, il aura porté
     0.4.0) ; runtime recopié avec `diff -rq -x '__pycache__'` vide.
   - **Batterie complète de clôture** et recette IRL du menu (recherche, clavier,
     header, étroit, thème clair/sombre, métadonnées PRD-046) ; aucun push.

### Exclus (hors périmètre)

- **PRD-046** : enrichissement des adaptateurs et affichage des métadonnées
  (ce PRD réutilise la ligne de métadonnées telle quelle).
- Recherche globale multi-providers, recherche floue/sémantique, index backend,
  filtre par capacité/quantification (à ajouter plus tard si besoin).
- Refonte du menu (dimensions, colonnes, badges de capacités, thème) ou ajout
  de raccourci clavier global hors zone de recherche.
- Push, modification du cœur SpaghUI, nouvelle dépendance JS/Python.

## 3. Contraintes techniques

- JS vanilla sans build ; CSS tokens uniquement (`tokens.css` + `nex-ui.css`),
  aucun littéral couleur ; `test_nex_design_tokens.py` au vert.
- Composant sans dépendance au runtime Chat/session ; DOM/aria accessibles,
  timers annulés au `dispose()`, aucun listener fuyant.
- Respect de la structure web PRD-037 : module partagé entre ateliers dans
  `web/nex_agent/shared/` (ou `web/shared/` si promotion pack-level décidée) ;
  mise à jour de la liste exacte `NEX_AGENT_SHARED` de
  `test_nex_web_structure.py`.
- Harnais headless fidèles : charger le CSS hôte réel et les styles pack ;
  chaque bug/contrat corrigé garde une assertion de non-régression.
- Stratégie de gates : set ciblé par ticket (commandes exactes dans chaque
  ticket) ; batterie complète au ticket T04 et sur changement de contrat
  partagé (`shared/`, CSS commun, menu) — voir `docs/prds/README.md`.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Promotion du composant dans `web/shared/` dès maintenant | ouvert §5 | À trancher à la validation : `nex_agent/shared/` vs pack-level |
| Recherche dans les métadonnées/capacités (`ctx`, `vision`, `tools`) | reporté | Filtre simple id/label/alias d'abord ; extension après usage |
| Raccourci clavier global pour focus la recherche | reporté | Hors besoins immédiats |
| Filtrer aussi la colonne Providers | reporté | Demande ciblée colonne Models ; la loupe est dans son header |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Décomposition | validé (utilisateur, 2027-01-02) | PRD séparé de PRD-046 (métadonnées/adaptateurs) ; PRD-047 couvre composant de recherche, recherche modèles et header (petit lot UI dans le même PRD pour éviter un 3e PRD) | 2027-01-02 |
| 2 | Emplacement du composant | validé (utilisateur, 2027-01-02) | `web/nex_agent/shared/search-bar.js` (consommé par Chat + sélecteur) ; promotion `web/shared/` si un autre nœud que nexAgent l'utilise plus tard | 2027-01-02 |
| 3 | API du composant | validé (utilisateur, 2027-01-02) | `createSearchBar({ placeholder, ariaLabel, clearLabel, debounceMs, onInput, onClear, onEscapeEmpty })` + `root/input/clear/value/setValue/clear/focus/dispose` ; classes génériques `.nxa-search-bar*`, wrapper Chat `.nxa-session-search` conservé | 2027-01-02 |
| 4 | Filtre modèles | validé (utilisateur, 2027-01-02) | Sous-chaîne insensible à la casse sur `id`, `label`/`name`, `alias` ; pas de recherche dans les métadonnées/capacités | 2027-01-02 |
| 5 | Cycle de la recherche menu | validé (utilisateur, 2027-01-02) | Zone fermée par défaut ; fermeture ou changement de provider vide la requête/filtre ; ouverture focus input ; Échap efface puis ferme la zone ; réouverture liste complète | 2027-01-02 |
| 6 | Header | validé (utilisateur, 2027-01-02) | Header 12px (contenu 11px), padding 8×10, icône 14px, gras semibold ; même traitement pour les deux colonnes | 2027-01-02 |
| 7 | Version / ordre | validé (utilisateur, 2027-01-02) | Exécuter PRD-046 puis PRD-047 ; `nexAgent` **0.5.0** à la clôture de PRD-047 ; aucun push | 2027-01-02 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Extraire la barre de recherche partagée et migrer la sidebar Chat](tickets/TICKET-01-composant-barre-recherche.md) | — | validé |
| T02 | [Recherche de modèles dans le menu providers/models](tickets/TICKET-02-recherche-modeles-menu.md) | T01 | validé |
| T03 | [Agrandir et hiérarchiser les headers du menu](tickets/TICKET-03-header-menu.md) | T02 | validé |
| T04 | [Documentation, runtime, version 0.5.0, gates complètes et IRL](tickets/TICKET-04-docs-runtime-gates-irl.md) | T01, T02, T03 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (2027-01-02).
- [ ] Tous les tickets validés (gate ciblée au vert, commit référencé).
- [ ] Batterie complète exécutée au ticket de finalisation (preuves consignées).
- [ ] Critères de réussite observés : barre mutualisée utilisée par Chat et
      menu, recherche modèles fonctionnelle (id/label/alias, clavier, vide,
      provider), header plus lisible, non-régression menu/sidebar (IRL).
- [ ] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, READMEs,
      `docs/prds/README.md`).
- [ ] Merge vers la branche stable après accord explicite (si applicable).

## 7. Validation et clôture

Implémentation exécutée le 2027-01-02 (T01 `7c88f3b`, T02 `05b0b6e`, T03
`82c3afa`, T04 à ce commit) :

- **T01** : `shared/search-bar.js` (`createSearchBar` + styles `.nxa-search-bar*`
  tokens-only) ; Chat migré (wrapper `.nxa-session-search`, debounce 200 ms,
  clear/Échap/focus/state inchangés) ; `NEX_AGENT_SHARED` mis à jour ; test
  dédié `test_nex_agent_search_bar.py` + `nex_agent_search_bar_check.mjs`
  (CSS hôte réel, debounce/reset, clear/focus, Échap, mode immédiat, dispose).
- **T02** : loupe `.nxa-model-search-toggle` dans le header Models, zone
  `.nxa-model-search-zone` via le composant, filtre id/label/name/alias
  insensible à la casse, état vide, clear, Échap en deux temps (zone seule),
  reset provider/fermeture, ArrowDown vers premier modèle, update périodique
  stable, géométrie 560×360/214 conservée.
- **T03** : header 12px (> contenu 11px), padding 8×10, icône 14px,
  `min-height:39px`/`box-sizing:border-box` pour aligner Provider/Models.
- **T04** : READMEs/CHANGELOG/PRD/`STATUS.md`/`docs/prds/README.md` à jour ;
  `nexAgent` **0.5.0** ; runtime recopié (`diff -rq -x '__pycache__'` vide) ;
  batterie complète ci-dessous.

Preuves gates complètes T04 : `custom_packs/tests` **552/552**, `spaghui_app/tests`
**183/183**, `node --check` pack + `.mjs` OK, `scripts/check_install.py --mode
cuda --require-cuda` OK, lint brain 13 notes / 0 erreur,
`scripts/check_status.py` OK.

Ajustements IRL 2027-01-02 (avant clôture) : la zone de recherche n'est plus
une rangée sous le header mais un champ intégré au header Models qui s'ouvre
progressivement depuis la droite (`nxa-model-search-expand`, 180 ms,
`prefers-reduced-motion` respecté), avec la loupe intégrée au champ à gauche
(bouton de fermeture, focus restitué au toggle) et icône/label/toggle header
masqués pendant la saisie ; hauteur compacte 22 px ; l'outline accent au focus
des champs de recherche est retiré (bordure discrète) ; assertions headless
ajoutées (animation, loupe dans le champ, géométrie header, focus,
alignement).

Validation IRL utilisateur le 2027-01-02 : **OK** (recherche modèles, clavier,
header, étroit, thèmes, non-régression sélection/sidebar) après ajustements
successifs : état `unknown` masqué, champ dans le header à ouverture
progressive avec loupe intégrée à gauche, focus sans outline accent, fermeture
par Échap/croix/loupe avec focus restitué, menu laissé ouvert. **PRD clos.**
Aucun push effectué.
