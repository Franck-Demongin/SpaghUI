# TICKET-04 — Documentation, version 0.3.0, gates complètes et validation IRL

- PRD : `PRD-045-chat-edit-user-message-composer`
- Statut : à faire
- Dépend de : T01, T02, T03
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-045 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Clore PRD-045 : documentation, version pack-local 0.3.0, copie runtime,
batterie complète de tests, relecture et validation IRL utilisateur.

## Périmètre

- Docs :
  - `custom_packs/nex/README.md` et `custom_packs/nex/nex_agent/README.md` :
    édition inline unifiée, pièces jointes éditables (ajout/suppression, max 4,
    types/vision, viewer partagé), API `attachments` optionnelle et
    mutualisation du composeur ; note de supersession PRD-035 décision 7 ;
  - `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`, PRD §5–§7, tickets.
- Version & runtime :
  - `custom_packs/nex/nex_agent/VERSION` → **0.3.0** (MINOR : nouvelle capacité
    d'édition des pièces jointes + champ API additif), mettre à jour les
    assertions/mocks de version (`test_nex_agent_version.py`,
    `nex_agent_selection_bar_index_check.mjs` et autres références) ;
  - recopier `custom_packs/nex/` → `data/custom_nodes/nex/`, purger les
    `__pycache__`, vérifier `diff -rq -x '__pycache__'` vide.
- **Batterie complète de clôture** (selon `docs/prds/README.md`) :
  - `.venv/bin/python -m unittest discover -s custom_packs/tests`
  - `.venv/bin/python -m unittest discover -s spaghui_app/tests`
  - `node --check` sur tous les JS du pack
  - `.venv/bin/python scripts/check_install.py --mode cuda --require-cuda`
  - `.venv/bin/python .agents/skills/documentaliste/scripts/lint.py`
  - `.venv/bin/python scripts/check_status.py`
- Relecture finale ciblée des fichiers modifiés (pas de code mort, doublons,
  anciens styles/paperclip édit, temp files) ; recette IRL Chat : ouverture
  édition d'un message avec pièces, ajout/suppression image/document, quota 4,
  viewer, vision off, sauvegarde/régénération, annulation, erreur, largeur
  étroite/sidebar repliée ; consigner la validation dans PRD §7 ; aucun push.

Hors périmètre : code fonctionnel (T01/T02/T03), push, PR amont, modification
du cœur.

## Plan d'attaque

- Contexte / faits observés : modèle de clôture PRD-043/044 (version SemVer
  pack-local, runtime recopié, gates complètes, validation IRL dans PRD §7) ;
  `STATUS.md` reste mince (gate `check_status.py`) ; stratégie de gates
  documentée dans `docs/prds/README.md`.
- Étapes : mettre à jour README/CHANGELOG/PRD/index, passer VERSION à 0.3.0,
  recopier le runtime, lancer la batterie complète, demander la recette IRL,
  consigner puis clore.
- Vérification prévue (commandes complètes ci-dessus + diff runtime vide).

## Critères d'acceptation

- [ ] PRD-045 validé par l'utilisateur (date) avant exécution.
- [ ] READMEs, CHANGELOG, PRD/tickets, `docs/prds/README.md`, `STATUS.md` à jour.
- [ ] `nexAgent` 0.3.0, runtime recopié et diff vide.
- [ ] Batterie complète au vert (liste ci-dessus) ; relecture sans code mort ni
      scorie.
- [ ] Validation IRL Chat consignée dans PRD §7 ; PRD clos ; aucun push.
- [ ] Commit atomique référencé `[PRD-045/TICKET-04]`.

## Notes / décisions

- À compléter à l'exécution.
