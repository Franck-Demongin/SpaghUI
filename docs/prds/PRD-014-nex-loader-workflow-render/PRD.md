# PRD-014 — `nexLoader` : charger le dernier rendu du workflow (module partagé avec `nexAgent`)

- Référence : PRD-014
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé
- Date d'ouverture : 2026-12-28
- Validé par l'utilisateur le : 2026-12-28
- Branche : aucune PR — implémentation locale directe sur `main` (précédent
  pack `nex`)
- Point de reprise global : `STATUS.md` (racine du dépôt)

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-014/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2026-12-28. Les
> tickets restent `à faire` jusqu'à leur exécution.

## 1. Contexte et objectif

`nexLoader` charge une image depuis le store d'assets (`source`, ou
`"demo"`), via le sélecteur natif navigateur/OS (PRD-013) ou le glisser-déposer.
Pour relancer un travail d'édition sur l'image qui vient d'être générée par le
workflow, il faut aujourd'hui l'exporter/la retrouver manuellement.

Or `nexAgent` dispose déjà depuis PRD-011 d'une détection déterministe du
**dernier rendu image du workflow actif** (`currentRender`) et d'un flux
d'import vers `POST /api/assets` (`fetch` du blob/URL, validation image non
vide, upload octet-stream). Ce rendu est **côté éditeur** : SpaghUI n'a pas de
« prompt » à la ComfyUI ; le dernier résultat image est publié dans
`activeTab.previews` (nœuds `editor="preview"`) et `activeTab.viewer` (image
affichée), avec un cache `/api/previews/<cacheId>/<node>/…` restauré au
rechargement de l'onglet. Il n'est pas écrit dans le JSON du workflow.

Objectif : ajouter dans le panneau `nexLoader` un bouton pour charger ce
dernier rendu comme `source` du nœud (asset normal dans `data/assets`, hash
dans `source`, `label` caché mis à jour), et **factoriser la détection/import
du rendu dans un module partagé** avec `nexAgent` (option A validée par
l'utilisateur : réutilisation pertinente ici).

Faits observés :

- `custom_packs/nex/web/nex_agent/index.js` : `currentEditorTab()` et
  `currentRender(state)` sélectionnent l'image du dernier rendu de l'onglet
  actif (ids du graphe courant via `context.getGraphSnapshot()`, entrées image
  de `tab.previews` hors comparaison/audio/valeur/empty, priorité au
  `tab.viewer`, fallback viewer, sinon dernière preview image) ; puis
  `addRenderAttachment()` fetch le blob, le valide et le POST vers
  `/api/assets`.
- `custom_packs/nex/web/nex_loader/index.js` : bouton/aperçu, input file natif
  (PRD-013), `upload(file)` → `POST /api/assets` →
  `context.setParams({source, label})` ; `context.onDispose` disponible pour
  nettoyer un timer ; `context.cacheId`/`getGraphSnapshot()` disponibles comme
  dans `nex_agent`.
- Le serveur sert les fichiers du dossier `custom_packs/nex/web/` sous
  `/nodes/<kind>/web/<chemin>` (sous-dossiers autorisés, types `.js` etc.) :
  un module `web/shared/render-source.js` peut être importé en relatif par
  `nex_loader/index.js` et `nex_agent/index.js`.
- `nex_loader` n'a ni `editor="preview"` ni de rendu propre dans
  `activeTab.previews` : le rendu provient des nœuds d'aperçu du graphe (même
  règle que PRD-011) ; sans nœud d'aperçu ou sans run image, aucun rendu
  accessible.

## 2. Périmètre

### Inclus

1. **Module partagé `web/shared/render-source.js`** (T01) :
   - extraire la logique PRD-011 sans changement de comportement :
     `currentEditorTab()`, `currentRender(context)` (mêmes règles : onglet
     actif, `cacheId` vérifié, ids du graphe courant, filtres image,
     préférence viewer, fallback viewer/dernière preview) et le flux
     fetch/validation/upload du rendu vers `/api/assets` (même validation
     image non vide/MIME, mêmes messages d'erreur ou messages partagés
     cohérents) ;
   - `nexAgent` importe ce module et retire ses copies locales ; il conserve
     ses spécificités : `nextRenderLabel` (`rendu.png`/`rendu-<n>.png`),
     déduplication par asset, pièces jointes, statuts de la modale,
     `startRenderPolling` ;
   - tests statiques `nex_agent` mis à jour (le helper vit dans le module
     partagé) ; non-régression PRD-011.
