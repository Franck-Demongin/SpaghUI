# PRD-037 — `nex` : refactorisation de la structure web du pack

- Référence : PRD-037
- Nature : `tech` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé — validé IRL le 2027-01-02
- Date d'ouverture : 2027-01-02
- Validé par l'utilisateur le : 2027-01-02
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-037/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2027-01-02
> (« Validé, on conserve de la souplesse, un composant qui devient utile pour
> plusieurs nodes migre dans web/shared, les composants spécifiques à un node
> vivent dans le node. ») ; exécution autonome T01→T02, arrêt au dernier
> ticket et remise de la main pour validation IRL.

## 1. Contexte et objectif

Après PRD-036, `custom_packs/nex/web/` contient un dossier `shared/` ambigu :

- il porte des modules **réellement pack-level**, utilisés par plusieurs nœuds
  (`icons.js` par `nex_agent` et `nex_loader`, `render-source.js` par
  `nex_agent` et `nex_loader`) ;
- il porte aussi des modules **internes à `nexAgent`**, partagés seulement entre
  le shell et les ateliers Chat/Prompt/Code (`active-atelier.js`,
  `autoscroll.js`, `compaction.js`, `context-stats.js`, `markdown.js`,
  `message-nav.js`, `segments.js`, `session-state.js`, `thinking.js`) ;
- `workflow-images.js` est utilisé uniquement par `nex_loader` mais réside
  aussi dans `web/shared/`.

Cette organisation est issue de l'historique (PRD-029 puis PRD-036) et rend la
frontière entre « partagé entre nœuds du pack » et « partagé entre ateliers de
`nexAgent` » illisible. Les futurs modules génériques aux ateliers (ex.
`message-actions.js` de PRD-035) risquent d'aggraver le mélange.

Objectif unique : **réorganiser `custom_packs/nex/web/` selon une règle de
propriété explicite (pack-level vs nœud vs interne `nexAgent`), en déplaçant les
modules et en mettant à jour imports, tests et documentation, sans aucun
changement de comportement.**

## 2. Périmètre

### Inclus

1. **Déplacement des modules et mise à jour des imports (T01)**
   - Cible proposée :
     ```text
     custom_packs/nex/web/
     ├── assets/icons/              # pack-level (inchangé, PRD-036)
     ├── shared/                    # STRICTEMENT pack-level (≥ 2 nœuds)
     │   ├── icons.js
     │   └── render-source.js
     ├── nex_agent/
     │   ├── shared/                # interne nexAgent (shell + ateliers)
     │   │   ├── active-atelier.js
     │   │   ├── autoscroll.js
     │   │   ├── compaction.js
     │   │   ├── context-stats.js
     │   │   ├── markdown.js
     │   │   ├── message-nav.js
     │   │   ├── segments.js
     │   │   ├── session-state.js
     │   │   └── thinking.js
     │   ├── ateliers/
     │   ├── index.js
     │   ├── shell.js
     │   ├── atelier-template.js
     │   ├── selection-bar.js
     │   └── notifications.js
     └── nex_loader/
         ├── index.js
         └── workflow-images.js     # spécifique nex_loader
     ```
   - Règle de placement **souple** : un composant spécifique à un nœud vit dans
     le dossier de ce nœud (`<node>/` ou `<node>/shared/` s'il est partagé entre
     plusieurs ateliers/écrans du nœud) ; dès qu'un composant devient utile à
     plusieurs nœuds, il migre dans `web/shared/` (pack-level). Aucun composant
     spécifique à un seul nœud ne reste dans `web/shared/`.
   - Mettre à jour tous les imports relatifs des consommateurs et des helpers
     de tests (`nex_agent/index.js`, `atelier-template.js`, `selection-bar.js`,
     `ateliers/chat.js`, `ateliers/code.js`, `nex_loader/index.js`, tests Node
     et harnais headless).
   - Conserver `assets/icons/` et `web/shared/icons.js` à leur place actuelle
     (pack-level, PRD-036) ; aucun changement de nom d'API ni de comportement.

2. **Garde-fous, documentation, runtime, gates et validation IRL (T02)**
   - Ajouter un test statique `test_nex_web_structure.py` : liste autorisée
     dans `web/shared/` (`icons.js`, `render-source.js` uniquement), présence
     des modules attendus dans `nex_agent/shared/`, absence des anciens
     chemins, `workflow-images.js` uniquement dans `nex_loader/`, résolution
     des imports relatifs (chaque import cible un fichier existant) et
     interdiction de réintroduire un module `nexAgent` dans `web/shared/`.
   - Adapter tous les tests statiques/Node/headless qui référencent les
     anciens chemins (`test_nex_agent_ui_*`, `test_nex_agent_*`,
     `test_nex_loader.py`, `test_nex_workflow_images.py`,
     `test_nex_render_source.py`, `nex_agent_*.test.mjs`, etc.) sans changer
     leurs assertions fonctionnelles.
   - Documentation : arborescence du `README.md` pack, références
     `nex_agent/README.md` et `nex_loader/README.md`, `web/shared/README.md`
     ou commentaire de règle, `CHANGELOG.md`, `STATUS.md`,
     `docs/prds/README.md`, PRD/tickets ; mettre à jour PRD-035 pour situer
     `message-actions.js` dans `web/nex_agent/shared/` (générique aux ateliers
     de `nexAgent`).
   - Runtime : `custom_packs/nex/` → `data/custom_nodes/nex/`, purge
     `__pycache__`, diff vide hors `__pycache__`.
   - Gates complètes : `custom_packs/tests`, `spaghui_app/tests`,
     `node --check`, `scripts/check_install.py --mode cuda --require-cuda`,
     lint brain ; recette headless/non-régression visuelle ; validation IRL
     utilisateur ; aucun push.

