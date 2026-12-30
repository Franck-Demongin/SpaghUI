# TICKET-07 — Docs, tests, runtime et recette IRL avec modèles adaptés

- PRD : `PRD-024-nex-agent-compaction`
- Statut : validé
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

- [x] PRD-024 validé par l'utilisateur le 2026-12-30 avant exécution.
- [x] Docs/runtime à jour ; gates
      `custom_packs/tests` 313/313, `spaghui_app/tests` 179/179,
      `node --check`, `check_install --require-cuda` OK.
- [x] Recette IRL automatique avec modèle adapté (Basalt local `qwen4-stq4`,
      fenêtre temporaire configurée 8192 pour provoquer le seuil) déroulée et
      consignée (§7) ; validation finale utilisateur en attente.
- [x] Commit atomique `[PRD-024/TICKET-07]` ; PRD laissé `en cours —
      implémentation livrée + tests IRL automatiques OK, validation utilisateur
      en attente`.
## Notes / décisions

- Docs : README `nex_agent` (section Compaction), CHANGELOG, STATUS, PRD/tickets,
  `docs/prds/README.md` ; runtime recopié.
- Recette IRL automatique (2026-12-30, serveur 8189, `basalt/qwen4-stq4`,
  override temporaire `context_window = 8192` restauré après tests, serveur
  redémarré, modèles libérés) : voir PRD-024 §7. Ajustement issu du run :
  résumé généré avec raisonnement désactivé (`thinking="off"`, repli si
  refusé) et borne de sortie minimale 1024 tokens pour éviter un `length` sur
  les résumés longs.

## Notes / décisions

- Docs : README `nex_agent` (section Compaction), CHANGELOG, STATUS, PRD/tickets,
  `docs/prds/README.md` ; runtime recopié.
- Recette IRL automatique (2026-12-30, serveur 8189, `basalt/qwen4-stq4`,
  override temporaire `context_window = 8192` restauré après tests, serveur
  redémarré, modèles libérés) : voir PRD-024 §7. Ajustement issu du run :
  résumé généré avec raisonnement désactivé (`thinking="off"`, repli si
  refusé) et borne de sortie minimale 1024 tokens pour éviter un `length` sur
  les résumés longs.
