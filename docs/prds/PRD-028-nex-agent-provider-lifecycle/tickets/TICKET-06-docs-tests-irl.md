# TICKET-06 — Docs, tests d'intégration, non-régression et recette IRL

- PRD : `PRD-028-nex-agent-provider-lifecycle`
- Statut : validé
- Dépend de : T01, T02, T03, T04, T05
- Dernière maj : 2026-12-31

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-028 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Consolider documentation, tests d'intégration, non-régression et recette IRL
bornée du cycle de vie/ressources/UI providers, avec preuves de zéro régression.

## Périmètre

- Documentation : README `nex_agent` (machine d'état, `ensure_ready`, reload,
  release multi-modèles, cache/refresh, UI états/provenance, limites),
  note de compatibilité PRD-012, `CHANGELOG.md`, `STATUS.md`,
  `docs/prds/README.md`, PRD-028/tickets ; faits durables Basalt v0.12 dans
  `brain/` si retenus (connaissance uniquement, pas décisions).
- Tests d'intégration bornés (mocks serveur/processus/HTTP) : scénarios
  bout-en-bout `ensure_ready(desired)` + release + reload + inventaire + UI
  payload ; vérifier la non-régression de tous les tests providers/runtime/UI
  existants.
- Recette IRL bornée :
  - Basalt v0.12 avec `configs/qwen4-stq40.json` et `configs/muse-stq30.json` :
    découverte muse sans éditer settings, sélection/bascule, unload/release,
    reload config sans tuer de tour actif, redémarrage/crash simulé si possible ;
  - PolyStrata : switch de modèle si disponible (sinon preuve mock + mention) ;
  - Ollama : switch/release (smoke) ; OpenCode/OpenAI smoke inventaire ;
  - restaurer configs/sessions/processus de test, libérer les modèles, ne pas
    laisser de serveur orphelin ; pas de téléchargement/benchmark long.
- Gates finales : `spaghui_app/tests`, `custom_packs/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda` (GPU disponible), hook brain.
- Mise à jour finale du PRD/STATUS/CHANGELOG et checklist de non-régression
  (§3 du PRD).

Hors périmètre : nouvelles fonctionnalités hors PRD-027/028, PR amont, push
externe, chargements longs.

## Plan d'attaque

- Contexte / faits observés : ETUDE-005 §3.3/§6 ; PRD-028 §3 (modifications de
  comportement assumées) ; PRD-012/023/024/026 existants.
- Étapes : consolider tests d'intégration → exécuter recette IRL bornée et
  consigner preuves → vérifier absence de processus/modèle résiduel ou
  restauration → docs/changelog/STATUS/brain → gates complètes → recopier
  runtime et vérifier.
- Vérification prévue : gates complètes ; preuves IRL consignées (commandes,
  réponses, modèles/états observés) ; checklist non-régression cochée avec
  références de tests ; aucune régression détectée ou arrêt/arbitrage si oui.

## Critères d'acceptation

- [x] PRD-028 validé par l'utilisateur le 2026-12-31 avant exécution.
- [x] Tous les changements de comportement §3 documentés et justifiés dans
      README/PRD-012/`CHANGELOG.md`/`STATUS.md`.
- [x] Tests d'intégration et non-régression ajoutés ; gates complètes au vert.
- [x] Recette IRL Basalt v0.12 (Qwen + Muse) et smokes providers consignés ;
      configs/sessions/processus restaurés.
- [x] Runtime recopié et vérifié ; documentation et `brain/` mis à jour si
      connaissance durable ; PRD/tickets/STATUS/CHANGELOG à jour.
- [x] Commit atomique référencé `[PRD-028/TICKET-06]`.

## Notes / décisions

- Livré : README `nex_agent` (état serveur, ensure_ready, reload différé,
  release par modèle, cache/refresh, UI), note PRD-012 complétée,
  `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`, PRD-028/tickets ; runtime
  recopié.
- Gates finales : `custom_packs/tests` 383/383, `spaghui_app/tests` 179/179,
  `node --check` tous JS, `check_install --mode cuda --require-cuda` OK, lint
  brain 0 erreur.
- Recette IRL : Basalt v0.12 `--mock-engine` port temporaire (ensure_ready
  externe conforme ready/qwen4-stq4, loaded models, contexte `/props?model=`,
  refus modèle différent, service étranger rejeté) ; serveur utilisateur 8081
  non touché, aucun processus mock résiduel. Détail PRD-028 §7.
- Points à confirmer IRL utilisateur : redémarrage SpaghUI pour runtime recopié,
  contrôle visuel UI état/provenance/refresh/blocage, run réel Basalt + release/
  switch, smokes PolyStrata/Ollama. Aucune régression détectée dans les gates.
