# TICKET-03 — Finalisation/nettoyage du prompt

- PRD : PRD-009-nex-agent-prompts-cleanup
- Statut : à faire
- Dépend de : TICKET-01, TICKET-02
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter avant validation du PRD-009.

## Objectif (atomique)

La sélection d'une réponse produit un prompt final nettoyé/validé (déterministe
toujours, LLM optionnel borné si activé) avant écriture dans `prompt`.

## Périmètre

- Nettoyeur déterministe : trim, retrait fences/guillemets/préfixes méta
  usuels, normalisation fins de ligne/espaces en préservant la mise en forme,
  extraction + validation JSON des profils structurés ; erreurs Pydantic-style.
- Étape LLM optionnelle (selon décision §5) : appel borné au provider/modèle
  déjà chargé avec prompt de nettoyage externalisé, une tentative, non
  persisté dans l'historique, puis re-validation déterministe ; aucune
  écriture si échec.
- Route/API de finalisation (ex. `/api/nex_agent/finalize` ou extension de
  `/validate`) prenant la réponse choisie + profil + entrées ; remplace le
  flux « dernier message » pour l'écriture de `prompt`.
- Tests : nettoyage déterministe (fences, labels, espaces, JSON, cas
  invalides), LLM mocké (succès/échec/désactivé), garanties de non-écriture,
  non-régression reformatage existant.

Hors périmètre : UI par message (T04), modification du validateur Pydantic
lui-même, nouveaux profils.

## Plan d'attaque

- Faits : `validate_prompt` + reformatage LLM existent ; `lastAssistantText`
  choisit la dernière réponse côté UI ; `repair_prompt` fait déjà un appel LLM
  borné re-validé.
- Étapes :
  1. Spécifier/implémenter le nettoyeur déterministe (fonctions pures,
     testables).
  2. Ajouter l'étape LLM optionnelle sur le même modèle/provider, prompt
     externalisé, garde-fous budget.
  3. Exposer le flux de finalisation pour une réponse arbitraire ; retour
     `{ok, prompt, cleaned_by, errors}`.
  4. Tests et documentation.
- Vérification prévue : `unittest` pack, tests cas réels/mockés.

## Critères d'acceptation

- [ ] PRD validé et tickets vérifiés (date).
- [ ] Nettoyage déterministe toujours appliqué et testé.
- [ ] Étape LLM optionnelle bornée et re-validée (si décision validée) ;
      aucune écriture silencieuse en cas d'échec.
- [ ] API de finalisation prête pour une réponse arbitraire ; tests verts.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit `[PRD-009/TICKET-03]`.

## Notes / décisions

À remplir à l'exécution.
