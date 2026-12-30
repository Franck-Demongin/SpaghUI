# TICKET-04 — Docs, tests, runtime et recette IRL

- PRD : `PRD-026-nex-agent-session-ownership`
- Statut : à faire
- Dépend de : T03
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation explicite du
> PRD-026.

## Objectif (atomique)

Documenter, vérifier et livrer la refonte (runtime recopié, gates et recette IRL bornée sur le scénario fautif).

## Périmètre

- Documentation : README `custom_packs/nex/nex_agent/README.md` (propriétaires
  atelier/session/nœud, config de session, API scopée, sans legacy),
  `CHANGELOG.md`, `STATUS.md`, `PRD.md`/tickets, `docs/prds/README.md`.
- Recopie du runtime `custom_packs/nex/` → `data/custom_nodes/nex/`.
- Gates complètes : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `scripts/check_install.py --mode cuda --require-cuda`, lint brain si notes.
- Recette IRL bornée : serveur local, session `s_735...` / nœud FIBO Turbo :
  changement provider/modèle/thinking → JSON de session mis à jour
  immédiatement ; fermer/rouvrir → valeurs conservées ; sélection d'une autre
  session/atelier → config de celle-ci ; sans session → défauts providers ;
  compaction/ressources non régressées ; vérifier absence de `busy_servers`
  après test.
- Consignation des preuves dans le PRD (§7) et `STATUS.md`.

Hors périmètre : tout nouveau changement fonctionnel hors correctifs de recette
mineurs justifiés dans le PRD.

## Plan d'attaque

- Contexte / faits observés : le scénario fautif initial est le nœud FIBO Turbo
  local lié à `s_735257cf48094453` (`ollama/gemma4:e4b/on`) ; les tests IRL
  compaction/ressources existent dans `tmp/recette_*`.
- Étapes :
  1. Mettre à jour la doc et les traces.
  2. Recopier le runtime et redémarrer le serveur.
  3. Exécuter les gates complètes.
  4. Scénario IRL borné (sans téléchargement/benchmark) et consignation.
- Vérification prévue : sorties de gates, JSON de session avant/après
  changement, valeurs des sélecteurs après réouverture, changement
  atelier/session, non-régression compaction/ressources.

## Critères d'acceptation

- [ ] PRD parent validé par l'utilisateur (date) avant exécution.
- [ ] Docs/README/CHANGELOG/STATUS/PRD mis à jour.
- [ ] Runtime recopié dans `data/custom_nodes/nex/` et serveur redémarré.
- [ ] Gates complètes au vert (résultats consignés).
- [ ] Recette IRL observée : changement immédiatement persisté, réouverture
      conservée, config par session/atelier, défauts sans session, non-régression
      compaction/ressources, aucun `busy_servers`.
- [ ] Preuves consignées dans PRD §7 et `STATUS.md`.
- [ ] Commit atomique référencé `[PRD-026/TICKET-04]`.

## Notes / décisions

- À remplir pendant l'exécution (résultats des gates/IRL, éventuels écarts de
  recette corrigés et justifiés).
