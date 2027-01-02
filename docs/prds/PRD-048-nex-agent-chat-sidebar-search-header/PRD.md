# PRD-048 — `nexAgent` Chat : recherche des sessions dans le header de la sidebar

- Référence : PRD-048
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé — validé définitif
- Date d'ouverture : 2027-01-02
- Validé par l'utilisateur le : 2027-01-02 (validé IRL, ajustements inclus)
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-048/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2027-01-02, mode
> autonome explicitement accordé pour l'exécution des tickets T01→T02.

## 1. Contexte et objectif

La barre de recherche des sessions Chat (PRD-033, PRD-047 T01) est aujourd'hui
une rangée fixe `.nxa-search-bar.nxa-session-search` insérée dans
`sessionsSection.content` au-dessus de la liste (`chat.js`), avec une loupe à
l'intérieur du champ. Le header de section (`atelier-template.js`,
`.nxa-sidebar-section-header`) contient : `.nxa-sidebar-section-head`
(icône + label `Sessions`), `.nxa-sidebar-section-actions` (bouton
`New session`) et le chevron.

Le menu providers/models vient d'adopter (PRD-047, validé IRL) une interaction
plus compacte : bouton loupe dans le header, ouverture progressive d'un champ
dans le header, loupe intégrée au champ à gauche, fermeture par Échap/`×`/loupe
avec focus restitué. L'utilisateur souhaite **essayer ce comportement dans la
sidebar Chat** :

- la loupe migre dans le header de la section `Sessions`, **juste avant
  `New session`** (actions du header) ;
- le champ de recherche s'ouvre **dans l'espace existant du header** (pas de
  rangée supplémentaire au-dessus de la liste, pas de décalage vertical de la
  liste), en réutilisant le composant partagé `shared/search-bar.js`.

**Objectif unique** : déplacer le déclencheur et le champ de recherche des
sessions Chat dans le header de la section `Sessions`, avec la même interaction
(ouverture progressive, loupe intégrée à gauche, fermeture Échap/`×`/loupe,
focus restitué) que le menu providers/models, tout en conservant strictement
la recherche serveur, le debounce, la pagination et l'état vide existants.

### Mesure du gap

| Aspect | Aujourd'hui (PRD-033/PRD-047 T01) | Cible PRD-048 |
|---|---|---|
| Déclencheur | Loupe integée à gauche de la rangée `.nxa-search-bar` sous le header | Bouton loupe `.nxa-sidebar-section-action` dans `.nxa-sidebar-section-actions`, **avant** `New session` |
| Champ | Rangée fixe dans `.nxa-sidebar-section-content`, avant la liste | Champ dans `.nxa-sidebar-section-header` (espace existant, label `Sessions` masqué pendant la saisie), aucune rangée supplémentaire |
| Interaction | Toujours visible ; clear/Échap nettoient sans fermer | Ouverture progressive depuis la droite (animation PRD-047), loupe dans le champ à gauche, Échap/`×`/loupe vident **et ferment** le champ, focus restitué au bouton du header ; `New session` et chevron restent accessibles |
| Recherche | Debounce 200 ms, requête serveur, sequence guard, pagination, `No matching sessions.` | Strictement inchangés |
| Sidebar repliée | Champ masqué par CSS | Recherche fermée/vidée à la fermeture de la sidebar, non accessible repliée |

## 2. Périmètre

### Inclus

