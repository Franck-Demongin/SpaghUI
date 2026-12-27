# TICKET-01 — Prompt store externalisé et overrides utilisateur

- PRD : PRD-009-nex-agent-prompts-cleanup
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter avant validation du PRD-009.

## Objectif (atomique)

Tous les prompts LLM par défaut vivent dans `custom_packs/nex/nex_agent/prompts/`
sous forme de fichiers `.md`, décrits par un manifeste TOML obligatoire et
validé (source de vérité UI), avec overrides utilisateur `.md` dans
`data/nex_agent/prompts/` ; aucune chaîne de prompt codée en dur.

## Périmètre

- Manifeste par racine : défaut obligatoire
  `custom_packs/nex/nex_agent/prompts/manifest.toml`, utilisateur optionnel
  `data/nex_agent/prompts/manifest.toml` ; schéma `version`, `[system] base`,
  `[tasks.repair]`, `[outputs.<id>]` (`label`, `description`, `file`,
  `structured`, `strict`, et pour les structures `format`, `schema`),
  `variables` autorisées par prompt ; identifiants
  inconnus/refs invalides ⇒ erreur fail-fast. Fusion par id : entrée
  utilisateur même id remplace le défaut, nouvelle id s'ajoute.
- Fichiers `.md` par défaut : `system/agent.md` (socle), `outputs/text.md`,
  `outputs/ideogram46_json.md`, `tasks/repair.md` (pas de prompt de nettoyage
  LLM) ; schémas JSON externes dans `prompts/schemas/`
  (`ideogram46.schema.json`), validés au chargement avec `jsonschema`
  (`Draft202012Validator.check_schema`) ; **aucun usage de Pydantic** dans le
  pack.
- Loader (`prompt_store.py` ou extension de `prompts.py`) : défauts + overrides
  `data/nex_agent/prompts/<même chemin>.md` pour les prompts déclarés au
  manifeste défaut, priorité utilisateur > défaut, chemins confinés, `.md`
  seuls, UTF-8, non vide, ≤ 256 Kio, placeholders bornés aux `variables`
  déclarées, aucun contrôle Markdown/sémantique ; manifeste utilisateur
  optionnel fusionné par id (remplacement/ajout) ; fichiers `.md` non
  déclarés ignorés avec diagnostic ; relecture par mtime/à l'usage ; erreurs
  explicites (fichier + raison, pas de repli silencieux) ; payload UI des
  outputs depuis le manifeste fusionné.
- Remplacement des constantes en dur (`TEXT_SYSTEM`, `IDEOGRAM_SYSTEM`,
  `PROFILES`, gabarits de composition/réparation) ; `prompts.py` ne garde que
  logique/validation.
- Tests sans GPU : chargement défauts, override de contenu par chemin,
  manifeste utilisateur (même id remplacé, nouvelle id ajoutée), fichier
  absent/vide/non-UTF-8/trop gros, traversée refusée, `.md` imposé, manifeste
  invalide, rechargement, validation JSON Schema et erreurs Pydantic-style.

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
- [ ] Aucun prompt LLM codé en dur restant dans le Python du nœud ; aucun
      import/usage de Pydantic dans le pack.
- [ ] Manifestes défaut + utilisateur fusionnés par id = source de vérité UI ;
      overrides `.md` prioritaires ; fichiers non déclarés ignorés ; aucun
      contrôle Markdown ; erreurs explicites sans repli.
- [ ] Rechargement sans redémarrage ; tests sans GPU verts ; gates pack + cœur.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit `[PRD-009/TICKET-01]`.

## Notes / décisions

Implémenté (`dc7461b`) : `prompt_store.py` + `prompts/` (manifeste, socle anglais, outputs, templates, tâche repair, schéma Ideogram) + overrides `.md`/manifeste utilisateur fusionnés par id, validation `jsonschema` du schéma au chargement, rechargement par mtime, tests `test_nex_agent_prompt_store.py`.
