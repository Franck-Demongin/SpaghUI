# TICKET-02 — Moteur de compaction : coupe, sérialisation, résumé, garde-fous

- PRD : `PRD-024-nex-agent-compaction`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-024 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif

Implémenter les fonctions pures de compaction (coupe, sérialisation, prompts,
extraction) et l'appel de synthèse borné avec garde-fous PI, sans branchement
runtime complet.

## Périmètre

- `context.py` : constantes centralisées additionnelles : seuil `0.90`,
  `keepRecentTokens = 0.20` de la fenêtre (**interne au module de compaction,
  jamais exposé**), `TOOL_RESULT_MAX_CHARS = 2000`, borne de sortie du résumé
  (défaut ~1–2k tokens ou ≤10–15 % fenêtre), séparateur/résumé split-turn.
- Fonctions pures : calcul `contextTokens` (mesure hybride PRD-023), coupe
  valide (`user`/`assistant`/custom ; **jamais toolResult** ; recul à
  frontière assistant, paires préservées ; split d'un span user > keep →
  préfixe de tour), préparation (messages à résumer, `firstKeptEntryId`,
  `tokensBefore`, résumé précédent, fileOps cumulés), sérialisation linéaire
  `[User]/[Assistant]/[Assistant tool calls]/[Tool result]` (thinking omis,
  résultats tronqués 2 000 chars), formatage `<read-files>`/`<modified-files>`
  + références assets/étapes.
- Prompts externalisés (`prompts/...) : system prompt de synthèse, prompt
  création, prompt mise à jour (itératif), prompt préfixe de tour ; format
  exact Goal/Constraints/Progress/Key Decisions/Next Steps/Critical Context +
  règle de conservation des chemins/fonctions/erreurs.
- Appel LLM : provider/modèle courants, **outils désactivés**, sortie bornée,
  timeout, retry transitoire borné ; échec dur si `error`/`length` ; rejet si
  `toolCall` ; `usage` remonté ; pas de persistance en cas d'échec.
- Tests sans GPU (provider simulé) : coupe/cas limites/paires tool/split turn,
  sérialisation, prompts, échec/length/toolCall, résumé itératif, listes
  fichiers cumulées.

Hors périmètre : branchement auto/manuel runtime (T03), UI (T06).

## Plan d'attaque

- Référence : ETUDE-004 §2.4/2.5 ; comportement PI `compaction.js`/`utils.js`
  (coupe, prompts, garde-fous, `formatFileOperations`).
- Étapes : constantes → fonctions pures + tests → prompts externalisés →
  appel de synthèse + garde-fous + tests.
- Vérification prévue : tests unitaires exhaustifs sans réseau/GPU.

## Critères d'acceptation

- [x] PRD-024 validé par l'utilisateur le 2026-12-30 avant exécution.
- [x] Coupe/sérialisation/garde-fous conformes (jamais toolResult, paires
      préservées, split turn, échecs durs).
- [x] Prompts externalisés (`compaction_system.md`, `compaction_initial.md`,
      `compaction_update.md`, `compaction_turn_prefix.md`) + manifeste.
- [x] Tests ajoutés (`test_nex_agent_compaction.py`, 11 tests) ; gates
      `custom_packs/tests` 295/295, `spaghui_app/tests` 179/179.
- [x] Commit atomique `[PRD-024/TICKET-02]`.

## Notes / décisions

- Livré : constantes compaction dans `context.py` (seuil 0,90,
  `keepRecentTokens` 20 % interne, `TOOL_RESULT_SUMMARY_MAX_CHARS=2000`,
  borne sortie résumé, ratio inline outils T04) ; `compaction.py` :
  estimation d'entrée/projection, `find_cut_point`/`prepare_compaction` (jamais
  de coupe sur `tool`, recul à frontière user/assistant, split turn, fallback
  manuel si session courte), `serialize_conversation` (linéaire, thinking omis,
  tool results 2 000 chars, références assets), `extract_details` cumulé
  (`read_files`, `modified_files`, `image_assets`, `steps`),
  `format_details_blocks`, `build_compaction_prompt` (prompts externalisés),
  `generate_summary` (garde-fous `error`/`length`/`toolCall`/vide, sortie
  bornée, usage), `compact_record` (entrée compaction ajoutée, tokens
  avant/après/réduction, split turn fusionné, itératif).
- Tests : coupe (jamais tool/paires préservées), split turn, compaction
  répétée/frontière précédente + détails cumulés, sérialisation/troncature,
  prompts/prompts update, garde-fous, entrée compaction + réduction + itératif.
