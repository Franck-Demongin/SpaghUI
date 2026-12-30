# TICKET-01 — Socle de valeurs et estimation locale du contexte

- PRD : `PRD-023-nex-agent-context-observability`
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-023 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif

Créer le module unique des valeurs de base du contexte et l'estimateur local de
tokens d'un payload nexAgent (fonctions pures, testées sans GPU).

## Périmètre

- Nouveau module `custom_packs/nex/nex_agent/context.py` (nom à confirmer) :
  - constantes de base centralisées et facilement modifiables :
    `DEFAULT_CONTEXT_WINDOW = 32768`, `ESTIMATED_IMAGE_CHARS = 4800`
    (≈ 1 200 tokens), heuristique `chars/4` (`ceil` par message/segment) ;
    aucune constante de compaction ici (PRD-024, pas de code mort) ;
  - estimation locale d'un message (`system`, `user`, `assistant` texte +
    `tool_calls` arguments, `tool`, images au forfait) et d'un payload complet
    (messages + schémas `tools` sérialisés + system prompt) ;
  - helper de normalisation d'un enregistrement d'usage par appel
    (`provider_prompt_tokens`, `estimated_prompt_tokens`,
    `completion_tokens`, indicateurs absents/estimés) pour usage uniforme par
    runtime/session/UI.
- Tests unitaires (`custom_packs/tests/test_nex_agent_context.py`) : textes
  vides/courts/longs, image = forfait, tool_calls/arguments comptés, tools
  sérialisés comptés, arrondi `ceil`, absence d'usage provider → champs `null`.

Hors périmètre : capture réseau/provider, capacité provider/modèle, UI,
modification des messages ou du payload envoyé.

## Plan d'attaque

- Contexte / faits : `providers/contracts.py` définit `ChatMessage.to_payload()`
  (texte, images en data URI, `tool_calls`, `tool_call_id`) et
  `ChatSession.messages_payload()`/`request_payload()` ; `images.py` borne
  chaque image à 4 Mio ; `runtime.py` tronque les résultats d'outils à 24 k
  chars. Le forfait image de PI (`ESTIMATED_IMAGE_CHARS = 4800`) est retenu
  par ETUDE-004 (§2.4, §4).
- Étapes :
  1. Créer `context.py` avec constantes + fonctions pures documentées.
  2. Écrire les tests unitaires (cas normaux + limites).
  3. Vérifier qu'aucun comportement existant n'est modifié (module isolé).

## Critères d'acceptation

- [x] PRD-023 validé par l'utilisateur le 2026-12-30 avant exécution.
- [x] Module unique créé avec 32 768 et forfait image 4 800 chars centralisés.
- [x] Estimation locale testée (texte, tools, tool_calls, images, payload).
- [x] Gate(s) au vert : `custom_packs/tests` 236/236, `spaghui_app/tests` 179/179.
- [x] Tests ajoutés (`test_nex_agent_context.py`, 9 tests) ; aucun comportement d'envoi modifié.
- [x] Traces mises à jour (`STATUS.md`, PRD §6).
- [x] Commit atomique `[PRD-023/TICKET-01]`.

## Notes / décisions

- Décision ETUDE-004 : valeurs de base dans un endroit unique, partagées et
  ajustables pendant le dev ; `keepRecentTokens`/seuil relèvent de PRD-024.
- Livré : `custom_packs/nex/nex_agent/context.py` (`DEFAULT_CONTEXT_WINDOW`,
  `ESTIMATED_IMAGE_CHARS`, `CHARS_PER_TOKEN`, `estimate_*`, `build_context_call`,
  `effective_prompt_tokens`) + `custom_packs/tests/test_nex_agent_context.py`.
