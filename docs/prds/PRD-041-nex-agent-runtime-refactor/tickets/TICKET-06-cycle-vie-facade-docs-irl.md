# TICKET-06 — Extraire le cycle de vie providers et prompts, finaliser la façade, docs/runtime/gates/IRL

- PRD : `PRD-041-nex-agent-runtime-refactor`
- Statut : validé
- Dépend de : T05
- Dernière maj : 2027-01-02

> **Super autonome (2027-01-02)** : PRD-041 auto-validé pour enchaînement
> des 3 PRDs ; validation définitive après IRL et accord explicite.

## Objectif (atomique)

Sortir les derniers blocs d'`AgentRuntime` (release/cycle de vie providers,
prompts legacy), finaliser la façade mince avec ses garde-fous d'architecture,
documenter, recopier le runtime, passer toutes les gates et remettre la
validation IRL.

## Périmètre

- **Cycle de vie providers** : extraire `_release_managed` (107 lignes),
  le cœur de `release` (102), `cancel_active_turns` (62),
  `_has_active_turns` vers un module `providers/lifecycle.py` (proposition) ;
  les primitives d'I/O restent dans `providers/resources.py` ;
  `AgentRuntime.release()` devient une façade fine gardant le même résultat
  JSON (`release_ollama`, `unloaded_servers`, `stopped_servers`,
  `busy_servers`, `errors`). Renommer les variables locales trompeuses
  (`runtime` masquant le contexte) au passage.
- **Prompts legacy** : déplacer `repair_prompt` (69 lignes) et
  `last_assistant` vers un module dédié (`prompt_repair.py` ou
  `prompts.py`/`prompt_store.py` selon dépendances) ; garder
  `runtime.repair_prompt`/`last_assistant` en façade si `routes.py` les
  appelle.
- **Façade finale** : `runtime.py` = état partagé + composition des
  collaborateurs + méthodes publiques déléguées, cible ≤ ~700 lignes ;
  vérifier les cycles d'import (aucun).
- **Garde-fous** : test d'architecture/taille (`runtime.py` ≤ seuil),
  vérification d'absence des symboles morts supprimés (T01),
  mise à jour de `test_nex_agent_version.py` (qui lit le source de
  `runtime.py`) vers `version.py`/façade ; tests migrés des méthodes privées
  restants.
- **Documentation** : README backend `nex_agent/README.md` (architecture des
  modules : sandbox, providers/state, tools/runner, turn_runner,
  providers/lifecycle, prompt repair, façade), `CHANGELOG.md`, `STATUS.md`,
  `docs/prds/README.md`, PRD/tickets.
- **Runtime** : recopier `custom_packs/nex/` → `data/custom_nodes/nex/`, purge
  `__pycache__`, diff vide hors `__pycache__`.
- **Gates complètes** : `custom_packs/tests`, `spaghui_app/tests`,
  `node --check` (JS non modifiés mais gate), `scripts/check_install.py
  --mode cuda --require-cuda`, lint brain 13 notes / 0 erreur ; recette IRL
  non-régression (providers/inventaire/reload, release Basalt/Ollama,
  Chat/Code/Prompt, compaction, HITL) ; validation IRL utilisateur ; aucun
  push.

Hors périmètre : nouveaux comportements, traduction des messages, refactoring
des autres modules providers (adapters/factory/resources) au-delà des
déplacements nécessaires, frontend (PRD-040).

## Plan d'attaque

- Contexte / faits observés : `_release_managed`/`release` gèrent busy/retry/
  fallback stop avec des branches nombreuses ; `routes.py` appelle
  `repair_prompt` et `last_assistant` ; `test_nex_agent_version.py` lit
  `runtime.py` en texte ; PRD-028 a une recette IRL de référence pour
  release/switch providers.
- Étapes :
  1. Extraire lifecycle + prompt repair en conservant exactement les
     résultats/erreurs ; déléguer depuis `AgentRuntime`.
  2. Réduire `runtime.py` à la façade, supprimer les imports devenus inutiles,
     vérifier le graphe d'imports.
  3. Ajouter les garde-fous taille/architecture et adapter les tests source.
  4. Mettre à jour docs/changelog/STATUS/PRD ; recopier le runtime.
  5. Dérouler toutes les gates, consigner, proposer la recette IRL.
- Vérification prévue : suites complètes + tests release/basalt/provider
  lifecycle ; `wc -l runtime.py` ≤ seuil ; recette IRL release/switch ; diff
  runtime vide.

## Critères d'acceptation

- [ ] PRD-041 validé par l'utilisateur (date) avant exécution.
- [ ] Derniers blocs extraits (lifecycle, prompt repair), façade `runtime.py`
      ≤ ~700 lignes, aucun cycle d'import, API publique inchangée.
- [ ] Garde-fous taille/architecture/code mort au vert ; tests migrés sans
      perte d'assertion.
- [ ] Docs/CHANGELOG/STATUS/PRD à jour ; runtime recopié, diff vide ; toutes
      les gates complètes au vert ; validation IRL demandée/obtenue.
- [ ] Commit atomique `[PRD-041/TICKET-06]`.

## Notes / décisions

- Super autonome : livré et validé ; commit `commit T06`.

- <Journal de reprise : résultats des gates, retours IRL, réserves.>
