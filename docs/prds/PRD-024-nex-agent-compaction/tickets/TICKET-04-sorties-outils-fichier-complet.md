# TICKET-04 — Sorties d’outils tronquées à la source avec fichier complet

- PRD : `PRD-024-nex-agent-compaction`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-024 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif

Tronquer les sorties d'outils avec marqueur explicite et fichier complet
sauvegardé, à une limite inline adaptée à la fenêtre, au lieu du plafond muet
24 k chars actuel.

## Périmètre

- Constante centralisée dans `context.py` pour la limite inline (ratio de la
  fenêtre, défaut ≈ 10 % en tokens ≈ 8–13k chars sur 32k) et bornes du dossier
  de sauvegarde (taille/âge, nettoyage).
- `tools/registry.py` / `tools/filesystem.py` / `tools/guides.py` /
  `validation.py` : résultat tronqué avec marqueur explicite (ex.
  `[... N chars omitted ...]`) + `truncated`/taille + **chemin du fichier
  complet** (dossier autorisé hors blacklist, ex. `data/nex_agent/tool_outputs/`)
  ; conserver les limites propres des outils (500 entrées, 500 lignes, 200
  résultats, 2000 fichiers) en signalant la troncature de façon homogène ;
  lecture du fichier complet possible via `read_text_file` (hors blacklist).
- Runtime : transmission du chemin/état dans les résultats d'outils et
  conservation du résultat complet hors prompt ; pas de changement de la
  sérialisation de résumé (T02 garde 2 000 chars).
- Tests sans GPU : chaque outil tronquant, marqueur + fichier complet écrit et
  lisible, nettoyage borné, limite adaptée à la fenêtre, non-régression des
  bornes existantes.

Hors périmètre : compaction (T02/T03), images (T05).

## Plan d'attaque

- Contexte : `registry.execute` tronque à 24 000 chars ; `filesystem.py` bornes
  lignes/entrées ; blacklist lecture (`tools/blacklist.py`) à respecter pour
  le dossier de sauvegarde.
- Étapes : constante/limite → helper troncature+sauvegarde → branchement outils
  → tests.
- Vérification prévue : tests unitaires outils/runtime sans GPU.

## Critères d'acceptation

- [x] PRD-024 validé par l'utilisateur le 2026-12-30 avant exécution.
- [x] Toute troncature est marquée et un fichier complet est fourni/lisible.
- [x] Limite inline liée à la fenêtre et centralisée ; dossier nettoyé borné.
- [x] Tests ajoutés (`test_nex_agent_tool_truncation.py`, 5 tests) ; gates
      `custom_packs/tests` 307/307, `spaghui_app/tests` 179/179.
- [x] Commit atomique `[PRD-024/TICKET-04]`.

## Notes / décisions

- Livré : `tools/truncation.py` (`truncate_tool_result`, `save_full_output`,
  `cleanup_tool_outputs`) ; limite inline = `context.tool_inline_max_chars`
  (ratio 10 % fenêtre en tokens, plancher 2 000 chars, ≈ 13 104 chars sur 32k) ;
  fichiers complets sous `data/nex_agent/tool_outputs/tool_*.txt` (hors
  blacklist, purge âge 7 j / 200 fichiers) ; marqueur
  `[... N chars omitted — full output saved to <rel> ...]` (ou « could not be
  saved » si échec) ; `ToolRegistry.execute(..., window=, project_root=)` ne
  tronque plus silencieusement à 24 000 chars, `runtime` transmet fenêtre et
  racine ; sorties d'outils plus petites inchangées ; les bornes propres des
  outils fichiers existants restent en place.
