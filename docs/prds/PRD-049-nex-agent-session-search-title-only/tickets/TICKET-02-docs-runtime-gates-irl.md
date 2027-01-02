# TICKET-02 — Documentation, runtime, version 0.6.1, gates complètes et IRL

- PRD : PRD-049-nex-agent-session-search-title-only
- Statut : validé
- Dépend de : TICKET-01
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : PRD-049 validé le 2027-01-02 (mode autonome).

## Objectif (atomique)

Finaliser docs/runtime/version 0.6.1, exécuter la batterie complète et
recetter IRL la recherche limitée au titre.

## Périmètre

- `custom_packs/nex/nex_agent/VERSION` → **0.6.1** ;
  `custom_packs/tests/test_nex_agent_version.py`,
  `custom_packs/tests/nex_agent_selection_bar_index_check.mjs`.
- `custom_packs/nex/README.md`, `custom_packs/nex/nex_agent/README.md`,
  `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`, PRD-049/tickets.
- Runtime `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide).

Hors périmètre : PRD-048 (validation finale séparée), full-text futur, push.

## Plan d'attaque

- Étapes : docs + `CHANGELOG.md`, version 0.6.1 et tests figés, runtime
  recopié, batterie complète, preuves PRD §7, validation IRL puis clôture.
- Vérification prévue :
  `.venv/bin/python -m unittest discover -s custom_packs/tests`
  `.venv/bin/python -m unittest discover -s spaghui_app/tests`
  `find custom_packs/nex -name '*.js' -print0 | xargs -0 -n1 node --check`
  `find custom_packs/tests -name '*.mjs' -print0 | xargs -0 -n1 node --check`
  `.venv/bin/python scripts/check_install.py --mode cuda --require-cuda`
  `.venv/bin/python .agents/skills/documentaliste/scripts/lint.py`
  `.venv/bin/python scripts/check_status.py`
  `diff -rq -x '__pycache__' custom_packs/nex data/custom_nodes/nex`

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur le 2027-01-02.
- [x] Docs/CHANGELOG/PRD/INDEX/STATUS à jour ; `nexAgent` 0.6.1 et runtime
      recopié à l'identique.
- [x] Batterie complète au vert ; preuves consignées ; aucun push.
- [x] Validation IRL : recherche sur titre uniquement, absence de faux positifs
      provider/modèle/preview, non-régression recherche/pagination/draft/
      sidebar/header.
- [x] Commit atomique référencé `[PRD-049/TICKET-02]`.

## Notes / décisions

- Exécuté le 2027-01-02 : docs/README/CHANGELOG/PRD/INDEX/STATUS, version
  `0.6.1`, runtime recopié (diff vide), batterie complète au vert
  (`custom_packs/tests` 552/552, `spaghui_app/tests` 183/183, `node --check`
  pack + `.mjs`, `check_install.py --mode cuda --require-cuda` OK, lint brain
  13 notes / 0 erreur, `check_status.py` OK). Validation IRL utilisateur et
  puis validation IRL utilisateur le 2027-01-02 confirmée, clôture définitive ;
  aucun push.
