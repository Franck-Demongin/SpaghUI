# TICKET-05 — Docs, tests, runtime et recette IRL

- PRD : `PRD-023-nex-agent-context-observability`
- Statut : validé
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

- [x] PRD-023 validé par l'utilisateur le 2026-12-30 avant exécution.
- [x] README (section « Contexte — observation en lecture seule » + clé
      `capabilities.context_window`), CHANGELOG, STATUS, PRD/tickets à jour ;
      runtime recopié vers `data/custom_nodes/nex/` (identique hors pycache).
- [x] Gates complètes au vert : `custom_packs/tests` 259/259,
      `spaghui_app/tests` 179/179, `node --check` OK,
      `check_install.py --mode cuda --require-cuda` OK (CUDA 13.2, 370 types).
- [x] Recette IRL capacité (sondes réelles bornées, 2026-12-30) : Ollama cloud
      `nemotron-3-ultra:cloud` → `window=262144` (architecture, `probe`) ;
      Ollama local `eriktonon/inkling-2-mini-uncensored:26b-a3b` →
      `window=32768` (`provider_context=32768`, `architecture=1048576`) ;
      OpenCode Go `deepseek-v4.1-flash` → `window=1000000` (console,
      `probe`) ; Basalt/PolyStrata arrêtés → repli `32768` `default`.
      Recette IRL visuelle (ligne de stats dans la modale Prompt/Code) en
      attente de l'utilisateur.
- [x] Commit atomique `[PRD-023/TICKET-05]` ; PRD laissé `en cours —
      implémentation livrée, validation IRL en attente` (recette visuelle
      utilisateur).

## Notes / décisions

- Ce ticket clôt l'étape 0 ; les mesures recueillies servent à caler PRD-024
  (compaction façon PI : seuil 90 %, `keepRecentTokens` 20 %, forfait image,
  limites d'outils).
- Livré : documentation README/CHANGELOG/STATUS/PRD ; runtime recopié vers
  `data/custom_nodes/nex/` (redémarrage SpaghUI requis pour la recette IRL) ;
  gates et sondes réelles consignées ci-dessus. Recette IRL restante à faire
  par l'utilisateur : ouvrir nexAgent (Prompt et Code), envoyer un message,
  vérifier la ligne `contexte : X / Y (%)` (et `≈ … (estimé)` si provider
  muet, `· max par défaut` si repli), vérifier un tour Code multi-outils et
  l'historique après rechargement de session.
- **Recette Code complémentaire (2026-12-30)** : `RECETTE-contexte-code.md`
  préparée (S1→S7, avec tests automatisés `test_nex_agent_code_context.py`).
- **Validation IRL utilisateur (2026-12-30)** : bascules Basalt → Ollama →
  Basalt → Polystrata, reprise de session, cohérence des stats d'utilisation
  vérifiée aussi avec images — tout fonctionne ; défauts remontés hors
  périmètre de PRD-023. PRD clos le 2026-12-30.