1. **Recherche sessions intégrée au header (T01)**
   - `chat.js` : supprimer la création de la rangée `insertBefore(searchBar.root,
     sessionsSection.body)` dans `sessionsSection.content` ; créer le bouton
     loupe dans le header via `sessionsSection.addAction` **avant** `New
     session` (`id`/`data-action` `search-sessions`, label/title
     `Search sessions`, icône `search`, `aria-expanded`/`aria-controls`) ;
     insérer le composant `createSearchBar` (déjà partagé, options
     `onIconClick`/`iconLabel` PRD-047) dans `sessionsSection.header` comme
     champ de header (`.nxa-sidebar-section-search` / zone dédiée), sans
     modifier l'API générique du template au-delà du crochet nécessaire.
   - Comportement du champ aligné sur PRD-047 : ouverture progressive
     (`nxa-search-expand`/équivalent 180 ms, `prefers-reduced-motion`
     respecté), loupe intégrée à gauche (bouton « Close session search »),
     focus dans l'input à l'ouverture, `×` et Échap (avec ou sans requête) et
     clic sur la loupe du champ vident la requête **et ferment** le champ, avec
     focus restitué au bouton loupe du header ; `New session` et chevron
     restent visibles/actionnables ; un clic dans le champ n'actionne ni le
     toggle de section ni la fermeture de sidebar ; label/icône `Sessions`
     masqués pendant la saisie si l'espace l'exige.
   - Conserver strictement la sémantique PRD-033 : debounce 200 ms, requête
     `chatApi.sessions({limit, offset, q})` (trim), sequence guard, pagination
     et chargement incrémental, `No matching sessions.` vs `No sessions yet.`,
     préservation session active/brouillon/scroll, renommage/suppression avec
     recherche active ; quand le champ est fermé, la liste complète est
     rechargée (`q=""`, offset 0) et le champ est vide.
   - Sidebar repliée : le bouton et le champ disparaissent (actions masquées
     par le template/CSS existants) ; si la recherche est ouverte au moment
     du repli, elle est refermée/vidée proprement (pas de timer orphelin,
     aucun champ focus caché).
   - Styles `nex-ui.css` : champ dans le header (hauteur compacte alignée sur
     `New session`/chevron, pas de bordure/outline accent, tokens uniquement),
     animation d'ouverture, alignement icône/label/actions ; aucune régression
     Prompt/Code, menu providers/models ni messages.
   - Tests : `test_nex_agent_ui_session_search.py` + `nex_agent_chat_search_check.mjs`
     migrés/étendus (loupe dans header avant `New session`, champ dans header
     sans rangée dans `content`, pas de décalage de la liste, animation, focus,
     loupe dans le champ à gauche, Échap/`×`/loupe ferment + vident +
     rechargent la liste complète + focus bouton, debounce/query serveur,
     stale guard, draft/active/scroll, `No matching sessions.`, sidebar
     repliée ferme la recherche, géométrie header/chevron/New session) ;
     `test_nex_agent_ui_chat.py`, `test_nex_agent_ui_session_pagination.py` +
     check, `test_nex_agent_ui_sidebar_sections.py`, `test_nex_web_structure.py`,
     `test_nex_agent_ui_chat_parity.py`, `test_nex_design_tokens.py`,
     `test_nex_agent_search_bar.py` (composant inchangé/non-régression).

2. **Documentation, runtime, version, gates complètes et IRL (T02)**
   - Docs : README `nex_agent`/pack (recherche sessions dans le header,
     composant partagé inchangé), `CHANGELOG.md`, `STATUS.md`,
     `docs/prds/README.md`, PRD/tickets.
   - Version `nexAgent` **0.6.0** (MINOR proposé : nouvelle interaction de
     recherche sessions dans le header) ; runtime recopié avec
     `diff -rq -x '__pycache__'` vide.
   - Batterie complète de clôture (`docs/prds/README.md`) et recette IRL Chat
     (loupe dans header avant New session, ouverture/fermeture, recherche/
     pagination, clavier, sidebar repliée, étroit, non-régression Prompt/Code
     et menu providers) ; aucun push.

### Exclus (hors périmètre)

