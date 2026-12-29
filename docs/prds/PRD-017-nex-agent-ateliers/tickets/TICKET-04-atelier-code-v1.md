# TICKET-04 — Atelier Code v1 et sandbox

- PRD : `PRD-017-nex-agent-ateliers`
- Statut : validé
- Dépend de : T02, T03
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-017 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Livrer l'atelier Code v1 : onglet dédié, sandbox de brouillons de custom nodes,
outils fichiers sous HITL, viewer/diff et validation en sous-processus.

## Périmètre

- Onglet Code (`web/nex_agent/ateliers/code.js` + routes/API Code) : chat,
  workspace sandbox, viewer fichier/diff, file des approbations, état et
  historique propres à l'atelier.
- Sandbox : `data/custom_nodes/nex_agent_sandbox/` sans `__init__.py` racine
  (brouillons en sous-dossiers, ignoré par `CustomNodesManager`) ; le reste de
  `data/` et les packs existants ne sont pas modifiés sans HITL.
- Prompt système Code (`prompts/ateliers/code/...` ou équivalent) : API custom
  node SpaghUI (`Node`, `NODES`, `WEB_MODULES`, `Routes`, `EDITOR_INPUTS`),
  conventions de pack, structure d'un brouillon sandbox, consignes d'usage des
  outils/HITL.
- Allowlist Code : outils fichiers v1 + lecture bornée par la blacklist ;
  aucune écriture directe dans `custom_packs/` ; pas de shell/suppression.
- Validation d'un brouillon en sous-processus : `py_compile`/import borné avec
  timeout et environnement contrôlé, contrôle `NODE`/`NODES`, `Routes`,
  `WEB_MODULES`, `node --check` sur les JS ; résultat renvoyé au modèle et
  affiché dans l'onglet ; aucune activation/restart.
- Tests : allowlist Code, refus d'outils hors atelier, chemins sandbox,
  validation sous-processus (succès/échec/timeout), checks statiques UI Code,
  non-régression Prompt/outils.

Hors périmètre : promotion sandbox → custom node définitif, activation/restart,
auto-validation v2 effective, atelier Workflow, shell/suppression.

## Plan d'attaque

- Contexte / faits observés : `CustomNodesManager` scanne
  `data/custom_nodes/<pack>/` avec `__init__.py` racine ; un dossier sans ce
  fichier n'est ni listé ni importé ; `custom_packs/` n'existe pas en prod.
- Étapes :
  1. Ajouter le prompt système et la déclaration de l'atelier Code (allowlist,
     politique, sessions).
  2. Implémenter le panneau Code et l'API sandbox/validation.
  3. Implémenter le validateur en sous-processus borné et le rendu
     succès/erreurs.
  4. Tester les tools Code, la validation et l'isolation avec Prompt.
- Vérification prévue : tests unitaires et sous-processus sans GPU, checks
  statiques UI/JS, test manuel de brouillon valide/invalide.

## Critères d'acceptation

- [x] PRD-017 validé par l'utilisateur (2026-12-29) avant exécution.
- [x] L'onglet Code fonctionne avec sessions/état propres et outils limités à
      son allowlist.
- [x] Un brouillon de custom node peut être créé dans le sandbox (après HITL) et
      validé en sous-processus sans charger de code dans SpaghUI.
- [x] Le sandbox reste ignoré par le Custom Nodes Manager ; aucun pack existant
      n'est modifié sans approbation.
- [x] Tests ajoutés/mis à jour ; suites et `node --check` au vert ; commit
      `[PRD-017/TICKET-04]`.

## Notes / décisions

- Décision PRD : sandbox `data/custom_nodes/nex_agent_sandbox/` sans
  `__init__.py` racine ; promotion/suppression en v2.
- Décision PRD : validation uniquement en sous-processus en v1.

- Implémentation : outil `validate_sandbox_node` (compile/import sous-processus borné + `WEB_MODULES`/`Routes`/JS), routes sandbox `files`/`file`/`validate`, viewer Code, prompt système Code et allowlist dédiée ; tests `test_nex_agent_code_atelier.py`.
