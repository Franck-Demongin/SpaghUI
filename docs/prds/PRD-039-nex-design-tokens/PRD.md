# PRD-039 — `nex` : design tokens CSS, fondation de thèmes et extraction des styles

- Référence : PRD-039
- Nature : `tech` (destination : `docs/prds/`) — évolution locale du fork
- État : auto-validé (super autonome — validation IRL finale en attente)
- Date d'ouverture : 2027-01-02
- Validé par l'utilisateur le : 2027-01-02 (auto-validé en super autonome ; validation définitive après IRL et accord explicite)
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-039/TICKET-NN]`.
>
> **Gate PRD (C-003)** : ce PRD est une **proposition** (`brouillon`, tickets
> `à faire`). L'agent s'arrête après sa rédaction et attend la validation
> explicite de l'utilisateur avant toute branche, tout code ou tout commit de
> ticket.

## 1. Contexte et objectif

Le pack `nex` a grandi vite et son UI n'a **aucune couche de design tokens** :
la couleur, la typo, les espacements, les rayons, les ombres et les animations
sont écrits en dur, au fil des PRD, dans des blocs CSS embarqués dans les
modules JS.

Faits observés le 2027-01-02 (relevés statiques) :

- **CSS injecté depuis JS** : 7 modules injectent un `<style>` à l'exécution via
  `style.textContent = \`…\`` :
  `web/nex_agent/index.js` (~268 lignes), `web/nex_agent/atelier-template.js`
  (~195), `web/nex_agent/selection-bar.js` (~84),
  `web/nex_agent/shared/message-attachments.js` (~81),
  `web/nex_loader/index.js` (~42), `web/nex_agent/shared/message-actions.js`
  (~29), `web/nex_agent/notifications.js` (~11) — soit **~710 lignes de CSS**
  dans le JS. Une seule vraie feuille de styles existe côté pack :
  `web/assets/icons/icons.css` (32 lignes, classes `.nxi-*`).
- **Valeurs en dur** dans ces blocs : **358 occurrences de couleurs hex**
  (64 valeurs distinctes), **27 `rgb()/rgba()`**, tailles de police
  **9→18 px** codées littéralement, durées **.12s/.18s/.8s**, ombres
  `0 18px 48px rgba(0,0,0,.5)` etc., rayons 3/4/5/6/8/10/14px, espacements
  2/3/4/6/8/10/12/16/18/22px…
- **Séparation définition/usage quasi inexistante** : seulement 36 références
  `var(--…)` dans tout le CSS pack, portant sur 5 variables
  (`--accent`, `--line`, `--text`, `--muted`, `--nex-gallery-card-width`)
  définies **par l'hôte** (cœur SpaghUI) et recopiées avec des fallbacks hex
  en dur ; aucun `:root`, aucun thème, aucun `data-theme`, aucun
  `prefers-color-scheme` dans le pack.
- **Deux sources de palette divergent déjà** : le catalogue
  `examples/icons.html` a sa propre palette de 25 variables avec un thème
  clair (`:root[data-theme="light"]`) et une bascule persistée
  (`spaghui.icons.theme`), tandis que `nexAgent`/`nex_loader` sont sombres et
  codent les mêmes teintes (`#141c27`, `#84efd5`, `#93a4b8`…) en littéraux.
