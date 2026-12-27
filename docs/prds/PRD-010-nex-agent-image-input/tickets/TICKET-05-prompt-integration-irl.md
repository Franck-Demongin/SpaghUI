# TICKET-05 — Prompt image, documentation, runtime et validation IRL

- PRD : PRD-010-nex-agent-image-input
- Statut : validé
- Dépend de : TICKET-01, TICKET-02, TICKET-04, TICKET-03
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter avant validation du PRD-010.

## Objectif (atomique)

La règle image est intégrée au socle de prompt anglais, le pack est documenté,
copié dans le runtime et validé par smoke puis IRL.

## Périmètre

- `prompts/system/agent.md` : consigne anglaise sur les images jointes
  (contexte visuel, utiliser l'image la plus récente pour une édition sauf
  indication contraire, ne pas inventer de détails invisibles) ; aucun nouveau
  profil de sortie.
- README nœud/pack, `settings.example.toml` (`vision`), CHANGELOG, STATUS,
  PRD/tickets, `docs/prds/README.md`.
- Runtime recopié dans `data/custom_nodes/nex/` (sans gestion/relance du
  serveur par l'agent : redémarrage à la charge de l'utilisateur).
- Smoke headless : sélecteur fichier/upload, 1–4, retrait, envoi mocké,
  historique rechargé avec vignettes, modèle non vision bloqué ; tests pack +
  cœur + JS + `check_install`.
- Validation IRL utilisateur : image inspiration, image + conversation
  multi-tour persistante, réinjection manuelle d'un rendu, refus modèle non
  vision.

Hors périmètre : port nœud, capture auto, modification cœur/PolyStrata,
gestion du serveur SpaghUI.

## Plan d'attaque

- Étapes :
  1. Mettre à jour le prompt socle + docs.
  2. Copier le runtime, lancer gates/smoke (sans gérer le serveur de l'app).
  3. Consigner et attendre la validation IRL pour clôturer.
- Vérification prévue : gates + smoke + IRL.

## Critères d'acceptation

- [x] PRD validé et tickets vérifiés (date).
- [x] Socle prompt anglais mis à jour ; docs/runtime à jour.
- [x] Smoke/gates verts ; validation IRL utilisateur ; commit
      `[PRD-010/TICKET-05]`.

## Notes / décisions

Intégration technique faite : règle images ajoutée à `prompts/system/agent.md` (anglais), README/settings example/CHANGELOG/STATUS, runtime recopié dans `data/custom_nodes/nex/`, gates vertes (146 tests pack, 168 tests cœur, JS OK, check_install CUDA OK). Ajustement post-IRL : ellipsis automatique des noms de vignettes (`04bdf99`). Validation IRL utilisateur confirmée le 2026-12-27 (« c'est validé, tout est fonctionnel ») ; incident PolyStrata 4 images/VRAM diagnostiqué côté profil (vision GPU → CPU recommandé), sans modification du serveur par l'agent. T05/PRD-010 clôturés.
