# TICKET-01 — Prompt store externalisé et overrides utilisateur

- PRD : PRD-009-nex-agent-prompts-cleanup
- Statut : à faire
- Dépend de : —
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter avant validation du PRD-009.

## Objectif (atomique)

Tous les prompts LLM par défaut vivent dans `custom_packs/nex/nex_agent/prompts/`
et peuvent être surchargés dans `data/nex_agent/prompts/` via un chargeur
validé, sans aucune chaîne de prompt codée en dur.

## Périmètre

- `custom_packs/nex/nex_agent/prompts/` : manifeste (profils → fichiers,
  validateurs) + prompts par défaut (profils `text`/`ideogram46_json`, étapes
  réparation/nettoyage, gabarits de composition hiérarchique).
- `prompt_store.py` (ou extension de `prompts.py`) : chargement des défauts et
  overrides `data/nex_agent/prompts/` (même arborescence), résolution
  utilisateur > défaut, confinement des chemins, validation UTF-8/taille,
  rechargement (mtime/à l'usage), erreurs explicites, liste des profils pour
  l'UI.
- Remplacement des constantes codées en dur (`TEXT_SYSTEM`, `IDEOGRAM_SYSTEM`,
  gabarits de composition/réparation) par la lecture des fichiers ; `prompts.py`
  ne garde que logique/validation.
- Tests sans GPU : chargement défauts, override, fichier absent/invalide,
  traversée refusée, rechargement, manifeste invalide.

Hors périmètre : hiérarchie complète (T02), nettoyage (T03), UI (T04),
édition UI des prompts.

## Plan d'attaque

- Faits : `prompts.py` contient les prompts en dur ; `data/nex_agent/` existe
  (settings/sessions) ; pack source copié vers `data/custom_nodes/nex/`.
- Étapes :
  1. Définir l'arborescence + manifeste + placeholders (`{{instructions}}`,
     `{{source_prompt}}`, `{{previous}}`, `{{errors}}`).
  2. Implémenter le chargeur/override avec confinement/validation/cache.
  3. Brancher profils et prompts d'étapes existants sur les fichiers ; retirer
     les chaînes en dur.
  4. Tests et README (structure, overrides, variables).
- Vérification prévue : `unittest` pack/cœur, tests dédiés loader.

## Critères d'acceptation

- [ ] PRD validé et tickets vérifiés (date).
- [ ] Aucun prompt LLM codé en dur restant dans le Python du nœud.
- [ ] Overrides `data/nex_agent/prompts/` prioritaires sur les défauts ;
      chemins confinés, manifeste/fichiers validés, erreurs explicites.
- [ ] Rechargement sans redémarrage ; tests sans GPU verts ; gates pack + cœur.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit `[PRD-009/TICKET-01]`.

## Notes / décisions

À remplir à l'exécution.
