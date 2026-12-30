# TICKET-04 — Affichage lecture seule de l'évolution du contexte

- PRD : `PRD-023-nex-agent-context-observability`
- Statut : à faire
- Dépend de : T02, T03
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-023.

## Objectif

Afficher en lecture seule, dans la ligne de stats des réponses (Prompt et
Code), l'évolution du contexte par rapport au maximum autorisé, à partir des
données des tickets T02/T03.

## Périmètre

- Backend (`runtime.py`/`sessions.py`/routes) : exposer dans `/poll` et dans
  les messages persistés les champs nécessaires à l'affichage : usage contexte
  du dernier appel (provider ou estimé), capacité (`window`, `source`),
  pourcentage ; aucun nouveau contenu.
- UI (`custom_packs/nex/web/nex_agent/index.js` et
  `ateliers/code.js`, styles partagés) :
  - ligne de stats complétée : ex. `contexte : 8 102 / 32 768 (25 %)` ;
  - si chiffre provider absent : `≈ 8 240 / 32 768 (25 %) (estimé)` ;
  - si capacité `source = default` : mention discrète (ex. `max par défaut`) ;
  - aucune interaction, aucun réglage, aucun déclenchement ; pas de contenu
    modèle dans le DOM (textContent uniquement) ; affichage identique en
    historique (message persisté) et en fin de tour live.
- Tests statiques UI (présence des libellés/formatage, cas provider/estimé/
  défaut, absence de contrôle) + tests Python payload `/poll`/session.

Hors périmètre : surcharge UI de la fenêtre, alertes/seuils, compaction,
toute action utilisateur.

## Plan d'attaque

- Contexte / faits : `statsLine()` existe en double dans `index.js` et
  `ateliers/code.js` et affiche `E/S input/output tokens` + `tok/s` ;
  `turn_state()` renvoie le dict du tour ; `append_message` stocke `stats`.
- Étapes :
  1. Stabiliser le contrat de payload contexte (dernier appel + capacité) côté
     backend.
  2. Ajouter le formatage lecture seule dans les deux UIs.
  3. Tests statiques + payloads.

## Critères d'acceptation

- [ ] PRD-023 validé par l'utilisateur (date) avant exécution.
- [ ] Ligne de stats (Prompt et Code) affiche contexte utilisé / maximum
      autorisé + pourcentage, avec marqueurs estimé/défaut corrects.
- [ ] Affichage identique en live et à la relecture de session.
- [ ] Aucun comportement de régulation ni contrôle interactif ajouté.
- [ ] Tests ajoutés ; gates au vert (`custom_packs/tests`, `spaghui_app/tests`,
      `node --check`).
- [ ] Traces mises à jour (`STATUS.md`, PRD §6, CHANGELOG si notable).
- [ ] Commit atomique `[PRD-023/TICKET-04]`.

## Notes / décisions

- Décision ETUDE-004 : observer l'évolution par rapport au maximum autorisé,
  en lecture seule, sans rien décider.
