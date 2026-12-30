# TICKET-07 — Docs, tests, runtime et recette IRL avec modèles adaptés

- PRD : `PRD-024-nex-agent-compaction`
- Statut : à faire
- Dépend de : T03, T04, T05, T06
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-024 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif

Documenter, recopier le runtime, exécuter les gates et valider IRL la
compaction avec des modèles adaptés (cloud et local), puis clôturer PRD-024.

## Périmètre

- Docs : README `nex_agent` (session v2, compaction auto/manuel 90 %, keep 20 %
  interne, format résumé, sorties d'outils + fichiers complets, images/
  placeholder), CHANGELOG, STATUS, PRD/tickets, `docs/prds/README.md`.
- Runtime recopié `custom_packs/nex/` → `data/custom_nodes/nex/`.
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda`, lint brain.
- Recette IRL avec **modèles adaptés** (cloud et local : ex. Basalt, Polystrata,
  Opencode/cloud) : compaction auto vers 90 % sur Code multi-outils et Prompt,
  `/compact [instructions]`, réduction mesurée, reprise après reload/recherche
  d'une session compactée (résumé + messages conservés, entrées brutes
  intactes), paires tool valides, sortie d'outil tronquée + fichier complet
  lisible, images/placeholder hors-vision, récupération overflow si simulable.
- **Réserve** : ne pas tirer de conclusion de comportement depuis
  `gemma4:e4b` (modèle non destiné aux tâches agentielles) ; valider les
  gates/prompts avec des modèles adaptés.

Hors périmètre : prompts Code/validateur JSON, surcharge UI fenêtre.

## Plan d'attaque

- Étapes : doc → runtime → gates → recette IRL (bornée, sans téléchargement)
  → clôture PRD/STATUS/CHANGELOG.
- Vérification prévue : gates complètes + mesures consignées (tokens avant/
  après, réduction, nb compactions, preuves session/UI).

## Critères d'acceptation

- [ ] PRD-024 validé par l'utilisateur (date) avant exécution.
- [ ] Docs/runtime à jour ; gates complètes au vert.
- [ ] Recette IRL avec modèles adaptés documentée et validée.
- [ ] Commit atomique `[PRD-024/TICKET-07]` et clôture PRD (ou attente IRL).
## Notes / décisions

## Notes / décisions