### Exclus (hors périmètre)

- Toute modification de comportement, de rendu, de classes CSS, d'API publique
  ou backend Python (`nex_agent/*.py`, routes, runtime, prompts).
- Renommage des modules, fusion/scission de modules, changement d'API des
  helpers existants (hors chemins d'import).
- Réorganisation du backend `custom_packs/nex/nex_agent/` (providers, tools,
  ateliers Python) ou du dossier `web/assets/icons/`.
- PRD-035 (actions de messages) : aucun code de PRD-035 dans ce PRD ; seule sa
  future localisation (`web/nex_agent/shared/message-actions.js`) est actée
  dans la documentation.
- Cœur SpaghUI, dépendances, build, push/PR amont.

## 3. Contraintes techniques

- 100 % `custom_packs/nex/web/` + `custom_packs/tests` + docs ; JS vanilla ES
  modules sans build, aucune dépendance.
- Serveur statique existant inchangé : `/nodes/<kind>/web/...` sert toujours
  la racine `custom_packs/nex/web/` ; les chemins relatifs `<node>/shared/...`
  fonctionnent sans route supplémentaire.
- Déplacements via `git mv` pour préserver l'historique ; aucun contenu de
  module modifié sauf commentaires d'en-tête devenus faux (chemins de doc).
- Aucune régression : tests existants adaptés uniquement sur les chemins
  d'import/fichiers, assertions fonctionnelles conservées ; tests headless
  identiques ; runtime recopié en fin de PRD.
- Gates de référence : `custom_packs/tests` (487 actuellement),
  `spaghui_app/tests` (183), `node --check` tous JS,
  `check_install.py --mode cuda --require-cuda`, lint brain 13 notes/0 erreur.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Créer un alias/barrel `web/shared/index.js` | différé | Imports explicites par fichier préférés (pas de build, pas de cycle). |
| Réorganiser aussi le backend Python `nex_agent/` | différé | PRD séparé si besoin ; ici on traite la structure web. |
| Regrouper `nex_agent/shared/` en sous-dossiers (`ui/`, `chat/`, etc.) | différé | 9 modules plats restent lisibles ; à réévaluer à l'usage. |
| Promouvoir un helper `nex_agent/shared` en pack-level plus tard | différé | Se fera uniquement quand un second nœud le consomme (règle explicite). |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Règle de propriété | tranché (utilisateur) | Règle souple : composants spécifiques à un nœud dans le nœud (`<node>/` ou `<node>/shared/`) ; lorsqu'un composant devient utile à plusieurs nœuds, il migre vers `web/shared/`. Aucun composant mono-nœud dans `web/shared/`. | 2027-01-02 |
| 2 | Layout cible | tranché (utilisateur) | `web/shared/` = `icons.js`, `render-source.js` ; `web/nex_agent/shared/` = 9 modules internes nexAgent listés §2 ; `workflow-images.js` → `web/nex_loader/workflow-images.js` ; `assets/icons/` inchangé. | 2027-01-02 |
| 3 | Nature du changement | tranché (utilisateur) | Refactor pur : déplacement fichiers + imports + tests/docs, zéro changement de comportement/rendu/API/backend. | 2027-01-02 |
| 4 | PRD-035 / `message-actions.js` | tranché (utilisateur) | Module générique aux ateliers mais interne à `nexAgent` : ira dans `web/nex_agent/shared/message-actions.js` (pas `web/shared/`). | 2027-01-02 |
| 5 | Mode d'exécution | tranché (utilisateur) | Mode autonome accordé ; exécution T01→T02, arrêt au dernier ticket et validation IRL remise. | 2027-01-02 |

**Points bloquants avant exécution** : aucun (PRD validé le 2027-01-02).
**Non bloquants** : emplacement `workflow-images.js` directement dans
`nex_loader/` vs `nex_loader/shared/`.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Déplacer les modules et mettre à jour les imports/tests](tickets/TICKET-01-deplacer-modules-imports.md) | — | validé (`c766be9`) |
| T02 | [Garde-fous structure, docs, runtime, gates et validation IRL](tickets/TICKET-02-garde-fous-docs-irl.md) | T01 | validé (commit T02) |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2027-01-02).
- [x] Tous les tickets validés (T01 `c766be9`, T02 commit docs/runtime).
- [x] Arborescence cible effective, aucun module nexAgent dans `web/shared/`,
      `workflow-images.js` dans `nex_loader/`, imports résolus.
- [x] Aucun changement fonctionnel/visuel (tests existants + headless).
- [x] Gates complètes au vert : `custom_packs/tests` **493/493**,
      `spaghui_app/tests` **183/183**, `node --check`, `check_install.py --mode
      cuda --require-cuda`, lint brain 13 notes/0 erreur.
- [x] Docs/`STATUS.md`/`CHANGELOG.md`/runtime à jour ; **validation IRL
      utilisateur OK le 2027-01-02** (« Pas de regression de mon côté.
      Validé. ») ; push/PR : accord explicite requis (non effectué).

## 7. Validation et clôture

Implémentation livrée le 2027-01-02 en mode autonome (T01→T02) : modules
déplacés (`web/shared/` pack-level, `web/nex_agent/shared/` interne, loader
`workflow-images.js`), imports/tests/docs alignés, garde-fou
`test_nex_web_structure.py`, runtime recopié, gates 493/493 + 183/183 +
`node --check` + `check_install --mode cuda --require-cuda` + lint brain OK.
### Validation IRL (2027-01-02)

Validation IRL utilisateur **OK** (« Pas de regression de mon côté. Validé. »)
après redémarrage/rechargement : aucune régression visuelle ou fonctionnelle
constatée. Commits : T01 `c766be9`, T02 `73383fb`. Push `origin` volontairement
différé (accord explicite requis).
