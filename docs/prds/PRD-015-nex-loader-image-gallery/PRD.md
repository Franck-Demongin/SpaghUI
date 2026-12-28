# PRD-015 — `nexLoader` : galerie d'images du workflow (fenêtre modale, entrées + previews)

- Référence : PRD-015
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé
- Date d'ouverture : 2026-12-28
- Validé par l'utilisateur le : 2026-12-28 (décisions ETUDE-002 + consigne
  « Go PRD-015 mode autonome »)
- Branche : aucune PR — implémentation locale directe sur `main` (précédent
  pack `nex`)
- Point de reprise global : `STATUS.md` (racine du dépôt)

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-015/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2026-12-28 ; tickets
> exécutés en mode autonome (consigne explicite), arrêt au dernier ticket et
> remise de la main pour validation IRL.

## 1. Contexte et objectif

ETUDE-002 (validée le 2026-12-28) a montré qu'on peut référencer sans modifier
le cœur les images utiles d'un workflow : assets des nœuds Load Image
(`source`) et `nex_loader`, et previews en cache des nœuds `editor="preview"`.
Les sélections actuelles (dernier rendu PRD-014, fichier PRD-013) ne permettent
pas de choisir dans un workflow multi-passes parmi plusieurs entrées et
plusieurs nœuds de prévisualisation.

Objectif : ajouter dans `nex_loader` une **fenêtre modale « Galerie d'images »**
(icône style image, tooltip/`aria-label`) listant en vignettes les **entrées**
Load Image + `nex_loader` et les **previews** du workflow actif ; un clic
sélectionne l'image comme `source` du nœud. Aucun nouveau nœud, aucune
modification du cœur, aucune route serveur : inventaire client-only.

## 2. Périmètre

### Inclus

