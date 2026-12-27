# TICKET-02 — Garde-fous ressources locales / VRAM

- PRD : PRD-007-nex-agent-poc
- Statut : validé
- Dépend de : TICKET-01
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation explicite
> du PRD-007 par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

Le socle providers applique et teste les garde-fous de ressources locales
(exclusivité locale, déchargement Ollama, cycle de vie PolyStrata `managed`,
plafond de concurrence) sans charger de modèle réel.

## Périmètre

- Modules providers du pack (`custom_packs/nex/nex_agent/providers/`) :
  - résolution `local` (déclaration provider/modèle, suffixe `cloud` fin de
    nom, défaut prudent local) et garde-fou « un seul couple local distinct » ;
  - `release_ollama_models` (`/api/ps` puis `/api/generate` vide
    `keep_alive: 0`) ;
  - cycle de vie `managed` PolyStrata : lancement du serveur local via
    `directory`/`command`, sonde `/health`, capacité `/props`, `parallel`,
    bascule à chaud si supportée, arrêt propre des processus possédés ;
  - `lifecycle = external` (sonde seule) et `remote` (clé requise) ;
  - plafond de concurrence (`max_concurrent` sinon sonde capacité sinon 1).
- Tests sans réseau/GPU : `custom_packs/tests/test_nex_agent_resources.py`
  (probes et lancement mockés/injectés).
- Documentation des limites VRAM de SpaghUI dans le futur README (T05) :
  citer `brain/notes/memoire-vram-ram-workflows.md` (pas de hook fin de run,
  caches persistants ; pas d'éviction des modèles de diffusion en v0).

Hors périmètre : éviction des caches de diffusion, lancement réel d'un modèle
durant les tests, modification du cœur.

## Plan d'attaque

- Contexte / faits observés (`ETUDE-001` §2.1) :
  - AI_Studio `providers.py::check_local_exclusivity`,
    `_release_competing_local_resources`, `concurrency_limit` ;
  - `providers_upstream.py::release_ollama_models` (déchargement documenté
    Ollama) et `switch_polystrata_model` / `select_upstream_model` ;
  - `providers_adapters.py::PolystrataAdapter._ensure_upstream`
    (`strata.py serve --profile ... --port ... --parallel ... --quiet`),
    `OllamaNativeAdapter.release_competing_resources` ;
  - SpaghUI n'a pas de hook de libération global ; les caches de diffusion
    persistent entre runs → le PoC ne doit pas les toucher.
- Étapes :
  1. Porter les helpers de résolution `local`, exclusivité, concurrence et
     libération des ressources locales dans le socle du pack.
  2. Porter le cycle de vie `managed` minimal pour PolyStrata (lancement,
     sondes, arrêt ; hooks injectables pour les tests) ; vérifier les
     commandes réelles une seule fois en IRL bornée en T05.
  3. Implémenter le déchargement Ollama avant changement de provider local et
     à la fermeture/libération demandée ; journaliser les modèles déchargés.
  4. Tests : deux couples locaux → erreur explicite ; couple local + cloud →
     autorisé ; suffixe `cloud` → non local ; `release_ollama_models` avec
     réponses mockées (aucun appel réseau réel) ; lancement PolyStrata mocké
     avec vérification des arguments (`--parallel`, port) et arrêt ; plafond
     concurrence (`max_concurrent` / sonde / défaut 1).
- Vérification prévue : `.venv/bin/python -m unittest custom_packs.tests.test_nex_agent_resources -v`
  + suite pack complète ; vérifier qu'un test d'exclusivité échoue si le
  garde-fou est retiré.

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur (2026-12-27) avant exécution.
- [x] Plus d'un couple local distinct → erreur explicite testée.
- [x] Déchargement Ollama (`keep_alive: 0`) implémenté et testé sur mocks.
- [x] Cycle de vie PolyStrata `managed`/`external`/`remote` couvert par tests
      (sans lancer de serveur en test).
- [x] Aucun téléchargement/chargement de modèle en test ; aucun accès réseau.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit atomique
      `[PRD-007/TICKET-02]`.

## Notes / décisions

- `custom_packs/nex/nex_agent/providers/resources.py` : `release_ollama_models`
  (`/api/ps` puis `/api/generate` vide `keep_alive: 0`), inventaire/selection
  upstream PolyStrata (`strata.py models list --installed --output json`),
  `upstream_command` (`strata.py serve --profile ... --port ... --parallel ...
  --quiet`), `switch_polystrata_model` (`/api/models/load`), `launch_upstream`.
- Garde-fous : `check_local_exclusivity` (un seul couple local distinct),
  `resolve_local` (override modèle > suffixe `cloud` > provider > défaut local),
  `concurrency_limit` (`max_concurrent` > sonde `/props` > 1), libération des
  ressources concurrentes avant lancement `managed` (Ollama déchargé), arrêt du
  serveur possédé si le modèle servi ne correspond pas.
- Tests : `custom_packs/tests/test_nex_agent_resources.py` (11 tests, mocks
  uniquement, aucun sous-processus réel ni réseau). Pack 58/58 ; cœur 168/168.
- Limite v0 documentée (T05) : aucune éviction des caches de diffusion
  SpaghUI ; seuls les providers locaux sont coordonnés.
