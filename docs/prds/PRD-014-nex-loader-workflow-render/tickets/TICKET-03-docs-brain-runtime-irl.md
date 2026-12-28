# TICKET-03 — Documentation, brain, runtime et validation IRL

- PRD : PRD-014-nex-loader-workflow-render
- Statut : en cours
- Dépend de : TICKET-02
- Dernière maj : 2026-12-28

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-014.

## Objectif (atomique)

Le bouton « Dernier rendu » de `nexLoader` et le module partagé sont
documentés (README, brain, CHANGELOG, STATUS), recopiés dans le runtime et
validés IRL avant clôture du PRD-014.

## Périmètre

- `custom_packs/nex/nex_loader/README.md` : bouton « Dernier rendu », règle de
  sélection (PRD-011), limite sans nœud d'aperçu/run image, import asset/label
  `rendu.png`.
- `custom_packs/nex/nex_agent/README.md` : mention du module partagé
  `web/shared/render-source.js` si utile (comportement PRD-011 inchangé).
- `brain/notes/nex-loader.md` : bouton dernier rendu + module partagé ; index
  brain régénéré, entrée `LOG.md`, `lint.py` au vert.
- `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md`.
- Runtime : copier `custom_packs/nex/` vers `data/custom_nodes/nex/` (inclut
  `web/shared/`), sans redémarrer SpaghUI.
- Gates : unittest pack + cœur, `node --check` des JS modifiés,
  `check_install.py --mode cuda --require-cuda` (ou `--mode cpu`), lint brain.
- Validation IRL utilisateur après redémarrage : workflow avec nœud d'aperçu
  exécuté → bouton `nexLoader` « Dernier rendu » actif ; clic → rendu chargé
  (aperçu/nom/dimensions/`source`), réutilisable MaskPro/KSampler ; sans
  rendu → désactivé avec titre ; autre onglet ignoré ; run suivant met à jour ;
  rechargement avec previews en cache ; `nexAgent` « Ajouter le rendu » sans
  régression.
- Clôture T03/PRD-014 et mise à jour `STATUS.md`.

Hors périmètre : code JS (T01/T02), cœur SpaghUI, nouveau backend.

## Plan d'attaque

- Étapes :
  1. Mettre à jour README/brain (index/log/lint).
  2. Copier le runtime, lancer les gates.
  3. Annoncer le protocole IRL borné, consigner les preuves et clôturer.
- Vérification prévue : gates vertes + IRL utilisateur documenté dans le
  ticket/PRD.

## Critères d'acceptation

- [x] PRD-014 validé (2026-12-28) avant exécution.
- [x] Docs et brain à jour ; runtime recopié ; gates vertes.
- [ ] IRL validé : rendu chargé dans `nexLoader`, relance édition possible,
      états désactivé/autre onglet/mise à jour du run suivante corrects,
      `nexAgent` sans régression.
- [ ] Traces (`STATUS.md`, `CHANGELOG.md`, PRD/tickets) et commits référencés
      `[PRD-014/TICKET-03]`.

## Notes / décisions

Préparation livrée : README `nex_loader` (bouton « Dernier rendu », règle
partagée, limites) + README `nex_agent` (mention module partagé) ;
`brain/notes/nex-loader.md` actualisé (bouton dernier rendu + module partagé
`web/shared/render-source.js`), `brain/INDEX.md` régénéré et entrée `revise`
dans `brain/LOG.md` ; `CHANGELOG.md` mis à jour ; runtime recopié dans
`data/custom_nodes/nex/` (inclut `web/shared/`). Gates : pack 175/175, cœur
168/168, `node --check` des 3 JS OK, `check_install.py --mode cuda
--require-cuda` OK, lint brain 12 notes / 0 erreur.

**En attente IRL utilisateur** (redémarrage SpaghUI requis) :
1. Lancer un workflow avec nœud d'aperçu produisant une image → le bouton-icône
   « dernier rendu » (icône « Ouvrir un cluster », sans label) de `nexLoader`
   devient actif ; cliquer → aperçu, nom (`rendu.png`), dimensions et `source`
   (hash) se mettent à jour ; cliquer à nouveau → « déjà chargé ».
2. Relancer un travail d'édition sur cette image (MaskPro/KSampler).
3. Sans rendu (ou avant run) → bouton-icône désactivé avec tooltip explicite ;
   rendu d'un autre onglet ignoré ; un run suivant met à jour le rendu chargé.
4. Bouton-icône « Upload depuis le navigateur » (sans label) → sélecteur natif
   (comportement du clic sur l'aperçu conservé).
5. Recharger SpaghUI/onglet avec previews en cache → le bouton reste
   fonctionnel ; vérifier « Ajouter le rendu » de `nexAgent` sans régression.
