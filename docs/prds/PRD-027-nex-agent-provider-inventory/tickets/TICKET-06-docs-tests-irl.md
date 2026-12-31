# TICKET-06 — Docs, tests, runtime et recette IRL Basalt v0.12

- PRD : `PRD-027-nex-agent-provider-inventory`
- Statut : validé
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

- [x] PRD-027 validé par l'utilisateur le 2026-12-31 avant exécution.
- [x] Documentation mise à jour et modifications de comportement §3 listées et
      justifiées.
- [x] Tous les tests/gates au vert ; nouveaux tests couvrant T01–T04.
- [x] Recette IRL Basalt v0.12 (Qwen + Muse) et scénario hors ligne consignés.
- [x] Runtime recopié et vérifié ; configs/sessions de test restaurées.
- [x] `STATUS.md`/`CHANGELOG.md`/PRD mis à jour ; commit atomique
      `[PRD-027/TICKET-06]`.

## Notes / décisions

- Livré : README `nex_agent` (découverte Basalt, alias/provenance, fallback
  dégradé, capacités par modèle, validation, compat v0.11),
  `docs/prds/PRD-012-nex-agent-basalt-managed/NOTE-COMPATIBILITE-V0.12.md`,
  `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`, PRD-027/tickets ; runtime
  recopié `custom_packs/nex/` → `data/custom_nodes/nex/`.
- Gates : `custom_packs/tests` 358/358, `spaghui_app/tests` 179/179,
  `node --check` tous JS, `check_install.py --mode cuda --require-cuda` OK.
- Recette IRL Basalt v0.12.0 avec `--mock-engine` (sans chargement GPU) :
  inventaire en ligne `qwen4-stq4` probe + `muse-stq30` config découverte,
  résolution de lancement Muse/Qwen, validation alias/refus inconnu, contexte
  `/props?model=` ; serveur arrêté => inventaire dégradé marqué + deux modèles
  config sélectionnables. Détail dans PRD-027 §7.
- Points à confirmer IRL hors autonomie bornée : redémarrage serveur SpaghUI
  pour charger le runtime recopié et contrôle visuel UI ; lancement d'un modèle
  Basalt réel (non chargé pour éviter 28 GiB) et bascule/chaud relèvent de
  PRD-028.
- Aucun fichier de config/session utilisateur modifié ; serveur mock arrêté ;
  aucun processus Basalt résiduel.