2. **Bouton « Dernier rendu » dans `nexLoader`** (T02) :
   - bouton compact visible dans le panneau du nœud (sous l'aperçu, à côté des
     dimensions/statut) ; **désactivé** avec titre explicite (« Aucun rendu
     image disponible — lancez le workflow ») quand `currentRender` ne renvoie
     rien ; actif dès qu'un rendu image du dernier run de l'onglet actif est
     disponible ;
   - clic → `currentRender` → fetch/validation/upload vers `POST /api/assets`
     → `context.setParams({source: asset, label: "rendu.png"})` (hash dans
     `source`, asset normal dans `data/assets`, réutilisable MaskPro/KSampler/
     MCP) ;
   - si le hash est déjà le `source` courant : feedback « déjà chargé » sans
     réécriture inutile ; pendant l'import bouton désactivé + statut
     (« Importing render… ») ; erreur explicite si rendu expiré/vide/non
     image, `source` inchangé ;
   - mise à jour de l'état actif pendant que le panneau est affiché (poll léger
     ~700 ms, comme la modale PRD-011, ou événement équivalent), nettoyé dans
     `context.onDispose` + garde `disposed` ; aucun timer orphelin ;
   - drag-drop, sélecteur natif, menu contextuel (Copy/Open/MaskPro), aperçu/
     dimensions, MCP `source` et champs du nœud inchangés.
3. **Tests statiques et vérification JS** (T01/T02) :
   - tests statiques du module partagé (règles de sélection, viewer/fallback,
     filtres comparaison/audio/valeur/empty, `cacheId`, fetch/validation/
     upload) ;
   - tests statiques `nexAgent` mis à jour (import du module partagé,
     comportement PRD-011 conservé) et `nexLoader` (bouton, disabled/titre,
     `currentRender`, upload asset, `setParams({source, label})`,
     déduplication, poll nettoyé, pas de `/api/assets/pick`) ;
   - `node --check` des trois fichiers JS.
4. **Documentation, brain, runtime et validation IRL** (T03) :
   - README `nex_loader` (bouton « Dernier rendu », règle de sélection, limite
     sans aperçu), README `nex_agent` si mention du helper partagé ;
   - `brain/notes/nex-loader.md` (bouton dernier rendu + module partagé), index
     brain + `LOG.md` + lint ;
   - `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md` ;
   - runtime recopié dans `data/custom_nodes/nex/` (inclut `web/shared/`) ;
   - gates (pack, cœur, JS, `check_install.py`, lint brain) et validation IRL
     (workflow avec nœud d'aperçu → bouton actif → clic charge le rendu dans
     `nexLoader`, aperçu/nom/dimensions/`source` à jour, relance édition via
     MaskPro/KSampler ; sans rendu → désactivé ; autre onglet ignoré ; run
     suivant met à jour ; rechargement avec previews en cache).

### Exclus (hors périmètre)

- Modification du cœur SpaghUI (`activeTab`, `run-results.js`, preview cache,
  `POST /api/assets`), nouveau endpoint backend, écriture du rendu dans le JSON
  du workflow ou dans une nouvelle sortie du nœud.
- Sélection manuelle parmi plusieurs rendus (v1 = règle déterministe PRD-011) ;
  capture des nœuds `save_image` sans preview ; historique de rendus ; rendu
  automatique à l'ouverture du workflow (le clic reste explicite).
- Refonte du panneau `nexLoader`, changement des champs/sorties/MCP ou du code
  Python `nex_loader`, modification du flux drag-drop/sélecteur natif.
