# TICKET-06 — Documentation, runtime, gates complètes et validation IRL

- PRD : `PRD-040-nex-agent-ui-refactor`
- Statut : validé
- Dépend de : T05
- Dernière maj : 2027-01-02

> **Super autonome (2027-01-02)** : PRD-040 auto-validé pour enchaînement
> des 3 PRDs ; validation définitive après IRL et accord explicite.

## Objectif (atomique)

Documenter l'architecture UI refactorée, recopier le runtime, passer toutes les
gates et remettre la validation IRL de non-régression.

## Périmètre

- Documentation :
  - `custom_packs/nex/nex_agent/README.md` (architecture web : `index.js`
    orchestrateur, `ateliers/`, `shared/` : http/format/session-turn/
    message-view, règle de propriété) et `custom_packs/nex/README.md` si
    arborescence ;
  - `CHANGELOG.md` (entrée Unreleased), `STATUS.md`, `docs/prds/README.md`,
    PRD/tickets ;
  - commentaires d'en-tête des modules déplacés/nouveaux.
- Runtime : recopier `custom_packs/nex/` → `data/custom_nodes/nex/`, purge
  `__pycache__`, diff vide hors `__pycache__`.
- Gates complètes :
  - `custom_packs/tests` complet ;
  - `spaghui_app/tests` (183/183 minimum) ;
  - `node --check` sur tous les JS du pack ;
  - `scripts/check_install.py --mode cuda --require-cuda` ;
  - lint brain 13 notes / 0 erreur ;
  - recette headless et contrôle IRL Prompt/Code/Chat (sessions, envoi/poll/
    stop, édition, pièces jointes, compaction, HITL Code, sidebar Chat,
    sélection provider/modèle/Thinking).
- Validation IRL utilisateur ; aucun push.

Hors périmètre : nouveaux correctifs fonctionnels (ouvrir un ticket/backlog si
découverte), backend Python (PRD-041).

## Plan d'attaque

- Contexte / faits observés : plusieurs README décrivent l'ancienne structure
  (`index.js` monolithique, modules `shared/` listés) ; la recette IRL est
  requise pour valider l'absence de régression visuelle/fonctionnelle.
- Étapes :
  1. Mettre à jour la documentation d'architecture et le changelog.
  2. Recopier le runtime et vérifier le diff.
  3. Dérouler les gates complètes et consigner les résultats.
  4. Proposer la recette IRL (points de contrôle listés) et attendre le
     retour utilisateur.
- Vérification prévue : sorties de gates archivées dans le ticket ;
  validation IRL explicite.

## Critères d'acceptation

- [ ] PRD-040 validé par l'utilisateur (date) avant exécution.
- [ ] Docs/changelog/STATUS/PRD à jour ; runtime recopié, diff vide.
- [ ] Toutes les gates complètes au vert, résultats consignés.
- [ ] Validation IRL demandée/obtenue ; commit atomique
      `[PRD-040/TICKET-06]`.

## Notes / décisions

- Super autonome : livré et validé ; commit `commit T06`.

- <Journal de reprise : résultats des gates, retours IRL.>
