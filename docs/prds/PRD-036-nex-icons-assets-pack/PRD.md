# PRD-036 — `nex` : pack d'icônes SVG centralisé dans les assets web

- Référence : PRD-036
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé — validé IRL le 2027-01-02
- Date d'ouverture : 2027-01-02
- Validé par l'utilisateur le : 2027-01-02
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-036/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2027-01-02
> (« Validé, démarre PRD-036. Mode Autonome. ») ; exécution autonome T01→T03,
> arrêt au dernier ticket et remise de la main pour validation IRL.

## 1. Contexte et objectif

Toutes les icônes de l'UI `nexAgent` sont aujourd'hui des SVG inline écrits
directement dans les modules JS (`atelier-template.js`, `selection-bar.js`,
`ateliers/chat.js`, `index.js`, `ateliers/code.js`) : chaînes `<path d="…">`,
helpers `makeSvg()`/`createElementNS`. Il n'existe aucune bibliothèque externe
ni source centralisée ; `custom_packs/nex/examples/icons.html` est incomplet
(seules les anciennes `send`/`stop` du pack y figurent encore).

Conséquences : JS alourdi, duplication de chemins/styles, modification d'une
icône = édition de plusieurs fichiers JS, impossibilité de réutiliser les
icônes directement en CSS, et aucune convention unique pour les futures
icônes (PRD-035 `Copy`/`Edit` et suites).

Objectif unique : **créer un pack d'icônes SVG centralisé dans les assets web
du node, utilisable de façon synchrone et inline en JS ainsi qu'en CSS, puis y
migrer toutes les icônes existantes de `nexAgent` sans régression visuelle ou
fonctionnelle**.

## 2. Périmètre

### Inclus

1. **Socle du pack d'icônes (T01)**
   - Dossier `custom_packs/nex/web/assets/icons/` : **un fichier SVG par
     icône** (`name.svg`), servi par le mécanisme existant
     `serve_web_asset` sous `/nodes/<kind>/web/assets/icons/...` (MIME `.svg`
     et `.css` déjà autorisés, aucune modification du cœur).
   - Convention SVG : `viewBox="0 0 24 24"`, `id="icon-<name>"`, couleur
     `currentColor`, pas de `width`/`height` fixes dans le fichier, styles
     stroke ou fill documentés ; noms en kebab-case anglais ; icônes créées
     localement ou sourced avec licence mentionnée dans le README du pack.
   - `icons.css` : classes `.nxi` (base inline-block, `currentColor`,
     `mask`/`-webkit-mask` centré) et `.nxi-<name>` avec URL relative vers le
     SVG, pour utilisation directe en CSS (taille via `font-size`/width,
     couleur via `currentColor`) ; le helper injecte la feuille une seule fois
     (`ensureIconStyles`).
   - `custom_packs/nex/web/shared/icons.js` (vanilla ES module, zéro
     dépendance) : `iconUrl(name)`, `iconSvg(name, {className, label, ...})`
     retournant un `<svg><use href="…/name.svg#icon-name"></use></svg>` inline
     synchrone (DOM SVG conservé pour les sélecteurs/tests existants),
     `ensureIconStyles()`, validation stricte des noms (`[a-z0-9-]+`), aucun
     chemin de icône dans les JS consommateurs, aucun `fetch` requis.
   - Tests Node/statiques/headless : helper (URL/validation/markup sans chemins
     inline), chargement CSS/JS depuis le serveur de test, rendu effectif
     (icône visible, `currentColor` hérité, tailles géométriques inchangées),
     et vérification que le catalogue/fichiers sont cohérents.

2. **Migration de toutes les icônes existantes du pack (T02)**
   - Extraire dans `assets/icons/` l'ensemble des SVG inline actuellement dans
     `custom_packs/nex/web/` : send/stop, chevrons sidebar et navigation
     messages, icônes d'en-tête Sessions/New session/recherche, globe web tools,
     réglages, icônes de capacité et d'en-tête de `selection-bar.js`, icônes
     équivalentes Prompt/Code legacy ; supprimer les `<path>`/`<circle>`/
     `createElementNS` d'icônes des modules JS consommateurs.
   - Remplacer les usages par `iconSvg()` (ou classe `.nxi-<name>` quand le
     contexte DOM/CSS le permet) en conservant les classes wrappers, tailles,
     `aria-hidden`, `hidden`, animations et sélecteurs existants.
   - Mettre à jour `custom_packs/nex/examples/icons.html` pour référencer le
     pack d'assets et recenser les icônes (aperçu, nom, fichier, convention).
   - Tests existants adaptés sans changement de comportement visuel/fonctionnel :
     `custom_packs/tests` complets, tests headless de layout/navigation/barre
     de sélection/session, `node --check`, vérification qu'aucun chemin SVG
     inline ne subsiste hors helper/asset (hors glyphes Unicode et disques CSS
     décoratifs).

