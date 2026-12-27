# TICKET-02 — Hiérarchie et composition des instructions

- PRD : PRD-009-nex-agent-prompts-cleanup
- Statut : à faire
- Dépend de : TICKET-01
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter avant validation du PRD-009.

## Objectif (atomique)

Le system prompt et les prompts d'étape composent les couches d'instructions
dans un ordre hiérarchique explicite et externalisé (format/profil >
instructions utilisateur > prompt d'étape > source_prompt comme données).

## Périmètre

- Gabarits externalisés dans `prompts/` pour les couches et leur assemblage
  (labels/sections ordonnés, délimiteurs de données pour `source_prompt`).
- `compose_system_prompt` (ou équivalent) : applique l'ordre validé §5, échappe
  ou délimite les contenus utilisateur pour ne pas les confondre avec des
  instructions ; vide = comportement par défaut inchangé sur le fond ;
  placeholders sûrs.
- Mise à jour des appels chat, réparation et (à venir) nettoyage ; profils
  `text`/`ideogram46_json` et modes futurs branchés sur les prompts de tâche.
- Tests : ordre des sections, conflits attendus (format prioritaire),
  instructions/source absents ou présents, caractères spéciaux/placeholders,
  non-régression payload sans entrées.

Hors périmètre : choix du nettoyage LLM (T03), UI (T04), nouveaux profils.

## Plan d'attaque

- Faits : `compose_system_prompt` actuel concatène profil + `Additional
  instructions:` + `Prompt to improve:` ; `repair_prompt_text` a son gabarit.
- Étapes :
  1. Définir/fichiers de couches et l'ordre validé §5.
  2. Implémenter la composition sûre avec placeholders bornés.
  3. Brancher chat/réparation/nettoyage ; documenter la hiérarchie.
  4. Tests dédiés.
- Vérification prévue : `unittest` pack/cœur, inspection du system prompt
  résultant dans les tests.

## Critères d'acceptation

- [ ] PRD validé et tickets vérifiés (date).
- [ ] Hiérarchie explicite appliquée (format > instructions utilisateur >
      étape > source comme données) et documentée.
- [ ] Gabarits 100 % externalisés ; contenus utilisateur délimités sans
      injection d'instructions.
- [ ] Tests verts sans GPU ; gates pack + cœur.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit `[PRD-009/TICKET-02]`.

## Notes / décisions

À remplir à l'exécution.
