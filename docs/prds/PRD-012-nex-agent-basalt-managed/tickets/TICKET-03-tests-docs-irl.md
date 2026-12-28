# TICKET-03 — Tests complémentaires, documentation, runtime et validation IRL

- PRD : PRD-012-nex-agent-basalt-managed
- Statut : validé
- Dépend de : TICKET-02
- Dernière maj : 2026-12-28

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-012.

## Objectif (atomique)

Le provider Basalt géré est documenté, recopié dans le runtime, couvert par les
gates et validé IRL avant clôture du PRD-012.

## Périmètre

- Tests complémentaires : couverture finale des scénarios PRD (unload/release,
  busy, démarrage à la demande, inventaire hors ligne, arrêt propre, reload
  settings, non-régression providers existants).
- Docs : `custom_packs/nex/nex_agent/README.md`, `settings.example.toml`,
  `custom_packs/nex/README.md` si besoin, `CHANGELOG.md`, `STATUS.md`, PRD et
  tickets, `docs/prds/README.md` ; `data/nex_agent/settings.toml` local aligné
  sur `kind = "basalt"` + `directory` + `config` (fichier ignoré).
- Runtime : copier `custom_packs/nex/` vers `data/custom_nodes/nex/` (sans
  redémarrer ni gérer le serveur SpaghUI).
- Gates : unittest pack + cœur, `node --check` si JS modifié,
  `check_install.py --mode cuda --require-cuda` (ou `--mode cpu`), lint brain si
  `brain/` modifié.
- Validation IRL utilisateur après redémarrage : Basalt arrêté au départ de
  SpaghUI puis démarré par le premier message nexAgent ; génération d'image
  après nexAgent sans OOM (VRAM rendue) ; nouveau message → rechargement
  automatique ; bouton « Release local models » et fermeture de modale ;
  arrêt du serveur possédé à la sortie de SpaghUI (aucun processus orphelin).
- Clôture T03/PRD-012 et mise à jour `STATUS.md`.

Hors périmètre : nouvelles fonctionnalités, cœur SpaghUI, téléchargements de
modèles.

## Plan d'attaque

- Étapes :
  1. Compléter tests/docs/config locale.
  2. Copier le runtime, lancer les gates.
  3. Annoncer le protocole IRL borné (serveur SpaghUI à redémarrer par
     l'utilisateur), consigner les preuves et clôturer.
- Vérification prévue : gates vertes + smoke/IRL utilisateur documenté dans le
  ticket/PRD.

## Critères d'acceptation

- [x] PRD-012 validé (2026-12-28) avant exécution.
- [x] Tests/gates verts ; docs et runtime à jour.
- [x] IRL validé : démarrage à la demande, unload avant génération d'image sans
      OOM, rechargement automatique au message suivant, release manuel,
      fermeture/arrêt sans orphelin.
- [x] Traces (`STATUS.md`, `CHANGELOG.md`, PRD/tickets) et commits référencés
      `[PRD-012/TICKET-03]`.

## Notes / décisions

Préparation livrée : README `nex_agent` + `settings.example.toml` alignés sur
`kind = "basalt"` managé (lancement `directory`/`config`, unload `/v1/unload`,
contrat `busy`, logs/superviseur) ; `data/nex_agent/settings.toml` local aligné
(fichier ignoré, `basalt: basalt managed http://127.0.0.1:8081/v1 ~/Dev/Basalt
configs/qwen4-stq40.json`, inventaire hors ligne `qwen4-stq4` source `config`) ;
runtime recopié dans `data/custom_nodes/nex/` ; CHANGELOG à jour. Gates : pack
169/169, cœur 168/168, JS OK, `check_install.py --mode cuda --require-cuda`
OK, lint brain 12 notes / 0 erreur.

**Validation IRL (2026-12-28)** : l'utilisateur a testé le parcours complet
(démarrage à la demande, unload avant génération d'image sans OOM, reprise du
chat avec rechargement automatique, release, fermeture) — « Ça fonctionne ».
Après sortie de SpaghUI, vérifié : aucun processus Basalt ni superviseur
(`pgrep`), port `8081` libre, VRAM ~1 GiB (rendue), log
`data/nex_agent/basalt.log` terminé par `model unloaded`, `stopping`, `stopped`.
T03 et PRD-012 validés.