1. **Bouton-icône galerie** dans le panneau `nex_loader` (T01) :
   - icône SVG inline style cœur (24×24, stroke 1.7, `currentColor`) représentant
     une image/galerie, **sans label**, avec tooltip/`aria-label`
     (« Voir la galerie d'images ») ;
   - à côté des boutons-icônes existants (upload navigateur, dernier rendu) ;
     clic aperçu/upload/dernier rendu inchangés.
2. **Fenêtre modale « Galerie d'images »** (T01) :
   - modale/popover (fond assombri, fermeture Échap / clic fond / bouton ×),
     ouverte depuis le bouton-icône ; scrollable, vignettes en grille ;
   - **Entrées** : images référencées par les nœuds Load Image (`source`,
     params `asset`/`label`) et `nex_loader` (`source`/`label`) de l'onglet
     actif ; hash + label, **dédupliquées par hash** ; `demo` inclus s'il est
     référencé (une seule fois) ; vignette `/api/assets/<hash>/preview` ou
     `/demo.png` ; badge provenance (Load Image / nexLoader) ; placeholder si
     asset manquant ;
   - **Rendus** : images en cache des nœuds de l'onglet actif dont
     `definitions[type].editor === "preview"` (`output`, `auto_cached_preview`,
     custom équivalents) ; vignette `/api/previews/<cacheId>/<node>/thumbnail?index=-1`
     (fetch pour détecter existence + en-têtes), **batch = dernière frame +
     badge `N` images** ; nom du nœud + id court ; placeholder si cache absent ;
     aucun audio/comparaison/texte/masque en v1 ;
   - **Sélection** : clic sur une entrée → `context.setParams({source: hash,
     label: label d'origine})` ; clic sur un rendu → import du rendu en asset
     via `uploadRenderAsset` (image pleine résolution
     `/api/previews/.../image?index=-1` → `POST /api/assets`) puis
     `setParams({source: hash, label: "rendu-<nœud>.png"})` (dédup si conflit
     de nom) ; surbrillance de la source courante ; fermeture de la modale ;
     `undo` respecté ; garde `busy`/`disposed`, erreurs explicites ;
   - **Rafraîchissement** : à l'ouverture, bouton refresh, et poll léger pendant
     que la modale est ouverte (signature workflow/previews) pour refléter la
     fin d'un run/changement d'onglet ; cache-bust ; `loading`/fetch limité aux
     images listées (≤ 100 nœuds) ; nettoyage timers/listeners/URLs blob dans
     `onDispose` et fermeture.
3. **Inventaire partagé testable** (T01) :
   - module `custom_packs/nex/web/shared/workflow-images.js` (ou équivalent)
     exportant la collecte pure `collectWorkflowImages(root, definitions, ...)`
     (entrées dédupliquées + previews ordonnées) et helpers de libellé/sanitize ;
   - tests statiques + tests Node (comportement) : `source` + `nex_loader`,
     dédup par hash, `demo` une fois, valeurs invalides ignorées, previews
     `editor="preview"` uniquement, ids qualifiés de clusters, libellés.
4. **Documentation, brain, runtime et validation IRL** (T02) :
   - README `nex_loader` (galerie : icône, modale, sections, sélection,
     limites), `examples/icons.html` (ajout de l'icône galerie) ;
   - `brain/notes/nex-loader.md` (+ `INDEX.md`, `LOG.md`, `lint.py`) ;
   - `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md` ;
   - runtime recopié dans `data/custom_nodes/nex/` ; gates (pack, cœur, JS,
     `check_install.py`, lint brain) et validation IRL : workflow multi-passes
     avec 2 entrées (Load Image + nex_loader), plusieurs previews dont batch et
     cluster imbriqué, ouverture de la galerie, sélection entrée et rendu,
     labels/source/undo, états manquants, refresh après run/onglet, clic
     aperçu/upload/dernier rendu et `nexAgent` inchangés.

### Exclus (hors périmètre)

- Nouveau nœud custom (la galerie est une fonctionnalité de `nex_loader`).
- Modification du cœur SpaghUI (`app.js`, `node-extensions.js`, routes,
  `preview_cache.py`, `run-results.js`) ou route pack : inventaire client-only.
- Images d'entrée autres que Load Image/`nex_loader` (dossiers, vidéo/audio),
  `save_image`/`data/outputs`, images intermédiaires non persistées, historique
  multi-runs, masques/comparaisons/audio/texte ; asset manager global.
- Nouvelle dépendance, build JS, icône externe/CDN.

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/` (web `nex_loader`, module partagé, tests,
  docs) ; JS vanilla ES modules, aucune dépendance, offline.
- Inventaire client-only : globals cœur existants (`workflow()`, `graphNodes`,
  `definitions`, `activeTab`) + routes existantes `/api/assets/...` et
  `/api/previews/...` ; aucun changement cœur/backend.
- Ne pas casser PRD-011/013/014 : `web/shared/render-source.js`, boutons-icônes
  upload + dernier rendu, clic aperçu, drag-drop, MCP `source`, menu contextuel,
  MaskPro.
- Limites/qualité : `loading`/fetch lazy et bornés, 100 nœuds max, pas de fuite
  de blob URLs/interval/listeners ; accessibilité (rôle dialog, focus, Échap,
  aria-labels, boutons focusables) ; styles sombres cohérents.
- Tests sans navigateur/GPU/réseau : tests Node du helper d'inventaire + checks
  statiques JS + `node --check` ; validation IRL manuelle (redémarrage SpaghUI
  à la charge de l'utilisateur).
- Gates : `.venv/bin/python -m unittest discover -s custom_packs/tests`,
  `.venv/bin/python -m unittest discover -s spaghui_app/tests`,
  `node --check` des JS modifiés,
  `check_install.py --mode cuda --require-cuda` (ou `--mode cpu`),
  `index.py` + `lint.py` si `brain/` modifié.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Galerie partagée avec `nex_agent` (pièces jointes) | reporté | réutiliser le helper plus tard |
| Nœud `nex_gallery` autonome | écarté v1 | décision utilisateur : pas de nouveau nœud |
| Images intermédiaires non preview / `save_image` / historique runs | écarté v1 | nécessite un chantier runtime/cœur |
| Masques, comparaisons, audio | reporté | v1 centrée images |
| Route pack de listing du cache | écarté v1 | client-only validé ; à reconsidérer si besoin |
| Recherche/filtre dans la galerie | reporté | v1 simple grille scrollable |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision | Date |
|---|---|---|---|---|
| 1 | Forme UI | tranché (utilisateur, ETUDE-002) | Fenêtre modale/popover dans `nex_loader`, pas de nouveau nœud. | 2026-12-28 |
| 2 | Périmètre images | tranché (utilisateur, ETUDE-002) | Load Image (`source`) + `nex_loader` + previews en cache (`editor="preview"`) de l'onglet actif uniquement ; reste exclu. | 2026-12-28 |
| 3 | Inventaire | tranché (utilisateur, ETUDE-002) | Client-only (globals + routes existantes), pas de route pack/cœur. | 2026-12-28 |
| 4 | Vignettes / batch | tranché (ETUDE-002) | `/api/assets/<hash>/preview` ; `/api/previews/<cacheId>/<id>/thumbnail?index=-1` ; batch dernière frame + badge compteur. | 2026-12-28 |
| 5 | Libellés | tranché (ETUDE-002) | Label d'origine pour entrées ; `rendu-<nœud>.png` (dédup si conflit) pour previews. | 2026-12-28 |
| 6 | Rafraîchissement | tranché (ETUDE-002) | Ouverture + changement d'onglet/fin de run + bouton refresh ; cache-bust ; lazy/borné. | 2026-12-28 |
| 7 | Icône du bouton | tranché (utilisateur) | Icône SVG inline style cœur « image/galerie », sans label, tooltip/`aria-label` « Voir la galerie d'images ». | 2026-12-28 |
| 8 | `demo` | tranché (ETUDE-002) | Inclus s'il est référencé, une seule fois. | 2026-12-28 |
| 9 | Branche | tranché | Implémentation locale directe sur `main` sans PR. | 2026-12-28 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Inventaire images, icône galerie et fenêtre modale](tickets/TICKET-01-galerie-modale.md) | — | validé |
| T02 | [Documentation, brain, runtime et validation IRL](tickets/TICKET-02-docs-brain-runtime-irl.md) | T01 | validé |

### Vérification finale du PRD

- [x] Tous les tickets validés (gate au vert, commit référencé).
- [x] Critères de réussite observés (tests + IRL) : bouton-icône galerie ouvre
      la modale, entrées Load Image + `nex_loader` dédupliquées et rendus
      previews en cache avec vignettes/badges/placeholders ; clic entrée ou
      rendu met à jour `source`/`label` (upload asset pour un rendu), source
      courante surlignée, modale fermée, undo OK ; refresh après run/onglet ;
      boutons existants et `nexAgent` inchangés ; grille `flex-wrap` unique
      (largeur de carte fixe calculée, hauteur 2–3 rangées + gaps, alignement
      en haut) validée IRL.
- [x] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, README, brain,
      PRD/tickets, catalogue d'icônes).
- [x] Aucun push sans accord explicite.

## 7. Validation et clôture

Validé et terminé le 2026-12-28 : T01–T02 livrés (module
`web/shared/workflow-images.js`, icône galerie + modale dans `nex_loader`,
entrées Load Image/`nex_loader` + previews en cache, sélection/import,
refresh/cleanup, grille flex unique à largeur fixe calculée, hauteur 2–3
rangées, alignement haut, docs/brain/catalogue/icône/runtime). Gates vertes
(pack 177/177, cœur 168/168, `node --check` OK, `check_install.py --mode cuda
--require-cuda` OK, lint brain 12 notes / 0 erreur). Validation IRL utilisateur
confirmée le 2026-12-28. Commits : `15e11ea` (PRD), `2c109b8` (T01), `9d5c776`
(T02 préparation), `037fdbf`, `defe6f5`, `923c0e3`, `fe6cb2e` (ajustements UI
flex/hauteur/alignement), commit de clôture (T02). Aucun push.