- Prompt/Code : aucune migration de leur sidebar (pas de barre de recherche
  sessions aujourd'hui) ; reste Chat uniquement.
- Refonte générique du template au-delà du crochet nécessaire, changement des
  headers providers/models (PRD-047 clos), modification du menu providers.
- Recherche locale/instantanée : la sémantique serveur PRD-033 (debounce
  200 ms, q, pagination, cache) reste la source de vérité.
- Nouveaux filtres/champs de recherche, raccourci clavier global, push.

## 3. Contraintes techniques

- JS vanilla sans build ; `shared/search-bar.js` réutilisé (option
  `onIconClick`/`iconLabel` déjà là) ; ne pas dupliquer la logique debounce/
  clear/Échap/focus.
- CSS tokens uniquement (`tokens.css` + `nex-ui.css`), aucun littéral couleur ;
  `test_nex_design_tokens.py` au vert ; respect `prefers-reduced-motion`.
- Template : préserver les contrats `addSidebarSection`/`addAction`, clavier/
  accordéon, masquage `.collapsed`; aucune régression des tests session
  search/pagination/sidebar.
- Harnais headless fidèles (CSS hôte réel `spaghui_app/web/style.css`) et
  assertion de non-régression pour chaque comportement corrigé.
- Stratégie de gates : set ciblé par ticket (commandes exactes dans chaque
  ticket) ; batterie complète au ticket T02 et sur changement de contrat
  partagé (`shared/`, gabarit/CSS, API) — voir `docs/prds/README.md`.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Recherche identique dans Prompt/Code | reporté | Aucune barre existante ; à décider si le besoin apparaît |
| Raccourci clavier global (Ctrl/Cmd+K) pour focus recherche | reporté | Hors demande immédiate |
| Garder le label `Sessions` visible pendant la saisie | rejeté proposé | L'espace header est étroit (sidebar 190–250 px) ; masquer icône/label donne la place au champ, `New session` et chevron restent visibles |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Périmètre | validé (utilisateur, 2027-01-02) | Chat uniquement (barre Sessions existante) ; Prompt/Code et menu providers inchangés | 2027-01-02 |
| 2 | Placement du bouton | validé (utilisateur, 2027-01-02) | Loupe `.nxa-sidebar-section-action[data-action="search-sessions"]` dans `.nxa-sidebar-section-actions`, juste avant `[data-action="new-session"]` | 2027-01-02 |
| 3 | Espace du champ | validé (utilisateur, 2027-01-02) | Champ inséré dans `.nxa-sidebar-section-header` (zone à gauche des actions) ; pendant la saisie, masquer icône/label `Sessions`, conserver `New session` et chevron ; aucune rangée dans `.nxa-sidebar-section-content`, liste non décalée | 2027-01-02 |
| 4 | Interaction du champ | validé (utilisateur, 2027-01-02) | Même comportement que PRD-047 : ouverture progressive 180 ms, loupe à gauche dans le champ (bouton fermer), `×`/Échap/loupe vident et ferment, focus restitué au bouton loupe du header ; clic champ ne toggle pas la section | 2027-01-02 |
| 5 | Recherche | validé (utilisateur, 2027-01-02) | Sémantique PRD-033 inchangée (debounce 200 ms, serveur, sequence guard, pagination, `No matching sessions.`, draft/active/scroll) ; fermeture = `q=""` + liste complète | 2027-01-02 |
| 6 | Sidebar repliée | validé (utilisateur, 2027-01-02) | Repli ferme/vide la recherche (timer annulé), aucun focus caché ; réouverture montre la liste complète | 2027-01-02 |
| 7 | Version / runtime | validé (utilisateur, 2027-01-02) | `nexAgent` **0.6.0** (MINOR), runtime recopié, aucun push | 2027-01-02 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Migrer la recherche sessions dans le header de la sidebar](tickets/TICKET-01-recherche-sessions-header.md) | — | validé |
| T02 | [Documentation, runtime, version 0.6.0, gates complètes et IRL](tickets/TICKET-02-docs-runtime-gates-irl.md) | T01 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (2027-01-02).
- [ ] Tous les tickets validés (gate ciblée au vert, commit référencé).
- [ ] Batterie complète exécutée au ticket T02 (preuves consignées).
- [ ] Critères observés : loupe dans header avant `New session`, champ dans
      l'espace header sans rangée supplémentaire ni décalage liste, interaction
      PRD-047, recherche serveur/pagination/draft/active non régressées,
      sidebar repliée gérée (IRL).
- [ ] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, READMEs,
      `docs/prds/README.md`).
- [ ] Merge/accord explicite avant push (aucun push sans accord).

## 7. Validation et clôture

Implémentation exécutée le 2027-01-02 (T01 `ae1af75`, T02 à ce commit) :

- **T01 — header sidebar** : bouton loupe `search-sessions` avant `New session`
  dans les actions, champ `createSearchBar` dans `.nxa-sidebar-section-header`
  (`.nxa-sidebar-section-search`, `id=nxa-sidebar-session-search`), plus de
  rangée dans `.nxa-sidebar-section-content` ; ouverture progressive 180 ms,
  loupe intégrée à gauche (« Close session search »), Échap/`×`/loupe vident
  et referment avec focus restitué au bouton header, clic champ sans toggle de
  section, `New session`/chevron conservés, header 34 px sans décalage, input
  24 px focus sans outline accent ; recherche PRD-033 conservée (debounce
  200 ms, serveur, sequence guard, pagination/scroll, draft/active, état vide) ;
  repli sidebar ferme/vide la recherche ; tests/headless migrés sur CSS hôte
  réel.
- **T02 — docs/runtime/gates** : READMEs/CHANGELOG/PRD/`STATUS.md`/
  `docs/prds/README.md` à jour ; `nexAgent` **0.6.0** ; runtime recopié
  (`diff -rq -x '__pycache__'` vide) ; batterie complète ci-dessous.

Preuves gates complètes T02 : `custom_packs/tests` **552/552**, `spaghui_app/tests`
**183/183**, `node --check` pack + `.mjs` OK, `scripts/check_install.py --mode
cuda --require-cuda` OK, lint brain 13 notes / 0 erreur,
`scripts/check_status.py` OK.

Ajustement IRL 2027-01-02 (avant clôture) : la recherche se ferme aussi au
clic sur une session de la liste et sur `New session` (requête vidée, liste
complète rechargée, action poursuivie) ; activer la recherche sur la section
`Sessions` repliée la déplie d'abord (`setExpanded(true)`) ; assertions
headless ajoutées (session click, New session, section repliée → ouverture).

Validation IRL utilisateur le 2027-01-02 : **OK** (loupe dans le header avant
`New session`, ouverture progressive/champ dans le header, fermeture
Échap/`×`/loupe, clic session/New session ferment la recherche, activation
déplie la section repliée, recherche/pagination/clavier/focus/sidebar repliée/
étroit, non-régression Prompt/Code et menu providers) avec ajustements
successifs (`ecb7914`, recherche titre PRD-049). **PRD clos.** Aucun push
effectué.
