# TICKET-05 — Intégration pack `nex`, documentation et validation IRL

- PRD : PRD-007-nex-agent-poc
- Statut : à faire
- Dépend de : TICKET-01, TICKET-02, TICKET-03, TICKET-04
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation explicite
> du PRD-007 par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

Le pack `nex` avec `nex_agent` est copié dans le runtime, documenté et validé
par un smoke IRL borné (chat multi-tour multi-providers, libération locale,
injection avec undo), gates vertes.

## Périmètre

- Documentation : `custom_packs/nex/README.md` (nœud ajouté),
  `custom_packs/nex/agent/README.md` (configuration `settings.toml`, kinds,
  capacités, secrets, limites VRAM avec renvoi à
  `brain/notes/memoire-vram-ram-workflows.md`, utilisation modale, dépannage
  MCP Live, attribution MIT AI_Studio) ; exemple de configuration sans secrets.
- Copie runtime `custom_packs/nex/` → `data/custom_nodes/nex/` (ignorée) +
  activation déjà en place dans `data/custom_nodes_manager.json` ; rappel du
  restart obligatoire.
- Validation IRL bornée et annoncée :
  - démarrage avec le pack chargé (vérifier la ligne `[Custom Nodes] nex … [OK]`) ;
  - chat multi-tour sur Ollama local (modèle texte installé) ;
  - second provider : OpenAI-compatible local ou OpenCode Go si une clé est
    disponible (sinon documenter comme non testé IRL) ; Polystrata si
    l'installation locale est prête ;
  - libération Ollama (`keep_alive: 0`) vérifiée via `/api/ps` avant/après ;
  - injection d'un prompt Ideogram 4.6 valide dans un nœud texte d'un onglet
    ouvert + undo, puis repli copie avec MCP Live désactivé.
- Traces : `STATUS.md`, `CHANGELOG.md`, PRD §7, `docs/prds/README.md`, notes
  éventuelles dans `brain/` si connaissance durable nouvelle (limites VRAM,
  contrat bridge).

Hors périmètre : modifications du cœur, nouveaux profils/outils, benchmark de
performance long, téléchargement de modèle.

## Plan d'attaque

- Contexte / faits observés :
  - README/conventions du pack `nex` (`custom_packs/README.md`,
    `custom_packs/nex/README.md`) ; runtime ignoré sous `data/` ;
  - gates : `.venv/bin/python -m unittest discover -s custom_packs/tests`,
    `.venv/bin/python -m unittest discover -s spaghui_app/tests`,
    `.venv/bin/python scripts/check_install.py --mode cuda --require-cuda`
    (optionnel si CUDA disponible) ;
  - le restart du serveur est nécessaire pour charger le nouveau type de nœud
    (`CustomNodesManager` lit au démarrage).
- Étapes :
  1. Compléter README du pack + README du nœud + exemple `settings.toml`.
  2. Copier le pack dans `data/custom_nodes/nex/` ; vérifier l'activation ;
     redémarrer l'application (sur accord utilisateur si le serveur tourne en
     dev) et lire le log de chargement.
  3. Dérouler le smoke IRL borné (durées courtes, pas de gros modèle) et
     consigner les preuves (réponses, `/api/ps`, succès/undo injection).
  4. Corriger les éventuels écarts (dans le périmètre du pack uniquement) et
     mettre à jour tests/docs.
  5. Mettre à jour `STATUS.md`, `CHANGELOG.md`, PRD §7 et
     `docs/prds/README.md` ; clôturer le PRD sur accord utilisateur.

## Critères d'acceptation

- [ ] PRD parent validé par l'utilisateur (date) avant exécution.
- [ ] Pack chargé au démarrage sans erreur ; `nex_agent` visible dans la
      bibliothèque de nœuds.
- [ ] Smoke IRL consigné : chat multi-tour, au moins Ollama local + un second
      provider ou mention explicite du non-testé (clé/installation absente).
- [ ] Libération Ollama observée (ou limites documentées) ; aucune régression
      des nœuds `nex_loader`/`nex_ksampler`.
- [ ] Injection + undo validés, repli copie validé.
- [ ] Gates vertes : tests pack + cœur ; aucune modification hors périmètre
      (`git status` le confirme).
- [ ] Traces mises à jour ; commit atomique `[PRD-007/TICKET-05]`.

## Notes / décisions

À remplir à l'exécution.
