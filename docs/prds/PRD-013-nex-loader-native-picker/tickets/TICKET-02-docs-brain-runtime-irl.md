# TICKET-02 — Documentation, brain, runtime et validation IRL

- PRD : PRD-013-nex-loader-native-picker
- Statut : à faire
- Dépend de : TICKET-01
- Dernière maj : 2026-12-28

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-013.

## Objectif (atomique)

Le sélecteur natif de `nex_loader` est documenté (README, brain, CHANGELOG,
STATUS), recopié dans le runtime et validé IRL avant clôture du PRD-013.

## Périmètre

- `custom_packs/nex/nex_loader/README.md` : panneau (clic aperçu → sélecteur
  natif navigateur/OS + glisser-déposer via `POST /api/assets`), suppression de
  la mention Tkinter/`/api/assets/pick` pour `nex_loader`.
- `brain/notes/nex-loader.md` : remplacer le flux « clic → `/api/assets/pick`
  (dialogue Tkinter) » par le sélecteur natif ; régénérer `brain/INDEX.md` et
  `brain/LOG.md` (entrée `revise`/`ingest` adaptée) ; `lint.py` au vert.
- `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md`.
- Runtime : copier `custom_packs/nex/` vers `data/custom_nodes/nex/` (sans
  redémarrer ni gérer le serveur SpaghUI).
- Gates : unittest pack + cœur, `node --check` du JS `nex_loader`,
  `check_install.py --mode cuda --require-cuda` (ou `--mode cpu`), lint brain.
- Validation IRL utilisateur après redémarrage SpaghUI : clic sur l'aperçu →
  sélecteur natif navigateur/OS (aucune fenêtre Tkinter), import → aperçu/nom/
  dimensions/hash `source` ; re-sélection du même fichier ; annulation sans
  effet ; drag-drop ; menu contextuel ; lien MaskPro ; contrôle MCP `source`.
- Clôture T02/PRD-013 et mise à jour `STATUS.md`.

Hors périmètre : code Python `nex_loader`, cœur SpaghUI, suppression globale
de Tkinter.

## Plan d'attaque

- Étapes :
  1. Mettre à jour README `nex_loader` et note brain (index/log/lint).
  2. Copier le runtime, lancer les gates.
  3. Annoncer le protocole IRL borné, consigner les preuves et clôturer.
- Vérification prévue : gates vertes + IRL utilisateur documenté dans le
  ticket/PRD.

## Critères d'acceptation

- [ ] PRD-013 validé (date) avant exécution.
- [ ] Docs et brain à jour ; runtime recopié ; gates vertes.
- [ ] IRL validé : sélecteur navigateur/OS (pas Tkinter), import et
      re-sélection, annulation, drag-drop, MaskPro/MCP inchangés.
- [ ] Traces (`STATUS.md`, `CHANGELOG.md`, PRD/tickets) et commits référencés
      `[PRD-013/TICKET-02]`.

## Notes / décisions

<!-- Journal de reprise : preuves IRL, résultats de gates, reste à faire. -->
