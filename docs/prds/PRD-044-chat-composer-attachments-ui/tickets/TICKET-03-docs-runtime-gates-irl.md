# TICKET-03 — Documentation, runtime, gates et validation IRL

- PRD : `PRD-044-chat-composer-attachments-ui`
- Statut : validé
- Dépend de : T01, T02
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-044 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Clore la refonte du composeur Chat : documentation, version pack-local, copie
runtime, gates complètes et validation IRL utilisateur.

## Périmètre

- Docs :
  - `custom_packs/nex/README.md` et `custom_packs/nex/nex_agent/README.md` :
    composeur Chat (icône `+` circulaire intégrée, sélecteur unique
    images/documents, tri automatique, carte + badges au-dessus, limites 4 et
    vision) ; `web/assets/icons/README.md` inchangé (réutilisation `plus.svg`) ;
  - `CHANGELOG.md` (entrée `[Unreleased]` / version pack), `STATUS.md`,
    `docs/prds/README.md` (état PRD), `docs/prds/PRD-044.../PRD.md` §5–§7,
    tickets ;
  - vérifier que `docs/prd`/`brain/` n'ont pas besoin d'une note durable (pas de
    connaissance nouvelle hors décisions PRD).
- Version & runtime :
  - `custom_packs/nex/nex_agent/VERSION` → **0.2.2** (PATCH, cohérent avec
    l'historique 0.2.0→0.2.1) ; mettre à jour les assertions de version
    existantes (`test_nex_agent_version.py` si présent) ;
  - recopier `custom_packs/nex/` → `data/custom_nodes/nex/`, purger les
    `__pycache__`, vérifier `diff -rq -x '__pycache__'` vide.
- Gates complètes :
  - `.venv/bin/python -m unittest discover -s custom_packs/tests`
  - `.venv/bin/python -m unittest discover -s spaghui_app/tests`
  - `node --check` sur tous les JS modifiés/ajoutés du pack
  - `.venv/bin/python scripts/check_install.py --mode cuda --require-cuda`
  - `.venv/bin/python .agents/skills/documentaliste/scripts/lint.py`
  - `.venv/bin/python scripts/check_status.py`
- Recette IRL Chat à demander à l'utilisateur : bouton `+` rond intégré,
  sélecteur unique mixte images/docs sur fichiers réels, badges au-dessus dans
  la carte, retrait, envoi avec pièces jointes (images + document), modèle sans
  vision (image refusée, texte accepté), largeur étroite/sidebar repliée ;
  consigner la validation dans PRD §7 ; aucun push.

Hors périmètre : code fonctionnel (T01/T02), push, PR amont, modification du
cœur.

## Plan d'attaque

- Contexte / faits observés : PRD-043 a établi le modèle de clôture
  locale (version PATCH, runtime recopié, gates, validation IRL dans PRD §7) ;
  `STATUS.md` doit rester mince (gate `check_status.py`).
- Étapes : mettre à jour README/CHANGELOG/PRD/index, passer VERSION à 0.2.2,
  recopier le runtime, lancer toutes les gates, demander la recette IRL, puis
  consigner la validation et clore.
- Vérification prévue : toutes les gates au vert, diff runtime vide, check
  statut OK, validation IRL utilisateur explicite.

## Critères d'acceptation

- [x] PRD-044 validé par l'utilisateur (date) avant exécution.
- [x] READMEs, CHANGELOG, PRD/tickets, `docs/prds/README.md`, `STATUS.md` à jour.
- [x] `nexAgent` 0.2.2, runtime recopié et diff vide.
- [x] Gates complètes au vert (`custom_packs/tests`, `spaghui_app/tests`,
      `node --check`, `check_install --require-cuda`, lint brain,
      `check_status.py`).
- [x] Validation IRL Chat consignée dans PRD §7 ; PRD clos ; aucun push.
- [x] Commit atomique référencé `[PRD-044/TICKET-03]`.

## Notes / décisions

- Implémenté le 2027-01-02 : READMEs pack/`nex_agent` (section PRD-044),
  `CHANGELOG.md`, `docs/prds/README.md`, PRD §7 ; `nexAgent` **0.2.2**,
  assertions version/barre de sélection mises à jour ; runtime recopié
  (`custom_packs/nex/` → `data/custom_nodes/nex/`, diff vide hors
  `__pycache__`) ; gates complètes au vert (liste dans PRD §7) ; validation IRL
  Chat OK le 2027-01-02 après ajustements (alignement bouton/badges, quota,
  visualiseur partagé) ; relecture finale des fichiers modifiés (nettoyage code
  mort/scories) et PRD clos.
