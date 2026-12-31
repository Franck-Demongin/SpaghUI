# TICKET-06 — Docs, tests, runtime et recette IRL Basalt v0.12

- PRD : `PRD-027-nex-agent-provider-inventory`
- Statut : à faire
- Dépend de : T04, T05
- Dernière maj : 2026-12-31

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-027 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Finaliser la documentation, recopier le runtime et valider de bout en bout le
socle inventaire/capacités/validation sur Basalt v0.12 et les providers
existants, avec preuves de non-régression.

## Périmètre

- Documentation : `custom_packs/nex/nex_agent/README.md` (découverte Basalt,
  alias/provenance, fallback dégradé, capacités par modèle, validation
  en ligne/hors ligne, compatibilité v0.11), note de compatibilité dans
  `docs/prds/PRD-012-nex-agent-basalt-managed/` (ou README/CHANGELOG),
  `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`, PRD-027/tickets.
- Tests de non-régression consolidés : liste des tests providers existants
  conservés + nouveaux tests T01–T04 ; test explicite de compatibilité payload
  UI et sessions legacy ; `node --check` si JS modifié.
- Runtime : recopie `custom_packs/nex/` → `data/custom_nodes/nex/` après
  validation des gates ; redémarrage serveur si nécessaire.
- Recette IRL bornée :
  - Basalt v0.12 avec `configs/qwen4-stq40.json` et `configs/muse-stq30.json` :
    `muse-stq30` visible sans éditer `settings.toml`, alias/provenance/capacités
    corrects, résolution de config de lancement vérifiée ;
  - modèle inconnu refusé proprement ;
  - serveur Basalt arrêté : inventaire dégradé marqué + modèles déclarés
    toujours sélectionnables ;
  - smoke non-régression Ollama / PolyStrata / OpenCode si disponibles ;
  - restaurer les configs/sessions modifiées pour le test, ne pas laisser de
    modèle chargé inutilement.
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda` (GPU disponible), hook brain.

Hors périmètre : lifecycle/bascule/UI étendue/ressources (PRD-028), chargements
de modèles longs, tests de charge.

## Plan d'attaque

- Contexte / faits observés : ETUDE-005 §3.3/§6 ; PRD-012 indique « Testé avec
  Basalt v0.11.0 » ; les tests Basalt existants sont verrouillés
  `qwen4-stq40.json`.
- Étapes : consolider tests/gates → recette IRL bornée et consigner preuves →
  docs/changelog/STATUS → recopier runtime → vérifier état propre.
- Vérification prévue : gates complètes ; recette IRL décrite ci-dessus avec
  commandes/réponses/observations consignées ; absence de régression des
  parcours Prompt/Code/sessions/compaction.

## Critères d'acceptation

- [ ] PRD-027 validé par l'utilisateur (date) avant exécution.
- [ ] Documentation mise à jour et modifications de comportement §3 listées et
      justifiées.
- [ ] Tous les tests/gates au vert ; nouveaux tests couvrant T01–T04.
- [ ] Recette IRL Basalt v0.12 (Qwen + Muse) et scénario hors ligne consignés.
- [ ] Runtime recopié et vérifié ; configs/sessions de test restaurées.
- [ ] `STATUS.md`/`CHANGELOG.md`/PRD mis à jour ; commit atomique
      `[PRD-027/TICKET-06]`.

## Notes / décisions

- Toute différence de comportement constatée en IRL doit être documentée et
  justifiée avant clôture ; si une régression est détectée, s'arrêter et
  arbitrer plutôt que masquer le test.
- Ne pas modifier `~/Dev/Basalt/` ; lecture seule des configs/modèles.
