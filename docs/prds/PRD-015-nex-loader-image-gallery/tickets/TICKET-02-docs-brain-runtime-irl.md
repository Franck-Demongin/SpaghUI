# TICKET-02 — Documentation, brain, runtime et validation IRL

- PRD : PRD-015-nex-loader-image-gallery
- Statut : en cours
- Dépend de : TICKET-01
- Dernière maj : 2026-12-28

> **Prérequis (C-003)** : ne pas exécuter avant validation du PRD-015.

## Objectif (atomique)

La galerie d'images de `nex_loader` est documentée (README, brain, CHANGELOG,
STATUS, catalogue d'icônes), recopiée dans le runtime et validée IRL avant
clôture du PRD-015.

## Périmètre

- `custom_packs/nex/nex_loader/README.md` : bouton-icône galerie, contenu
  Entrées/Rendus, sélection et labels, limites (pas d'intermédiaires/`save_image`/
  audio/masques, client-only).
- `custom_packs/nex/examples/icons.html` : ajout de l'icône SVG galerie utilisée
  (source `nex_loader/index.js`).
- `brain/notes/nex-loader.md` : galerie d'images (modale, entrées + previews,
  module `workflow-images.js`) ; `brain/INDEX.md`, `brain/LOG.md`, `lint.py`.
- `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md`,
  `docs/etudes/ETUDE-002...` (suite PRD-015).
- Runtime : copier `custom_packs/nex/` vers `data/custom_nodes/nex/`.
- Gates : unittest pack + cœur, `node --check` des JS modifiés,
  `check_install.py --mode cuda --require-cuda` (ou `--mode cpu`), lint brain.
- Validation IRL utilisateur après redémarrage : workflow multi-passes avec
  2 entrées (Load Image + nex_loader) et plusieurs previews dont batch et
  cluster imbriqué ; ouverture galerie (icône image/tooltip), vignettes
  entrées/rendus, dédup/`demo`/placeholders, sélection entrée puis rendu
  (source/label/aperçu/dimensions/undo), surbrillance, batch badge, refresh
  après run/changement d'onglet, fermeture Échap/fond/×, clic aperçu/upload/
  dernier rendu et `nexAgent` inchangés.
- Clôture T02/PRD-015 et mise à jour `STATUS.md`.

Hors périmètre : code JS (T01), cœur SpaghUI, route pack, nouveau nœud.

## Plan d'attaque

- Étapes :
  1. Mettre à jour README, catalogue d'icônes et brain (index/log/lint).
  2. Copier le runtime, lancer les gates.
  3. Annoncer le protocole IRL borné, consigner les preuves et clôturer.
- Vérification prévue : gates vertes + IRL utilisateur documenté dans le
  ticket/PRD.

## Critères d'acceptation

- [x] PRD-015 validé (2026-12-28) avant exécution.
- [x] Docs/brain/catalogue à jour ; runtime recopié ; gates vertes.
- [ ] IRL validé : galerie conforme (entrées + previews, sélection, refresh,
      états manquants, non-régression PRD-011/013/014 et `nexAgent`).
- [ ] Traces (`STATUS.md`, `CHANGELOG.md`, PRD/tickets) et commits référencés
      `[PRD-015/TICKET-02]`.

## Notes / décisions

Préparation livrée : README `nex_loader` (galerie : icône, modale, sections,
sélection, limites), catalogue `examples/icons.html` (icône galerie),
`brain/notes/nex-loader.md` actualisé (galerie PRD-015 + `workflow-images.js`),
`brain/INDEX.md`/`LOG.md`/lint, `CHANGELOG.md` ; runtime recopié dans
`data/custom_nodes/nex/`. Gates : pack 177/177, cœur 168/168, `node --check`
OK, `check_install.py --mode cuda --require-cuda` OK, lint brain 12 notes /
0 erreur.

**En attente IRL utilisateur** (redémarrage SpaghUI requis) :
1. Workflow multi-passes avec 2 entrées (Load Image + nexLoader) et plusieurs
   previews dont batch et cluster imbriqué → clic sur l'icône galerie de
   `nexLoader` (tooltip « Voir la galerie d'images ») ; vérifier sections
   Entrées/Rendus, dédup, `demo`, vignettes, badge compteur batch, placeholders.
2. Cliquer une entrée → `source`/`label`/aperçu/dimensions mis à jour ;
   rouvrir et cliquer un rendu → import asset + `rendu-<nœud>.png` +
   surbrillance/fermeture/undo.
3. Rafraîchir après un nouveau run et changer d'onglet (la galerie suit
   l'onglet actif) ; fermer par Échap/fond/× ; vérifier clic aperçu, upload,
   dernier rendu et `nexAgent` inchangés.
