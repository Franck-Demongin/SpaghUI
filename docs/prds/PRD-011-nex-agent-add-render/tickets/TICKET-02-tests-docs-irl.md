# TICKET-02 — Tests, documentation, runtime et validation IRL

- PRD : PRD-011-nex-agent-add-render
- Statut : validé
- Dépend de : TICKET-01
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter avant validation du PRD-011.

## Objectif (atomique)

Le bouton « Ajouter le rendu » est documenté, recopié dans le runtime et validé
par les gates/smoke puis l'IRL utilisateur avant clôture.

## Périmètre

- Tests : tests statiques/headless complets (rendu présent/absent, preview
  blob/cache, viewer fallback, retrait, limite 4, modèle non vision, envoi avec
  message et historique, absence de fuite d'intervalle).
- Docs : README `nex_agent`, `pack`, CHANGELOG, STATUS, PRD/tickets,
  `docs/prds/README.md`.
- Runtime : copier `custom_packs/nex/` vers `data/custom_nodes/nex/` sans
  redémarrer ni gérer le serveur SpaghUI (à la charge de l'utilisateur).
- Gates : unittest pack + cœur, JS check, `check_install.py` ; smoke/IRL
  utilisateur après redémarrage.
- Clôture T02/PRD-011 après validation IRL explicite.

Hors périmètre : modifications cœur, nouveau backend, capture `save_image`.

## Plan d'attaque

- Étapes :
  1. Compléter tests et docs.
  2. Copier le runtime, lancer gates.
  3. Attendre redémarrage/IRL utilisateur ; consigner et clôturer.
- Vérification prévue : gates + smoke + IRL.

## Critères d'acceptation

- [x] PRD validé et tickets vérifiés (date).
- [x] Tests/gates verts ; docs/runtime à jour.
- [x] IRL utilisateur : lancer un workflow, ouvrir nexAgent, cliquer
      « Ajouter le rendu », vérifier vignette/envoi/historique ; cas sans rendu
      et autre onglet.
- [x] Commit `[PRD-011/TICKET-02]` et clôture PRD.

## Notes / décisions

Tests statiques/JS et docs/CHANGELOG/README/STATUS faits, runtime JS copié ; gates vertes (147 tests pack, 168 tests cœur, JS OK, `check_install.py --mode cuda --require-cuda` OK). Validation IRL utilisateur confirmée le 2026-12-27 (« ça marche très bien ») ; T02/PRD-011 clôturés.
