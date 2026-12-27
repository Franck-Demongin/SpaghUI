# TICKET-01 — Prompt store externalisé et overrides utilisateur

- PRD : PRD-009-nex-agent-prompts-cleanup
- Statut : à faire
- Dépend de : —
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter avant validation du PRD-009.

## Objectif (atomique)

Tous les prompts LLM par défaut vivent dans `custom_packs/nex/nex_agent/prompts/`
sous forme de fichiers `.md`, décrits par un manifeste TOML obligatoire et
validé (source de vérité UI), avec overrides utilisateur `.md` dans
`data/nex_agent/prompts/` ; aucune chaîne de prompt codée en dur.

## Périmètre

- `prompts/manifest.toml` : `version`, `[system] base`, `[tasks.repair]`,
  `[tasks.cleanup]`, `[outputs.<id>]` (`label`, `description`, `file`,
  `structured`, et pour les structures `format`, `schema`, `validator`),
  `variables` autorisées par prompt ; identifiants inconnus/refs invalides ⇒
  erreur fail-fast.
- Fichiers `.md` par défaut : `system/agent.md` (socle), `outputs/text.md`,
  `outputs/ideogram46_json.md`, `tasks/repair.md`, `tasks/cleanup.md` ;
  schémas JSON dans `prompts/schemas/` (`ideogram46.schema.json`).
- Loader (`prompt_store.py` ou extension de `prompts.py`) : défauts + overrides
  `data/nex_agent/prompts/<même chemin>.md`, priorité utilisateur > défaut,
  chemins confinés, `.md` seuls, UTF-8, non vide, ≤ 256 Kio, placeholders
  bornés aux `variables` déclarées, aucun contrôle Markdown/sémantique ;
  relecture par mtime/à l'usage ; erreurs explicites (fichier + raison, pas de
  repli silencieux) ; payload UI des outputs depuis le manifeste.
- Remplacement des constantes en dur (`TEXT_SYSTEM`, `IDEOGRAM_SYSTEM`,
  `PROFILES`, gabarits de composition/réparation) ; `prompts.py` ne garde que
  logique/validation.
- Tests sans GPU : chargement défauts, override, fichier absent/vide/non-UTF-8/
  trop gros, traversée refusée, `.md` imposé, manifeste invalide, rechargement,
  schéma/validateur cohérents sur fixtures.

Hors périmètre : hiérarchie complète (T02), nettoyage (T03), UI (T04),
édition UI des prompts, nouveaux outputs.

## Plan d'attaque

- Faits : `prompts.py` contient les prompts en dur ; `data/nex_agent/` existe
  (settings/sessions) ; pack source copié vers `data/custom_nodes/nex/`.
- Étapes :
  1. Définir arborescence, manifeste et schéma JSON Ideogram 4.6.
  2. Implémenter le loader/overrides/confinement/validation/cache.
  3. Brancher outputs/tâches existants sur les fichiers ; retirer les chaînes
     en dur.
  4. Tests et README (manifeste, overrides, variables, schémas).
- Vérification prévue : `unittest` pack/cœur, tests dédiés loader.

## Critères d'acceptation

- [ ] PRD validé et tickets vérifiés (date).
- [ ] Aucun prompt LLM codé en dur restant dans le Python du nœud.
- [ ] Manifeste validé = source de vérité UI ; overrides `.md` prioritaires ;
      aucun contrôle de contenu Markdown ; erreurs explicites sans repli.
- [ ] Rechargement sans redémarrage ; tests sans GPU verts ; gates pack + cœur.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit `[PRD-009/TICKET-01]`.

## Notes / décisions

À remplir à l'exécution.
