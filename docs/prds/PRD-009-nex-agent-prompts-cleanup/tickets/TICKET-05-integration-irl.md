# TICKET-05 — Intégration runtime, documentation et validation IRL

- PRD : PRD-009-nex-agent-prompts-cleanup
- Statut : validé
- Dépend de : TICKET-01, TICKET-02, TICKET-03, TICKET-04
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter avant validation du PRD-009.

## Objectif (atomique)

Le pack avec prompts externalisés, hiérarchie, nettoyage et actions par réponse
est copié dans le runtime, documenté et validé par smoke/IRL avant clôture.

## Périmètre

- Copie runtime `custom_packs/nex/` → `data/custom_nodes/nex/` ; créer/exemple
  de dossier `data/nex_agent/prompts/` (README/README des overrides) ;
  redémarrage SpaghUI + reload page.
- Documentation : `custom_packs/nex/nex_agent/README.md` (structure
  `prompts/`, overrides, manifeste, placeholders, hiérarchie, nettoyage
  déterministe, `jsonschema`, boutons Copier/Utiliser par réponse), READMEs pack,
  `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md`.
- Validation : smoke headless (override utilisateur pris en compte, réponse
  antérieure utilisée, Copier, erreurs), IRL borné (chat multi-tours, « merci »
  après bon prompt puis Utiliser la réponse antérieure, profil JSON valide/
  invalide, Copier réponse brute), gates pack + cœur + JS.
- Clôture T05/PRD-009 sur validation utilisateur.

Hors périmètre : modification du cœur, nouveaux profils/outils, édition UI des
prompts.

## Plan d'attaque

- Étapes :
  1. README + docs/traces.
  2. Copie runtime + gates.
  3. Smoke/IRL et consignation ; corrections bornées au pack.
  4. Clôture sur accord utilisateur.
- Vérification prévue : gates + smoke + IRL ; `git status`.

## Critères d'acceptation

- [x] PRD validé et tickets vérifiés (date).
- [x] Runtime copié ; prompts par défaut/overrides opérationnels.
- [x] Smoke/IRL : boutons par réponse, réponse antérieure, Copier, nettoyage ;
      non-régression chat/Stop/Valider/sessions.
- [x] Gates vertes ; documentation à jour ; validation utilisateur ; commit
      `[PRD-009/TICKET-05]` ; clôture PRD.

## Notes / décisions

Intégration technique faite : runtime `data/custom_nodes/nex/` recopié, SpaghUI
redémarré sur 8189, docs README/CHANGELOG/STATUS mises à jour, gates vertes
(121 tests pack, 168 tests cœur, JS OK, `check_install.py --mode cuda
--require-cuda` OK), smoke headless OK (boutons par réponse, Copier brut,
Utiliser une réponse antérieure, bouton global absent, finalize déterministe).
Validation IRL utilisateur confirmée le 2026-12-27 (« fonctionne très bien ») ;
ajout post-IRL d'une modal de progression pendant la préparation (spinner,
message Ideogram 4.6/reformatage, chrono synchronisé), smoke headless OK.
T05/PRD-009 clôturés.
