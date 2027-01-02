# TICKET-03 — Documentation, runtime, version 0.4.0, gates complètes et IRL

- PRD : PRD-046-nex-agent-model-metadata-menu
- Statut : validé
- Dépend de : TICKET-01, TICKET-02
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : PRD-046 validé le 2027-01-02 (mode super autonome).

## Objectif (atomique)

Documenter et figer le contrat de métadonnées, passer `nexAgent` en 0.4.0,
recopier le runtime et exécuter la batterie complète de clôture avec recette
IRL du menu.

## Périmètre

- `custom_packs/nex/nex_agent/README.md`, `custom_packs/nex/README.md`,
  `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`, PRD-046/tickets.
- `custom_packs/nex/nex_agent/VERSION` → **0.4.0** ;
  `custom_packs/tests/test_nex_agent_version.py`,
  `custom_packs/tests/nex_agent_selection_bar_index_check.mjs`.
- Runtime `custom_packs/nex/` → `data/custom_nodes/nex/` (vider
  `__pycache__`, `diff -rq -x '__pycache__'` vide).

Hors périmètre : PRD-047, push, nouvelle dépendance, modification de `VERSION`
racine.

## Plan d'attaque

- Étapes :
  1. Compléter READMEs (contrat descripteur, tableau des sources par
     provider, priorité config, note OpenCode console/fallback, affichage des
     métadonnées) et `CHANGELOG.md`.
  2. Passer `VERSION` et les tests qui la figent à `0.4.0` ; recopier le
     runtime.
  3. Lancer la batterie complète ; consigner les preuves dans PRD §7 et
     clore après validation IRL.
- Vérification prévue (batterie complète) :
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
- [x] READMEs, CHANGELOG, PRD/tickets, `docs/prds/README.md`, `STATUS.md` à
      jour ; `nexAgent` 0.4.0 et runtime recopié à l'identique.
- [x] Batterie complète au vert ; preuves consignées ; aucun push.
- [x] Validation IRL du menu sur Ollama, PolyStrata et OpenCode Go :
      métadonnées visibles, libellés/contexte corrects, sélection/thinking
      inchangés.
- [x] Commit atomique référencé `[PRD-046/TICKET-03]`.

## Notes / décisions

- Exécuté le 2027-01-02 : docs/README/CHANGELOG/PRD/INDEX/STATUS, version
  `0.4.0`, runtime recopié (diff vide), batterie complète au vert
  (`custom_packs/tests` 549/549, `spaghui_app/tests` 183/183, `node --check`
  pack + `.mjs`, `check_install.py --mode cuda --require-cuda` OK, lint brain
  13 notes / 0 erreur, `check_status.py` OK). Validation IRL utilisateur et
  puis validation IRL utilisateur le 2027-01-02 confirmée (« Validé, très
  pro »), clôture définitive et `unknown` masqué ; aucun push.
