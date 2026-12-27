# TICKET-01 — Entrées `prompt` à améliorer et `instructions`

- PRD : PRD-008-nex-agent-ui-polish
- Statut : à faire
- Dépend de : —
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation explicite
> du PRD-008 par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

Le nœud `nex_agent` et son éditeur disposent de deux entrées persistées et
injectées dans les appels LLM : un prompt à améliorer et des instructions
complémentaires.

## Périmètre

- Node `custom_packs/nex/nex_agent/__init__.py` : nouveaux champs texte
  (`source_prompt`, `instructions` — clés à confirmer §5 du PRD), défauts vides,
  longueur bornée ; sockets d'entrée texte optionnels si décision #7 retenue ;
  `process()` inchangé pour la sortie `prompt` (les entrées ne servent qu'à
  l'éditeur/LLM, pas au run).
- Runtime : injection dans le system prompt des tours de chat **et** du
  reformatage : instructions du profil + `instructions` utilisateur +
  contexte `source_prompt` (format exact selon décision #8) ; vide = payload
  strictement inchangé.
- UI modale : champs éditables « Prompt à améliorer » et « Instructions »
  (textarea, valeurs persistées via `context.setParams`) ; résolution des
  entrées câblées via `context.resolveParams` si sockets retenus ; indication
  visuelle si une valeur provient d'une connexion.
- Compatibilité : workflows/sessions existants sans ces champs → défauts vides ;
  `prompt` validé et sa sortie inchangés.
- Tests Python sans GPU : construction du system prompt (profil seul, avec
  instructions, avec prompt source, les deux, vide), compatibilité payload ;
  tests routes ; JS syntaxe.

Hors périmètre : modes enhancement/formatage dédiés, profils supplémentaires,
modification de la validation ou du flux Valider.

## Plan d'attaque

- Faits : champs actuels `__init__.py` ; `runtime.start_turn` et
  `repair_prompt` construisent le system prompt via
  `prompts.system_prompt_for(profile)` ; `build_session` reçoit
  `system_prompt` ; `node_extensions.context.resolveParams` et
  `getInputSource` disponibles côté éditeur.
- Étapes :
  1. Ajouter champs (et sockets optionnels) au `Node`, avec valeurs par défaut.
  2. Ajouter un helper `prompts.compose_system_prompt(profile, instructions,
     source_prompt)` ; l'utiliser dans `start_turn` et `repair_prompt`.
  3. Étendre la requête `/api/nex_agent/chat` (et repair) pour transmettre les
     entrées depuis la modale/session ; persister ou résoudre selon design.
  4. Ajouter les zones de saisie dans la modale et la résolution des entrées
     câblées ; mettre à jour `syncControls`/params sans casser le streaming.
  5. Tests : composition system prompt, non-régression payload sans entrées,
     routes, JS.
- Vérification prévue : `unittest` pack + `node --input-type=module --check`.

## Critères d'acceptation

- [ ] PRD parent validé par l'utilisateur (date) avant exécution.
- [ ] Les deux entrées sont éditables dans l'éditeur et persistées dans le
      workflow (et câblables si décision #7).
- [ ] `instructions` et le prompt source sont injectés dans le system prompt du
      chat et du reformatage, sans changer le comportement quand vides.
- [ ] Compatibilité workflows/sessions existants et sortie `prompt`.
- [ ] Tests sans GPU ajoutés et verts ; gates pack + cœur au vert.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit
      `[PRD-008/TICKET-01]`.

## Notes / décisions

À remplir à l'exécution.
