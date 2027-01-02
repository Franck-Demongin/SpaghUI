# TICKET-03 — Documentation, runtime, version 0.7.0, gates complètes et IRL

- PRD : PRD-050-nex-agent-toasts-info-hierarchy
- Statut : validé
- Dépend de : TICKET-01, TICKET-02
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : PRD-050 validé le 2027-01-02 (mode autonome).

## Objectif (atomique)

Documenter la hiérarchie Toasts/footer flow, passer `nexAgent` en 0.7.0,
recopier le runtime et exécuter la batterie complète avec recette IRL.

## Périmètre

- `custom_packs/nex/nex_agent/README.md`, `custom_packs/nex/README.md`,
  `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`, PRD-050/tickets.
- `custom_packs/nex/nex_agent/VERSION` → **0.7.0** ;
  `custom_packs/tests/test_nex_agent_version.py`,
  `custom_packs/tests/nex_agent_selection_bar_index_check.mjs`.
- Runtime `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide).

Hors périmètre : Prompt/Code migration complète si backlog, push, dépendances.

## Plan d'attaque

- Étapes : docs + `CHANGELOG.md`, version 0.7.0/tests, runtime, batterie
  complète, preuves PRD §7, validation IRL puis clôture.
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
- [x] Docs/CHANGELOG/PRD/INDEX/STATUS à jour ; `nexAgent` 0.7.0 et runtime
      recopié à l'identique.
- [x] Batterie complète au vert ; preuves consignées ; aucun push.
- [x] Validation IRL : toasts (placement testable, niveaux, 5 s, croix, pile/
      animations, thèmes), footer flow neutre, absence de doublons, zones
      inline conservées, non-régression ateliers.
- [x] Commit atomique référencé `[PRD-050/TICKET-03]`.

## Notes / décisions

- Exécuté le 2027-01-02 : docs/README/CHANGELOG/PRD/INDEX/STATUS, version
  `0.7.0`, runtime recopié (diff vide), batterie complète au vert
  (`custom_packs/tests` 556/556, `spaghui_app/tests` 183/183, `node --check`
  pack + `.mjs`, `check_install.py --mode cuda --require-cuda` OK, lint brain
  13 notes / 0 erreur, `check_status.py` OK). Validation IRL utilisateur et
  puis validation IRL utilisateur le 2027-01-02 confirmée, clôture définitive ;
  aucun push.
