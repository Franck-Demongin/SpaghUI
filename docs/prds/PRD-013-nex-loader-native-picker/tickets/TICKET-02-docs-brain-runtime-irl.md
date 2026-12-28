# TICKET-02 — Documentation, brain, runtime et validation IRL

- PRD : PRD-013-nex-loader-native-picker
- Statut : en cours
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

- [x] PRD-013 validé (2026-12-28) avant exécution.
- [x] Docs et brain à jour ; runtime recopié ; gates vertes.
- [ ] IRL validé : sélecteur navigateur/OS (pas Tkinter), import et
      re-sélection, annulation, drag-drop, MaskPro/MCP inchangés.
- [ ] Traces (`STATUS.md`, `CHANGELOG.md`, PRD/tickets) et commits référencés
      `[PRD-013/TICKET-02]`.

## Notes / décisions

Préparation livrée : README `nex_loader` mis à jour (sélecteur natif
navigateur/OS + drag-drop, plus de Tkinter) ; `brain/notes/nex-loader.md`
actualisé (flux Tkinter remplacé par `<input type="file">`/`POST /api/assets`),
`brain/INDEX.md` régénéré et entrée `revise` ajoutée à `brain/LOG.md` ;
`CHANGELOG.md` mis à jour ; runtime recopié dans `data/custom_nodes/nex/`.
Gates : pack 172/172, cœur 168/168, `node --check` JS `nex_loader` OK,
`check_install.py --mode cuda --require-cuda` OK, lint brain 12 notes /
0 erreur.

**En attente IRL utilisateur** (redémarrage SpaghUI requis) :
1. Cliquer sur l'aperçu de `nexLoader` → sélecteur de fichier natif
   navigateur/OS (aucune fenêtre Tkinter), choisir une image → aperçu, nom,
   dimensions et `source` (hash) mis à jour.
2. Rechoisir le même fichier → l'import se déclenche à nouveau.
3. Annuler le dialogue → aucun changement d'état ni statut bloqué.
4. Glisser-déposer une image, menu contextuel (Copy/Open/MaskPro), MCP
   `source` → inchangés.