- Réutilisation du helper partagé par d'autres extensions que `nex_agent` et
  `nex_loader`.

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/` (web partagé, `nex_agent`, `nex_loader`,
  tests, docs) ; JS vanilla ES modules sans build ; aucune dépendance ajoutée.
- Le module partagé doit rester importable depuis les URLs `/nodes/<kind>/web/`
  (chemin relatif `../shared/render-source.js` vérifié côté serveur : le
  serveur sert tout le dossier `web/` du pack avec sous-dossiers).
- Aucun changement de comportement PRD-011 pour `nexAgent` (mêmes règles de
  sélection, mêmes labels `rendu.png`/`rendu-<n>.png`, même déduplication,
  mêmes statuts) ; tests de non-régression statiques.
- Le rendu importé devient un asset normal (`POST /api/assets` octet-stream) ;
  aucun base64 dans le workflow/sessions ; pas de duplication du cache preview.
- Timers nettoyés via `context.onDispose` ; garde `disposed` dans toutes les
  callbacks asynchrones ; pas de fuite d'URL/blob.
- Tests sans navigateur/GPU/réseau : checks statiques + `node --check` ;
  validation IRL manuelle (redémarrage SpaghUI à la charge de l'utilisateur).
- Gates : `.venv/bin/python -m unittest discover -s custom_packs/tests`,
  `.venv/bin/python -m unittest discover -s spaghui_app/tests`,
  `node --check` des JS modifiés,
  `check_install.py --mode cuda --require-cuda` (ou `--mode cpu`),
  `index.py` + `lint.py` si `brain/` modifié.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Sélection manuelle parmi plusieurs rendus/previews | écarté v1 | règle déterministe PRD-011 (viewer prioritaire puis dernière preview) |
| Rendu automatique au chargement de l'outil ou du workflow | écarté v1 | clic explicite, pas de surprise sur `source`/undo |
| Capture des sorties `save_image` sans preview | écarté v1 | limite PRD-011, nécessite un accès serveur aux outputs |
| Historique des N derniers rendus | écarté v1 | un seul « dernier rendu » |
| Helper partagé étendu à d'autres extensions / usages image | écarté v1 | limité à `nex_agent` + `nex_loader` |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Factorisation | tranché (utilisateur) | Option A : extraire la détection/import du rendu dans un module partagé `web/shared/render-source.js` utilisé par `nex_agent` et `nex_loader`. | 2026-12-28 |
| 2 | Emplacement/UI | tranché (PRD validé) | Bouton compact « Dernier rendu » dans le panneau `nexLoader` sous l'aperçu, désactivé + titre explicite sans rendu ; icône/texte simple sans refonte. | 2026-12-28 |
| 3 | Rendu cible | tranché (PRD validé) | Mêmes règles que PRD-011 : onglet/graphe actif uniquement, `tab.previews` image + `tab.viewer`, priorité viewer, fallback viewer/dernière preview, pas de comparaison/audio/valeur/empty ; aucun rendu d'un autre onglet. | 2026-12-28 |
| 4 | Libellé importé | tranché (PRD validé) | `rendu.png` dans `label` (comme `nexAgent`) ; `source` = hash asset ; déduplication si `source` déjà égal au hash (feedback « déjà chargé »). | 2026-12-28 |
| 5 | Rafraîchissement | tranché (PRD validé) | Poll léger ~700 ms pendant que le panneau est monté, nettoyé via `context.onDispose`, garde `disposed`. | 2026-12-28 |
| 6 | Erreurs/busy | tranché (PRD validé) | Pendant import : bouton désactivé + statut « Importing render… » ; rendu expiré/vide/non image → message explicite, `source` inchangé. | 2026-12-28 |
| 7 | Périmètre backend | tranché (PRD validé) | Aucun changement cœur/backend : fetch blob comme PRD-011 + `POST /api/assets` existant. | 2026-12-28 |
| 8 | Brain | tranché (PRD validé) | Mettre à jour `brain/notes/nex-loader.md` (+ index/LOG/lint). | 2026-12-28 |
| 9 | Branche | tranché (PRD validé) | Implémentation locale directe sur `main` sans PR (précédent pack `nex`). | 2026-12-28 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Module partagé de rendu (`web/shared`) et migration `nexAgent`](tickets/TICKET-01-shared-render-source.md) | — | validé |
| T02 | [`nexLoader` : bouton « Dernier rendu » (détection, import, poll)](tickets/TICKET-02-nex-loader-dernier-rendu.md) | T01 | validé |
| T03 | [Documentation, brain, runtime et validation IRL](tickets/TICKET-03-docs-brain-runtime-irl.md) | T02 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2026-12-28).
- [x] Tous les tickets validés (gate au vert, commit référencé).
- [x] Critères de réussite observés (tests statiques + IRL) : bouton
      « Dernier rendu » actif après un run image de l'onglet actif, clic →
      asset importé et `source`/`label`/aperçu/dimensions mis à jour, relance
      d'édition possible ; désactivé sans rendu ; autre onglet ignoré ;
      `nexAgent` PRD-011 sans régression ; docs/brain/runtime à jour. Ajustement
      UI final : deux boutons-icônes SVG sans label (upload navigateur + ouvrir
      un cluster pour le dernier rendu), tooltips/`aria-label`, clic aperçu
      conservé ; validé IRL (« Ça fonctionne et c'est un vrai plus ! »).
- [x] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, README
      `nex_loader`/`nex_agent`, `brain/notes/nex-loader.md`, PRD/tickets).
- [x] Merge vers la branche stable **après accord explicite** — sans objet :
      implémentation locale directe sur `main` (décision D6), aucun push.

## 7. Validation et clôture

Validé et terminé le 2026-12-28 : T01–T03 livrés (module partagé
`web/shared/render-source.js`, migration `nexAgent` sans régression, boutons-
icônes upload + dernier rendu dans `nexLoader`, détection/import/poll/
déduplication, docs/brain/runtime). Gates vertes (pack 175/175, cœur 168/168,
`node --check` des JS OK, `check_install.py --mode cuda --require-cuda` OK,
lint brain 12 notes / 0 erreur). Validation IRL utilisateur confirmée le
2026-12-28. Commits : `e035b22` (validation PRD), `2ad1ead` (T01), `03a2675`
(T02), `20bdf8a` (T03 préparation), `b04ba05` (boutons-icônes), `053857e`
(correctif SVG), commit de clôture (T03). Aucun push.
