# TICKET-03 — Documentation, brain, runtime et validation IRL

- PRD : PRD-014-nex-loader-workflow-render
- Statut : à faire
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

- [ ] PRD-014 validé (date) avant exécution.
- [ ] Docs et brain à jour ; runtime recopié ; gates vertes.
- [ ] IRL validé : rendu chargé dans `nexLoader`, relance édition possible,
      états désactivé/autre onglet/mise à jour du run suivante corrects,
      `nexAgent` sans régression.
- [ ] Traces (`STATUS.md`, `CHANGELOG.md`, PRD/tickets) et commits référencés
      `[PRD-014/TICKET-03]`.

## Notes / décisions

<!-- Journal de reprise : preuves IRL, résultats de gates, reste à faire. -->