3. **Documentation, runtime, gates et validation IRL (T03)**
   - Documentation : `custom_packs/nex/README.md` (structure `assets/icons`,
     conventions d'ajout d'une icône, usage JS/CSS, provenance/licence),
     `custom_packs/nex/nex_agent/README.md`, `CHANGELOG.md`, `STATUS.md`,
     `docs/prds/README.md`, PRD/tickets.
   - Runtime : `custom_packs/nex/` → `data/custom_nodes/nex/`, purge
     `__pycache__`, diff vide hors `__pycache__` ; vérification HTTP des
     assets SVG/CSS via `/nodes/nex_agent/web/assets/icons/...`.
   - Gates complètes : `custom_packs/tests`, `spaghui_app/tests`,
     `node --check`, `scripts/check_install.py --mode cuda --require-cuda`,
     lint brain ; recette headless consignée ; validation IRL utilisateur
     (icônes visibles, couleurs/hover, aucune régression UI) ; aucun push.

### Exclus (hors périmètre)

- Modification du cœur SpaghUI (`spaghui_app/`, `routes`, `web_assets`) ou
  ajout d'une route dédiée : on réutilise `/nodes/<kind>/web/...`.
- Migration des icônes du cœur (`spaghui_app/web/`), des glyphes Unicode
  (`×`, `⋮`, `▾`, `↓`, `→`) et des formes purement CSS (disques du rail).
- Bibliothèque externe, CDN, police d'icônes, build/compilation, framework.
- Création des icônes `Copy`/`Edit` de PRD-035 (elles utiliseront ce socle
  dans le ticket PRD-035/T01, sauf besoin de test partagé).
