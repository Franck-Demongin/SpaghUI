# TICKET-04 — Actions Copier et Utiliser/Valider par réponse

- PRD : PRD-009-nex-agent-prompts-cleanup
- Statut : validé
- Dépend de : TICKET-03
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter avant validation du PRD-009.

## Objectif (atomique)

Chaque réponse de l'assistant porte dans son pied, alignés à droite, les
boutons Copier et Utiliser/Valider ; le bouton Valider global est retiré.

## Périmètre

- `web/nex_agent/index.js` : pied de chaque bulle assistant (messages persistés
  et réponse live terminée) avec **Copier** puis **Utiliser/Valider** alignés à
  droite ; boutons inactifs/absents pendant le stream et pendant une
  finalisation ; bouton Valider global de `.nxa-compose` supprimé ; clic
  Utiliser → finalisation (T03) de **cette réponse précise** → écrit `prompt`,
  ferme l'éditeur ; erreurs affichées, éditeur ouvert ; clic Copier copie le
  contenu brut de la réponse (sans reasoning/stats) avec confirmation/fallback.
- Conservation des actions pour les réponses d'historique après rechargement
  (index/nombre de messages) ; une réponse antérieure reste utilisable après
  des messages suivants (ex. « merci »).
- Tests/validations : JS check, smoke headless (boutons par message, Copier
  presse-papiers, Utiliser une réponse antérieure, validation échouée ne ferme
  pas, streaming/Stop/entrées non régressés).

Hors périmètre : refonte visuelle globale, édition de prompt, historique.

## Plan d'attaque

- Faits : rendu actuel `renderMessages` avec bulles + stats ; bouton
  `.nxa-validate` global ; `validatePrompt` utilise `lastAssistantText`.
- Étapes :
  1. Ajouter le footer par message assistant avec data-index/content et
     styles discrets alignés à droite.
  2. Supprimer le bouton global et brancher Utiliser sur l'API finalisation
     avec la réponse choisie.
  3. Ajouter Copier (navigator.clipboard + fallback) et gestion des états
     (stream/finalisation/erreurs).
  4. Smoke headless + JS check.
- Vérification prévue : headless contre serveur local, réponses multiples.

## Critères d'acceptation

- [ ] PRD validé et tickets vérifiés (date).
- [ ] Boutons Copier + Utiliser/Valider alignés à droite dans chaque pied de
      réponse assistant ; aucun bouton Valider global restant.
- [ ] Utiliser une réponse antérieure écrit son prompt final et ferme
      l'éditeur ; erreur → éditeur ouvert, rien d'écrit.
- [ ] Copier met le contenu brut dans le presse-papiers.
- [ ] Streaming/Stop/entrées/sessions non régressés ; JS valide ; smoke OK.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit `[PRD-009/TICKET-04]`.

## Notes / décisions

Implémenté dans `web/nex_agent/index.js` : footer `.nxa-msg-footer` aligné à droite par réponse assistant (Copier + Utiliser), bouton global retiré, Copier = contenu brut sans traitement, Utiliser → `/api/nex_agent/finalize` sur la réponse choisie, boutons désactivés pendant stream/validation, erreurs/statuts gérés. JS check OK ; smoke headless en T05.
