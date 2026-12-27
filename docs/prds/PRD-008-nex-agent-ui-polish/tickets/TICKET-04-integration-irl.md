# TICKET-04 — Intégration runtime, documentation et validation IRL

- PRD : PRD-008-nex-agent-ui-polish
- Statut : à faire
- Dépend de : TICKET-01, TICKET-02, TICKET-03
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-008
> et vérification des tickets par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

Le pack `nex` avec entrées, polish UI et statistiques est copié dans le runtime,
documenté, validé par smoke headless et IRL borné, prêt pour la clôture du
PRD-008.

## Périmètre

- Copie runtime `custom_packs/nex/` → `data/custom_nodes/nex/` (ignorée) ;
  rappel : redémarrage SpaghUI pour le code pack, reload page pour le JS.
- Documentation :
  - `custom_packs/nex/nex_agent/README.md` : entrées `source_prompt` /
    `instructions` (champs + sockets, priorité valeur liée, injection system
    prompt chat/reformatage), bouton unique Envoyer/Arrêter, textarea 3→10
    lignes, statistiques (source par provider, fallback estimé/`—`),
    historique (50 sessions / 20 messages / purge mtime / sélecteur) ;
  - `custom_packs/nex/README.md`, `custom_packs/README.md` si besoin ;
  - `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md`.
- Validation IRL bornée :
  - smoke headless Firefox sur le serveur local : zones
    `source_prompt`/`instructions` éditables et persistées + valeur liée
    prioritaire (test avec un nœud text câblé si possible) ; injection visible
    dans system prompt (via réponse ou test mocké) ; bouton unique + bascule
    Envoyer/Arrêter ; textarea dimensions/scroll ; streaming non régressé ;
    stats affichées sous la réponse et après reload ;
  - vérification Python : `unittest discover -s custom_packs/tests`,
    `unittest discover -s spaghui_app/tests`, `node --input-type=module
    --check` ;
  - IRL utilisateur : chat avec prompt à améliorer + instructions, Valider,
    session rechargée avec stats visibles ; Ollama/OpenCode/PolyStrata selon
    disponibilité ; aucune modification hors périmètre (`git status`).
- Clôture PRD sur validation utilisateur.

Hors périmètre : modification du cœur, nouveaux providers/profils, changement
des limites de sessions sans décision, outils agentiques.

## Plan d'attaque

- Étapes :
  1. Compléter README + docs/CHANGELOG/STATUS/PRD/tickets.
  2. Copier runtime et lancer gates complètes.
  3. Smoke headless + IRL borné (durées courtes), consigner preuves et limites
     (stats indisponibles par provider, etc.).
  4. Corriger les écarts dans le périmètre pack, puis clôture sur accord
     utilisateur.
- Vérification prévue : gates + smoke + IRL ; `git status` limite les fichiers
  modifiés à `custom_packs/nex/`, `custom_packs/tests/`, docs et runtime `data/`.

## Critères d'acceptation

- [ ] PRD parent validé et tickets vérifiés par l'utilisateur (date).
- [ ] Runtime copié ; entrées/UI/stats opérationnels après restart/reload.
- [ ] Smoke + IRL consignés ; streaming, Valider et sessions non régressés ;
      migration/restauration des sessions existantes intacte.
- [ ] Gates vertes (pack + cœur + JS) ; documentation et traces à jour.
- [ ] Validation IRL utilisateur ; commit `[PRD-008/TICKET-04]` ; clôture PRD.

## Notes / décisions

À remplir à l'exécution.
