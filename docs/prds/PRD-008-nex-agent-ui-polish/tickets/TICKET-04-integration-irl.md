# TICKET-04 — Intégration runtime, documentation et validation IRL

- PRD : PRD-008-nex-agent-ui-polish
- Statut : à faire
- Dépend de : TICKET-01, TICKET-02, TICKET-03
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation explicite
> du PRD-008 par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

Le pack `nex` avec les entrées, le polish UI et les statistiques est copié dans
le runtime, documenté, validé par smoke headless/IRL borné et prêt pour la
clôture du PRD-008.

## Périmètre

- Copie runtime `custom_packs/nex/` → `data/custom_nodes/nex/` (ignorée),
  rappel redémarrage SpaghUI + reload page pour le JS.
- Documentation : `custom_packs/nex/nex_agent/README.md` (entrées
  `source_prompt`/`instructions`, injection system prompt, stats et limites par
  provider, bouton/textarea, historique 50 sessions/20 messages), READMEs
  pack, `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md`.
- Validation IRL bornée :
  - smoke headless Firefox : entrées éditables, injection dans le prompt
    (vérif via réponse ou capture), bouton unique/états, textarea dimensions,
    stats affichées sous message ; streaming non régressé ;
  - IRL utilisateur : chat avec entrées remplies, Valider, session persistée
    avec stats après reload, Ollama/OpenCode/PolyStrata selon disponibilité ;
    aucun fichier hors périmètre (`git status`).
- Gates : `unittest discover -s custom_packs/tests`,
  `unittest discover -s spaghui_app/tests`, JS `node --input-type=module
  --check`.
- Clôture PRD sur validation utilisateur.

Hors périmètre : nouveaux providers/profils, changements de rétention sessions
sans décision, core.

## Plan d'attaque

- Étapes :
  1. Compléter README nœud/pack + CHANGELOG/STATUS/PRD/tickets.
  2. Copier runtime et lancer gates complètes.
  3. Smoke headless + IRL borné (durée courte), consigner preuves/limites
     (stats indisponibles par provider, etc.).
  4. Corriger écarts dans le périmètre pack, puis clôture sur accord
     utilisateur.
- Vérification prévue : gates + smoke + IRL ; `git status`.

## Critères d'acceptation

- [ ] PRD parent validé par l'utilisateur (date) avant exécution.
- [ ] Runtime copié ; entrées/UI/stats opérationnels après restart/reload.
- [ ] Smoke + IRL consignés ; streaming/Valider/sessions non régressés.
- [ ] Gates vertes ; documentation et traces à jour.
- [ ] Validation IRL utilisateur pour clôture ; commit
      `[PRD-008/TICKET-04]`.

## Notes / décisions

À remplir à l'exécution.
