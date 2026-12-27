# TICKET-04 — Profils de prompts et validation stricte

- PRD : PRD-007-nex-agent-poc
- Statut : validé (révisé 2026-12-27 — l'injection MCP est retirée du PoC)
- Dépend de : TICKET-03
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation explicite
> du PRD-007 par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

Le nœud `nex_agent` stocke dans son paramètre `prompt` le dernier message
assistant validé selon le profil choisi (`text` ou `ideogram46_json`), via une
validation stricte et déterministe (erreurs façon Pydantic) suivie, en cas
d'échec structuré, d'un appel LLM de reformatage puis re-validation ; le bouton
**Valider** écrit `prompt` et ferme l'éditeur.

## Périmètre

- `custom_packs/nex/nex_agent/prompts.py` :
  - profils `text` et `ideogram46_json` (system prompts + libellés) ;
  - validation **stricte et déterministe** locale (stdlib, pas de dépendance
    Pydantic) avec accumulation d'erreurs et rendu façon Pydantic v2
    (`N validation error(s) for <Modèle>`, chemin de champ, `msg`,
    `[type=..., input_value=..., input_type=...]`) ;
  - message de reformatage pour la relance LLM (réponse précédente + erreurs
    Pydantic) ;
  - normalisation du JSON Ideogram 4.6 valide (objet compact, champs retenus).
- `custom_packs/nex/nex_agent/runtime.py` : `repair_prompt(session_id, profile,
  text, errors)` — un seul appel LLM de reformatage (même provider/modèle/
  thinking que la session, system prompt du profil, sortie non persistée dans
  l'historique de chat), borné.
- Route `POST /api/nex_agent/validate` : validation déterministe d'abord ;
  profil structuré invalide → un reformatage LLM → re-validation ; réponse JSON
  `{ok, prompt, repaired, errors}` ; aucune écriture si `ok=false`.
- `custom_packs/nex/nex_agent/__init__.py` : champ `prompt` stocké dans le
  workflow ; `process()` renvoie `{"prompt": params.prompt}` et lève
  `NEX_AGENT_EMPTY_PROMPT` si vide ; sortie unique `prompt` (suppression de
  `text` et `messages_json`) ; plus aucun appel LLM au run.
- UI modale : suppression de toute l'UI d'injection MCP (cibles, « Apply to
  node », « Copy prompt ») et du bridge ; ajout du bouton **Valider**, de la
  zone d'erreurs Pydantic, fermeture de l'éditeur après succès ; **jamais
  d'ouverture au rendu** ; état/modale par nœud au niveau module ; ouverture
  automatique **uniquement au lancement d'un run** si `prompt` vide + sortie
  `prompt` reliée en aval (échec explicite), une fois par run ; pas d'auto-open
  si sortie non reliée ; prompt validé affiché dans la carte du nœud.
- Suppression de `custom_packs/nex/nex_agent/bridge.py` (plus utilisé par le
  PoC).
- Tests sans réseau/GPU : `custom_packs/tests/test_nex_agent_prompts.py`
  (validateur déterministe + format Pydantic, succès/échec, reformatage
  LLM mocké succès/échec, route validate) ; mise à jour des tests nœud/routes.

Hors périmètre : profil FIBO VGL, injection MCP dans un autre nœud (backlog),
outils MCP complets (run/inspect/status), pièces jointes vision.

## Plan d'attaque

- Contexte / faits observés :
  - `spaghui_app/diffusion/ideogram46/magic_prompt.py` documente le schéma
    Ideogram 4.6 (`high_level_description`, `compositional_deconstruction`
    `{background, elements[{type obj|text, text?, desc}]}`, `style_description`
    optionnel) ; la validation est réimplémentée localement sans importer le
    cœur.
  - Décisions utilisateur : sortie unique `prompt` ; format selon le profil
    choisi dans l'éditeur ; validation stricte/déterministe avant relance LLM
    avec erreurs façon Pydantic ; Valider écrit dans le nœud et ferme
    l'éditeur ; auto-open si `prompt` vide.
- Étapes :
  1. Réécrire `prompts.py` : `ValidationIssue`, `PromptValidationError`
     (message Pydantic-style), validateur Ideogram 4.6 accumulant toutes les
     erreurs, validateur `text`, `validate_prompt`, `repair_prompt_text`.
  2. Ajouter `repair_prompt` au runtime (fabrique existante, session temporaire
     non enregistrée, stream accumulé, `max_tokens` borné).
  3. Ajouter la route `POST /api/nex_agent/validate` et supprimer
     `/api/nex_agent/targets` + `/api/nex_agent/apply` + `bridge.py`.
  4. Modifier le nœud : champ `prompt`, sortie unique `prompt`, `process()`
     déterministe lisant `params.prompt`.
  5. Modifier l'UI : sélecteur de profil, bouton Valider, zone d'erreurs
     Pydantic, auto-open si `prompt` vide, aperçu du prompt validé dans la
     carte ; suppression cibles/Apply/Copy.
  6. Tests : format d'erreur Pydantic (1 et plusieurs erreurs, JSON invalide,
     champs manquants/types), `text` vide, succès JSON normalisé, reformatage
     LLM mocké (succès → `prompt`, échec → erreurs, aucun appel LLM si déjà
     valide), route validate, `process()` renvoie `prompt`.
- Vérification prévue : `.venv/bin/python -m unittest discover -s custom_packs/tests`
  + `unittest discover -s spaghui_app/tests` ; JS `node --input-type=module
  --check` ; IRL en T05 (texte + JSON valide/invalide/reformaté, sortie dans
  un WF).

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur (2026-12-27) avant exécution.
- [x] Profils `text` et `ideogram46_json` disponibles avec validation stricte
      déterministe et erreurs façon Pydantic.
- [x] Reformatage LLM unique en cas d'échec structuré, re-validation
      déterministe, aucune écriture si toujours invalide.
- [x] `prompt` stocké dans le nœud, sortie unique `prompt`, plus d'injection
      MCP ni de `text`/`messages_json`.
- [x] Tests sans réseau/GPU ajoutés et verts ; gates pack + cœur au vert.
- [x] Traces : ticket, PRD, `STATUS.md` ; commit atomique
      `[PRD-007/TICKET-04]`.

## Notes / décisions

Révision du 2026-12-27 (retour test UI) : l'ancien flux « Apply to node » via
bridge MCP est supprimé (fragile/compliqué/contre-productif) ; le prompt validé
est stocké dans le nœud (`prompt`) et exposé par la sortie unique `prompt`.

Implémentation (2026-12-27) :
- `prompts.py` : `ValidationIssue`/`PromptValidationError`, rendu façon
  Pydantic v2 (`N validation error(s) for Ideogram46Prompt` + chemin + `msg` +
  `[type, input_value, input_type]`), validation Ideogram 4.6 accumulant
  toutes les erreurs (JSON invalide, champs manquants, types, `literal_error`,
  `string_too_short`), normalisation compacte, `repair_prompt_text`.
- `runtime.py` : `last_assistant()` et `repair_prompt()` (session temporaire
  non persistée, même provider/modèle/thinking, `max_tokens=2048`, garde
  exclusivité locale).
- `routes.py` : `POST /api/nex_agent/validate` (validation déterministe
  d'abord, un reformatage LLM seulement si profil structuré invalide, puis
  re-validation ; `{ok,prompt,repaired,errors}` ; aucune écriture si `ok=false`) ;
  suppression de `/targets`, `/apply` et de `bridge.py`.
- Nœud : champ `prompt` (stocké dans le workflow), sortie unique `prompt`,
  `process()` déterministe ; `text`/`messages_json` supprimés.
- UI : bouton **Valider**, zone d'erreurs Pydantic, fermeture après succès,
  auto-open si `prompt` vide, aperçu du prompt dans la carte ; toute l'UI
  d'injection (cibles/Apply/Copy/Refresh targets) retirée.
- Tests : `test_nex_agent_prompts.py` (validation déterministe + Pydantic,
  route validate, reformatage succès/échec/erreur) et
  `test_nex_agent_routes.py` (process déterministe, `repair_prompt`) ; pack
  90/90 ; JS `node --input-type=module --check` OK.