- Refonte visuelle ou fonctionnelle des icônes existantes (mêmes géométrie et
  styles, seuls le stockage et le mode d'inclusion changent).

## 3. Contraintes techniques

- 100 % `custom_packs/nex/` + `custom_packs/tests` ; JS vanilla ES modules sans
  build, Python stdlib-only, aucune dépendance ; pas de modification cœur.
- Assets servis uniquement sous `custom_packs/nex/web/` (allowlist existante
  `NODE_WEB_TYPES` : `.svg`, `.css`, `.js` etc.) ; chemins relatifs résolus via
  `new URL(..., import.meta.url)` côté JS et URLs relatives dans `icons.css`.
- Compatibilité navigateur cible (Firefox/Chromium locaux) : `<use>` externe
  same-origin + `currentColor` et `mask` CSS sont supportés (à couvrir par
  test headless) ; prévoir fallback/`-webkit-mask` ; `aria-hidden="true"` par
  défaut, label accessible possible.
- Aucune régression de sélecteurs/tests existants : les nœuds restent des
  `<svg>` dans le DOM lorsqu'ils l'étaient, classes et tailles conservées ;
  les glyphes décoratifs restent inchangés.
- Sécurité/serveur : pas de `..`, chemins validés par le serveur existant ;
  fichiers SVG sans script/événement/ressource externe ; noms validés.
- Gates de référence : `custom_packs/tests` (482 actuellement),
  `spaghui_app/tests` (183), `node --check` tous JS, `check_install.py --mode
  cuda --require-cuda`, lint brain 13 notes/0 erreur.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Sprite SVG unique avec `<symbol>` | différé | Un fichier par icône retenu pour édition/CSS mask simples ; le helper pourra évoluer. |
| Générateur automatique `icons.css` depuis les fichiers | différé | Une ligne CSS par icône testée par cohérence suffit en v1 ; script possible plus tard. |
| Centraliser aussi les glyphes Unicode | différé | Comportement/encodage différents, hors pack SVG v1. |
| Migrer les icônes du cœur | différé | Hors fork custom, à proposer en PR amont séparée. |
| Variantes de taille/remplissage multiples | différé | Les tailles restent pilotées par CSS/classes existantes. |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Emplacement | tranché (utilisateur) | Pack dans les assets web du node : `custom_packs/nex/web/assets/icons/` (servi par `/nodes/<kind>/web/assets/icons/...`), pas de dossier Python ni de route cœur. | 2027-01-02 |
| 2 | Format | tranché (utilisateur) | Un fichier `name.svg` par icône (`viewBox 24×24`, `id="icon-name"`, `currentColor`, dimensions pilotées CSS) + `icons.css` (classes `.nxi-<name>` via mask) + `shared/icons.js` (`iconSvg` via `<use>` inline, `iconUrl`, `ensureIconStyles`). | 2027-01-02 |
| 3 | API JS | tranché (utilisateur) | `iconSvg(name, options)` retourne un `<svg><use href="…#icon-name">` synchrone (pas de fetch/paths dans les JS) ; validations strictes ; label/aria optionnels. | 2027-01-02 |
| 4 | Périmètre migration | tranché (utilisateur) | Migrer toutes les icônes SVG inline actuelles de `nexAgent` (template, sélection, Chat, Prompt/Code legacy) ; ne pas toucher aux glyphes Unicode/disques CSS ni au cœur. | 2027-01-02 |
| 5 | Provenance/licence | tranché (utilisateur) | Icônes locales existantes conservées à l'identique ; nouvelles icônes créées localement (géométrie simple) ou provenant d'un jeu libre avec licence documentée dans le README/assets. | 2027-01-02 |
| 6 | Mode d'exécution | tranché (utilisateur) | Mode autonome explicite accordé le 2027-01-02 ; exécution T01→T03, arrêt au dernier ticket, validation IRL utilisateur remise. | 2027-01-02 |

**Points bloquants avant exécution** : aucun (PRD validé le 2027-01-02).
**Non bloquants** : nom exact des classes CSS, présence d'un manifest JSON
optionnel, mise en forme du catalogue.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Socle assets, CSS et helper d'icônes partagé](tickets/TICKET-01-socle-assets-helper.md) | — | validé (`adbe2eb`) |
| T02 | [Migrer les icônes inline de nexAgent vers le pack](tickets/TICKET-02-migration-icones.md) | T01 | validé (`230bf35`) |
| T03 | [Docs, catalogue, runtime, gates et validation IRL](tickets/TICKET-03-docs-tests-irl.md) | T01, T02 | validé (commit T03) |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2027-01-02).
- [ ] Tous les tickets validés (gate au vert, commit référencé).
- [x] Pack `web/assets/icons/` complet, servi en HTTP, utilisable JS inline
      (`<svg><use>`) et CSS (`mask`/`currentColor`), sans chemin inline dans
      les consommateurs.
- [x] Aucune régression visuelle/fonctionnelle (Chat, sidebar, navigation,
      sélection provider/modèle, Prompt/Code legacy, responsive).
- [x] Gates complètes au vert : `custom_packs/tests` **487/487**,
      `spaghui_app/tests` **183/183**, `node --check`, `check_install.py --mode
      cuda --require-cuda`, lint brain 13 notes/0 erreur.
- [x] Docs/`STATUS.md`/`CHANGELOG.md`/catalogue/runtime à jour ; **validation
      IRL utilisateur OK le 2027-01-02** (« Validé pour les icones ») ; push/PR :
      accord explicite requis (non effectué).

## 7. Validation et clôture

Implémentation livrée le 2027-01-02 en mode autonome (T01→T03) :
`web/assets/icons/` (19 SVG + `icons.css` + README), helper partagé
`web/shared/icons.js`, migration de tous les consommateurs `nexAgent` et
`nex_loader`, catalogue `examples/icons.html` actualisé, tests Node/statiques/
headless (487 tests pack) et runtime recopié.

### Validation IRL (2027-01-02)

Validation IRL utilisateur **OK** (« Validé pour les icones ») après test des
icônes SVG migrées dans l'UI (Chat, sidebar, rail, sélection provider/modèle,
Prompt/Code legacy, `nex_loader`). Commits : T01 `adbe2eb`, T02 `230bf35`, T03
`84ad628`. Gates finales : `custom_packs/tests` **487/487**, `spaghui_app/tests`
**183/183**, `node --check` OK, `check_install --mode cuda --require-cuda` OK,
lint brain 13 notes/0 erreur ; runtime recopié et assets vérifiés en HTTP.
Push `origin` volontairement différé (accord explicite requis).
