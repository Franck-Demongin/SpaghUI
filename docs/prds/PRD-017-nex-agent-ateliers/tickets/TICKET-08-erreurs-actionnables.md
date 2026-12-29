# TICKET-08 — Erreurs outils/validation actionnables

- PRD : `PRD-017-nex-agent-ateliers`
- Statut : validé
- Dépend de : T07
- Dernière maj : 2026-12-29

## Objectif

Garantir que l'agent reçoit, pour chaque échec d'outil ou de validation, la
nature de l'erreur, une piste de correction, un exemple valide quand pertinent
et le guide à consulter, avec un statut d'erreur visible dans l'audit/UI.

## Livré

- Validateur : format `FAILED: <cause>` + `Detail` + `Hint` + `Example` +
  `Guide: read_guide("<sujet>")` pour les cas fréquents (dépendance absente,
  préfixe `sandbox_`, `NODES`, type de champ, `WEB_MODULES`/chemin web,
  `render(panel, context)`, Lit/`/js/`, `Routes`, syntaxe Python/JS, timeout).
- Erreurs d'outils runtime : `Tool error: <cause>` + `Hint` + `Guide` selon le
  cas (blacklist, `custom_packs/`, `old_text` introuvable/ambigu, outil non
  autorisé avec liste, JSON invalide, chemin manquant).
- Statut `error` propagé pour les résultats `FAILED:` (outil/validation) dans
  l'audit, les `tool_events` et l'UI, en plus des exceptions.
- Le résultat d'erreur est renvoyé au modèle comme message `tool` pour qu'il
  corrige et relance la boucle.
- Tests : 198/198 `custom_packs/tests` OK (assertions Hint/Example/Guide et
  statut error).

## Critères d'acceptation

- [x] Nature de l'erreur + hint + exemple/guide pour les cas courants.
- [x] Statut d'erreur visible côté modèle, audit et UI.
- [x] Tests ajoutés/mis à jour ; commit `[PRD-017/TICKET-08]`.
