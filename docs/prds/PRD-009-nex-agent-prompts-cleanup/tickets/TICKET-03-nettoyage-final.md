# TICKET-03 — Finalisation/nettoyage déterministe du prompt

- PRD : PRD-009-nex-agent-prompts-cleanup
- Statut : validé
- Dépend de : TICKET-01, TICKET-02
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : PRD-009 validé le 2026-12-27.

## Objectif (atomique)

La sélection d'une réponse produit un prompt final par nettoyage **100 %
déterministe** et validation `jsonschema` (aucun appel LLM de nettoyage) avant
écriture dans `prompt`.

## Périmètre

- Nettoyeur déterministe : trim, retrait d'un fence/guillemets englobants,
  normalisation des fins de ligne/espaces en préservant la mise en forme,
  extraction du premier objet JSON complet pour les outputs structurés ;
  aucune invention de contenu.
- Validation par `jsonschema` avec le schéma externe déclaré au manifeste ;
  erreurs formatées style Pydantic pour l'UI ; `strict = true` (Ideogram 4.6)
  bloque l'écriture en cas d'échec, `strict = false` renvoie des diagnostics
  non bloquants et le texte nettoyé reste utilisable ; comportement existant
  de réparation LLM après échec conservé (prompt `tasks/repair.md`), hors
  nettoyage.
- Route/API de finalisation (ex. `/api/nex_agent/finalize` ou extension de
  `/validate`) prenant la réponse **arbitraire** choisie + output + entrées ;
  remplace le flux « dernier message » pour l'écriture de `prompt` ; réponse
  `{ok, prompt, warnings?, errors?, repaired}`.
- Suppression/remplacement du validateur Ideogram codé en dur (`validate_ideogram46`)
  par le schéma JSON + `jsonschema` ; aucun import Pydantic.
- Tests : nettoyage déterministe (fences, labels, espaces, JSON, cas
  invalides), schéma Ideogram valide/invalide/erreurs, `strict` vrai/faux,
  réparation LLM mockée conservée, garanties de non-écriture, réponse
  arbitraire.

Hors périmètre : nettoyage LLM (backlog, réévaluation ultérieure), UI par
message (T04), nouveaux outputs structurés, Pydantic.

## Plan d'attaque

- Faits : `validate_prompt` + `validate_ideogram46` + réparation LLM existent ;
  l'UI utilise `lastAssistantText` et `/validate` ; `jsonschema` 4.26.0 est
  déjà dépendance de l'app.
- Étapes :
  1. Écrire `schemas/ideogram46.schema.json` + validation au chargement.
  2. Implémenter le nettoyeur déterministe et le validateur générique
     `jsonschema` avec formatage Pydantic-style.
  3. Exposer le flux de finalisation pour une réponse arbitraire ; brancher
     `strict` et conserver la réparation bornée.
  4. Tests et documentation.
- Vérification prévue : `unittest` pack, cas réels/mockés.

## Critères d'acceptation

- [ ] PRD validé et tickets vérifiés (date).
- [ ] Nettoyage 100 % déterministe appliqué et testé ; aucun appel LLM de
      nettoyage.
- [ ] Validation schéma via `jsonschema` uniquement (aucun Pydantic) ;
      `strict` respecté ; réparation LLM existante non régressée.
- [ ] API de finalisation prête pour une réponse arbitraire ; aucune écriture
      silencieuse en cas d'échec bloquant ; tests verts.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit `[PRD-009/TICKET-03]`.

## Notes / décisions

Implémenté : nettoyage déterministe (`clean_prompt_text`), validation `jsonschema` via schéma externe, `strict` bloquant/non bloquant, route `/api/nex_agent/finalize` (+ `/validate` conservée), réparation LLM existante conservée pour échec strict, aucun nettoyage LLM/Pydantic. Tests `test_nex_agent_finalize.py`.
