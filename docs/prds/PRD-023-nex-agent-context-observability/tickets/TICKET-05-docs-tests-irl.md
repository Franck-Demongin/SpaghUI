# TICKET-05 — Docs, tests, runtime et recette IRL

- PRD : `PRD-023-nex-agent-context-observability`
- Statut : à faire
- Dépend de : T02, T03, T04
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-023.

## Objectif

Finaliser l'observabilité du contexte : documentation, tests/gates complets,
runtime recopié et recette IRL validée, puis clôture du PRD-023.

## Périmètre

- Documentation : README `custom_packs/nex/nex_agent/` (section contexte :
  valeurs centralisées, mesure/estimation, capacité provider, affichage),
  `CHANGELOG.md`, `STATUS.md`, mise à jour PRD-023/tickets (§7, décisions,
  backlog), `docs/prds/README.md` si indexé.
- Runtime : recopier `custom_packs/nex/` vers `data/custom_nodes/nex/` (selon
  la procédure locale) pour que l'app serve les changements.
- Gates complètes : `unittest` `spaghui_app/tests` + `custom_packs/tests`,
  `node --check` sur les JS touchés, `scripts/check_install.py --mode cuda
  --require-cuda` (GPU disponible), hook brain.
- Recette IRL à documenter (bornée, sans téléchargement) :
  - Ollama local (modèle avec `num_ctx` Modelfile) : capacité affichée
    architecture/provider, ligne contexte sur un tour simple et un tour
    multi-appels d'outils (Code) ;
  - provider cloud / sans `parameters` ou OpenAI-compat sans `context_length` :
    repli 32 768 `default` affiché ;
  - Basalt ou PolyStrata (si disponible) : `n_ctx`/`max_context` détecté ;
  - vérifier qu'aucun message n'est coupé et que le payload/les options
    (`num_ctx` non ajouté) sont inchangés.

Hors périmètre : PRD-024 (compaction), surcharge UI de fenêtre, toute
régulation.

## Plan d'attaque

- Contexte / faits : le déploiement local sert le pack depuis
  `data/custom_nodes/nex/` ; les PRD précédents (PRD-017→022) finissent par une
  recette IRL et la copie du runtime.
- Étapes : doc → copie runtime → gates → recette IRL → clôture PRD-023 et
  `STATUS.md`.

## Critères d'acceptation

- [ ] PRD-023 validé par l'utilisateur (date) avant exécution.
- [ ] README, CHANGELOG, STATUS, PRD/tickets à jour ; runtime recopié.
- [ ] Gates complètes au vert (tests, `node --check`, `check_install`).
- [ ] Recette IRL décrite et validée (provider détecté, repli 32 768,
      multi-appels, payload inchangé).
- [ ] Commit atomique `[PRD-023/TICKET-05]` et clôture du PRD (état terminé ou
      en attente de validation IRL selon le protocole).

## Notes / décisions

- Ce ticket clôt l'étape 0 ; les mesures recueillies servent à caler PRD-024
  (compaction façon PI : seuil 90 %, `keepRecentTokens` 20 %, forfait image,
  limites d'outils).
