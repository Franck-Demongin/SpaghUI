# TICKET-02 — Garde-fous structure, docs, runtime, gates et validation IRL

- PRD : `PRD-037-nex-web-structure-refactor`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-037 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Verrouiller par test la règle d'organisation web, documenter la structure,
recopier le runtime, passer les gates complètes et remettre la validation IRL.

## Périmètre

- `custom_packs/tests/test_nex_web_structure.py` :
  - `web/shared/` liste blanche `{icons.js, render-source.js}` uniquement ;
  - `web/nex_agent/shared/` contient les 9 modules internes attendus ;
  - `web/nex_loader/workflow-images.js` présent et absent de `web/shared/` ;
  - tous les imports relatifs `from "./..."`/`"../..."` des modules web
    pointent vers un fichier existant ;
  - verrouillage contre la réintroduction d'un module `nexAgent` dans
    `web/shared/` (règle pack-level).
- Documentation : `custom_packs/nex/README.md` (arborescence et règle de
  propriété), `custom_packs/nex/nex_agent/README.md`,
  `custom_packs/nex/nex_loader/README.md` si référence aux chemins,
  `web/shared/README.md` ou commentaire d'en-tête, `CHANGELOG.md`, `STATUS.md`,
  `docs/prds/README.md`, PRD/tickets ; mise à jour PRD-035 vers
  `web/nex_agent/shared/message-actions.js`.
- Runtime : recopier `custom_packs/nex/` → `data/custom_nodes/nex/`, purge
  `__pycache__`, diff vide hors `__pycache__`.
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `scripts/check_install.py --mode cuda --require-cuda`, lint brain ; recette
  headless/non-régression visuelle ; validation IRL ; aucun push.

Hors périmètre : déplacement supplémentaire de fichiers, changement de
comportement, PRD-035 code.

## Critères d'acceptation

- [x] PRD-037 validé par l'utilisateur (2027-01-02) avant exécution.
- [ ] Test structurel ajouté et au vert, verrouillant la règle de propriété.
- [ ] Docs/PRD/STATUS/CHANGELOG/PRD-035 à jour ; runtime recopié ; gates au
      vert (487+ tests pack, 183 cœur, `node --check`, `check_install`, lint
      brain).
- [ ] Recette headless consignée ; validation IRL demandée ; commit atomique
      `[PRD-037/TICKET-02]`.
- [x] Clôture documentaire du PRD après validation IRL (« Pas de regression de mon côté. Validé. »).

## Notes / décisions

- Ajout `test_nex_web_structure.py` (5 tests), docs pack/nex_agent/nex_loader + `web/shared/README.md`, CHANGELOG/STATUS/PRD ; runtime recopié ; gates 493/493 + 183/183 + `node --check` + `check_install` + lint brain OK ; validation IRL demandée ; commit T02.
- Validation IRL reçue le 2027-01-02 : « Pas de regression de mon côté. Validé. » ; PRD clôturé.