- **Hôte SpaghUI** (hors périmètre de ce PRD) : `spaghui_app/web/*.css`
  (960 lignes, 4 fichiers) contient 216 hex dans `style.css` (191 teintes
  distinctes sur l'ensemble), seulement 16 variables CSS et un
  `color-scheme: dark` unique ; 32 affectations de style inline dans les JS.
  Le cœur n'a ni tokens ni mode clair.
- **Tests statiques nombreux** : ~60 fichiers de `custom_packs/tests` lisent
  les sources JS et asservissent des chaînes CSS exactes (`.nxa-… { … }`).
  Toute extraction de CSS doit être accompagnée de leur migration (cible :
  lecture des feuilles `.css`), sans perdre les assertions de comportement.

**Objectif unique** : créer une **source de vérité unique de design tokens**
par catégories (couleurs, typographie, espacement, rayons, bordures, élévation
/ ombres, animation, z-index), structurée pour des thèmes et deux modes
(`dark` par défaut + `light` prêt), sortir tout le CSS des modules JS et faire
consommer ces tokens par l'UI pack — **à comportement et rendu sombre
identiques**.

## 2. Périmètre

### Inclus

1. **Feuille de tokens (`web/assets/tokens.css`)** — variables uniquement,
   organisées par catégories commentées :
   - **couleur** : palette primitive (neutres, accent, statuts) puis rôles
     sémantiques (`bg`, `surface`, `surface-raised`, `border`, `border-strong`,
     `text`, `text-muted`, `accent`, `accent-ink`, `user-bg`, `assistant-bg`,
     `code-bg`, `warning-bg/text`, `danger`, `ok`, `scrim`, `hover-tint`,
     `focus-ring`…) ;
   - **typographie** : familles `sans`/`mono`, échelle de tailles, graisses,
     interlignages ;
   - **espacement** : échelle 4 px (2/4/6/8/10/12/16/20/24…) + métriques de
     layout (hauteur de contrôle, largeur sidebar min/max, largeur messages) ;
   - **rayons** et **épaisseurs de bordure** ;
   - **élévation** : ombres `sm`/`md`/`lg`, ombres d'overlay, anneau de focus ;
   - **animation** : durées (`fast`/`base`/`slow`), easings, règle
     `prefers-reduced-motion` documentée ;
   - **z-index** : paliers (modale, busy, popover, badge…) ;
   - **thèmes** : `:root` = mode sombre par défaut (couleurs égales au rendu
     actuel) ; `:root[data-theme="light"]` = palette claire complète ; les deux
     blocs déclarent **exactement les mêmes clés** (gate de parité).
   - Préfixe de namespace proposé : `--nex-*` (voir §5 décision 2).
   - Les catégories non colorées (typo, espacement, rayons, ombres, motion,
     z-index) restent identiques entre les modes ; seuls les rôles couleur
     changent.

2. **Feuille de composants pack (`web/assets/nex-ui.css`)** :
   - extraction intégrale des 7 blocs `style.textContent` vers cette feuille
     unique, découpée en sections par propriétaire (base/node card, shell
     modale, atelier template, sélection, messages/pièces jointes,
     notifications, loader) ;
   - chargement unique par un helper pack-level (`web/shared/styles.js`,
     sur le modèle de `web/shared/icons.js` : injection d'un `<link>` idempotent
     vers `tokens.css` puis `nex-ui.css`, résolution par `import.meta.url`) ;
   - les modules JS appellent `ensurePackStyles()` et n'injectent plus de
     `<style>` ; les styles inline colorés (`box.style.cssText` des nœuds
     `nex_loader`/exemples) passent en classes quand c'est un style fixe.

3. **Migration des valeurs vers les tokens (T03)** :
   - remplacer couleurs/tailles/espacements/rayons/durées/ombres littéraux de
     `nex-ui.css` par `var(--nex-*)` ;
   - aligner `web/assets/icons/icons.css` (classes `.nxi-*`) sur les tokens si
     utile, sans changer son fonctionnement ;
   - aligner `examples/icons.html` sur `tokens.css` (mêmes clés de thème clair/
     sombre, bascule existante conservée) ;
   - supprimer les fallbacks hex `var(--accent, #84efd5)` au profit des tokens
     pack (ou d'un mapping explicite documenté si l'hôte reste prioritaire).

4. **Garde-fous automatiques** (`custom_packs/tests/test_nex_design_tokens.py`
   + tests headless adaptés) :
   - catégories présentes et documentées dans `tokens.css` ;
   - parité stricte des clés entre modes `dark` et `light` ;
   - aucun hex/rgb littéral dans `nex-ui.css`, `icons.css` et les JS du pack
     hors `tokens.css` (liste d'exceptions explicite et justifiée si besoin ;
     les SVG d'icônes restent en `currentColor`) ;
   - toute référence `var(--nex-*)` résout vers une clé définie dans
     `tokens.css` ;
   - aucun `<style>`/`style.textContent` dans les modules JS du pack (hors
     helper de chargement de `<link>`) ;
   - mise à jour du garde-fou de structure web (`test_nex_web_structure.py`)
     pour les nouveaux fichiers (`web/shared/styles.js`, `web/assets/*.css`) ;
   - tests statiques existants qui asservissent du CSS migrés vers la lecture
     des feuilles `.css` / des tokens, en conservant l'assertion de sens.

5. **Documentation, runtime, gates, validation IRL** : README assets/design
   tokens (catégories, conventions de nommage, ajout d'un token, thème clair),
   `custom_packs/README.md`/`nex_agent/README.md` si structure, `CHANGELOG.md`,
   `STATUS.md`, runtime recopié (`custom_packs/nex` → `data/custom_nodes/nex`),
   gates complètes, recette visuelle sombre non-régression + vérification
   structurelle du mode clair (bascule dans le catalogue, `data-theme="light"`
   injecté à la main dans la modale pour contrôle visuel), validation IRL.

### Exclus (hors périmètre)

- **Hôte SpaghUI** (`spaghui_app/web/*.css`, JS de l'éditeur, mode clair du
  cœur) : traité ultérieurement (PRD séparé si décidé), pour ne pas mêler fork
  et amont et garder ce PRD pack-local. La structure des tokens est pensée
  pour un futur mapping hôte (`data-theme` sur `<html>`), documenté seulement.
- Ajout d'une bascule clair/sombre dans la modale `nexAgent` ou refonte visuelle
  (les palettes visent la parité sombre ; le clair est prêt, pas mis en avant).
- Changement de comportement/UI/API, refactoring JS/Python des monolithes
  (PRD-040 et PRD-041, qui dépendront de celui-ci pour le CSS).
- Système de build, préprocesseur CSS, dépendance npm, unification anglaise
  des libellés.

## 3. Contraintes techniques

- 100 % `custom_packs/nex/web/` (+ `examples/icons.html`) et
  `custom_packs/tests` + docs ; JS vanilla ES modules, CSS standard sans
  préprocesseur ni build.
- Le serveur statique existant sert la racine `custom_packs/nex/web/` ; un
  `<link>` relatif résolu via `import.meta.url` fonctionne sans nouvelle route
  (même mécanisme que `web/shared/icons.js` pour `icons.css`).
- **Rendu sombre strictement identique** : les valeurs sombres des tokens sont
  les valeurs actuelles ; la non-régression se prouve par tests statiques
  (tokens utilisés = valeurs attendues) + recette headless + validation IRL.
- Les tests headless existants construisent un faux `document` minimal : le
  helper de chargement doit rester tolérant (`document?.head`,
  `link` ignoré si absent) et les tests de style lisent les fichiers `.css`.
- Pas d'accès réseau à l'exécution ; polices système uniquement (pas de
  webfont).
- Gates de référence : `spaghui_app/tests` **183/183**,
  `custom_packs/tests` **513/513** (avant PRD-040/041), `node --check` tous JS,
  `scripts/check_install.py --mode cuda --require-cuda`, lint brain 13 notes
  0 erreur ; runtime recopié en fin de PRD, diff vide hors `__pycache__`.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Thème clair de l'hôte SpaghUI + tokens cœur | différé | PRD séparé (upstream-compatible, périmètre fork plus large). |
| Bascule clair/sombre dans la modale nexAgent | différé | À décider après branchement éventuel du `data-theme` hôte. |
| Test de contraste automatique des palettes | différé | Checklist de revue pour l'instant (peut devenir gate si régression). |
| Per-module CSS files au lieu d'un `nex-ui.css` | différé | Une feuille unique + sections paraît suffisante sans build ; à réévaluer si conflits. |
| Suppression des libellés FR/EN mélangés | différé | Déjà au BACKLOG (alignement English-first). |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Périmètre | ouvert | **Proposition** : pack `nex` uniquement (tokens + extraction + modes prêts) ; hôte SpaghUI hors périmètre, PRD ultérieur. | 2027-01-02 |
| 2 | Namespace des variables | ouvert | **Proposition** : préfixe `--nex-*` pour éviter toute collision avec les 16 variables de l'hôte (`--accent`, `--line`, `--muted`, `--text`…) et permettre un mapping hôte explicite plus tard. | 2027-01-02 |
| 3 | Nombre de feuilles CSS | ouvert | **Proposition** : 2 fichiers (`web/assets/tokens.css` = variables seules ; `web/assets/nex-ui.css` = styles composants en sections) + `icons.css` conservé pour les masques d'icônes. | 2027-01-02 |
| 4 | Chargement | ouvert | **Proposition** : `web/shared/styles.js` (`ensurePackStyles()`) injecte des `<link>` idempotents, même motif que `ensureIconStyles()` ; aucun `<style>` dans le reste du pack. | 2027-01-02 |
| 5 | Mode par défaut / bascule | ouvert | **Proposition** : sombre par défaut (aligné sur l'hôte actuel) ; clair disponible via `:root[data-theme="light"]` ; pas de bascule dans nexAgent ; `examples/icons.html` conserve sa bascule et consomme les mêmes tokens. | 2027-01-02 |
| 6 | Fallbacks `var(--host, #hex)` | ouvert | **Proposition** : basculer sur les tokens `--nex-*` (source de vérité), sans dépendance aux variables hôte ; le mapping hôte éventuel se fera au niveau du thème, pas dans chaque règle. | 2027-01-02 |
| 7 | Exceptions couleurs hors tokens | ouvert | **Proposition** : zéro hex hors `tokens.css` dans le CSS pack ; seules exceptions possibles : dégradés/graphismes explicitement listés dans le test. | 2027-01-02 |
| 8 | Exécution | ouvert | **Proposition** : validation explicite puis exécution T01→T04 (mode autonome si accordé), arrêt au dernier ticket et validation IRL. | 2027-01-02 |

**Points bloquants avant exécution** : validation du PRD et arbitrage des points
1 à 7 (des propositions par défaut sont fournies).
**Non bloquants** : nom exact des tokens (à ajuster au T01 sans changer les
catégories).

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Créer `tokens.css` (catégories, palettes dark/light) et la gate de parité](tickets/TICKET-01-tokens-css-palettes.md) | — | validé (`dbacf78`) |
| T02 | [Extraire les blocs CSS des modules JS vers `nex-ui.css` + chargement partagé](tickets/TICKET-02-extraction-css-modules.md) | T01 | validé (`d4fea58`) |
| T03 | [Migrer les valeurs en dur vers les tokens et purger les styles inline](tickets/TICKET-03-migration-valeurs-tokens.md) | T02 | validé (`475d6c7`) |
| T04 | [Mécanisme de thème, documentation, runtime, gates et validation IRL](tickets/TICKET-04-theme-docs-runtime-irl.md) | T03 | validé (IRL finale en attente) |

### Vérification finale du PRD

- [ ] PRD validé par l'utilisateur avant l'exécution des tickets (date : …).
- [ ] Tous les tickets validés (gate au vert, commit référencé).
- [ ] Critères de réussite observés : `tokens.css` source unique par
      catégories, parité dark/light vérifiée, aucun CSS embarqué dans les JS,
      aucun hex hors tokens, rendu sombre non régressé (headless + IRL), mode
      clair structurellement disponible.
- [ ] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, README pack/tokens,
      `docs/prds/README.md`) ; runtime recopié.
- [ ] Merge vers la branche stable **après accord explicite** (ici `main` local
      uniquement, pas de push sans accord).

## 7. Validation et clôture

Implémentation livrée le 2027-01-02 en **super autonome** (T01→T04), PRD
**auto-validé** : tokens `--nex-*` par catégories, palettes dark/light
paritaires, CSS pack extrait dans `nex-ui.css` et chargé par
`shared/styles.js`, styles inline purgés, `examples/icons.html` branché sur
`tokens.css`, garde-fous `test_nex_design_tokens.py` (10 tests) et
`nex_design_tokens_check.mjs`, tests statiques/headless migrés, docs
(`web/assets/README.md`, READMEs pack/shared), runtime recopié, gates
complètes au vert.

**Validation IRL finale en attente** (bascule en `validé définitif` après IRL et
accord explicite) : non-régression visuelle sombre (modale shell/Prompt/Code/
Chat, loader/galerie, toasts, pièces jointes), bascule clair/sombre du
catalogue, contrôle visuel du mode clair de la modale via
`data-theme="light"`.

### Retour IRL (2027-01-02)

Tests utilisateur sur l'application :
- atelier **Chat** : toutes les fonctionnalités testées sauf compaction auto — **VERT** ;
- atelier **Code** : usage intensif des tools (lecture/écriture/édition) — **VERT** ;
- atelier **Prompt** : test minimaliste, erreur isolée lors de l'ajout d'une image
  (acceptée : atelier destiné à être reconstruit avec les briques récentes) ;
- changements provider/modèle, gestion des sessions, sidebar : aucune régression constatée.

Reste à couvrir pour la validation définitive : compaction auto (Chat),
contrôle visuel mode clair (tokens/thème), puis accord explicite utilisateur
pour le passage en `validé définitif`.
