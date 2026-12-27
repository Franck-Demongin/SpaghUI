# TICKET-01 — Entrées « Prompt à améliorer » et « Instructions »

- PRD : PRD-008-nex-agent-ui-polish
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-008
> et vérification des tickets par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

Le nœud `nex_agent` expose deux nouvelles entrées (`source_prompt`,
`instructions`) persistées dans le workflow et injectées dans les appels LLM
(chat et reformatage), sans modifier le `prompt` validé ni la sortie `prompt`.

## Périmètre

- `custom_packs/nex/nex_agent/__init__.py` :
  - champs texte : `source_prompt` (label « Prompt à améliorer », multiline,
    défaut `""`, max 65536) et `instructions` (label « Instructions »,
    multiline, défaut `""`, max 65536) ;
  - ports d'entrée texte **optionnels** : `source_prompt` et `instructions`
    (`port_types={"source_prompt":"text","instructions":"text"}`,
    `accepted_port_types={"source_prompt":("text","number"),"instructions":("text",)}`,
    `optional_ports={"source_prompt","instructions"}`) ;
  - `process(params, *linked, node_context=None)` : signature adaptée aux ports
    (les valeurs liées ne changent pas la sortie run) ; retour `{"prompt": ...}`
    inchangé.
- `custom_packs/nex/nex_agent/prompts.py` :
  - `compose_system_prompt(profile_id, *, instructions="", source_prompt="")` :
    - vide + vide → `system_prompt_for(profile)` inchangé (non-régression) ;
    - `instructions` non vide → section `Additional instructions:\n…` ;
    - `source_prompt` non vide → section `Prompt to improve:\n…` ;
    - utilisé pour le chat et le reformatage.
- `custom_packs/nex/nex_agent/runtime.py` :
  - `start_turn(..., source_prompt="", instructions="")` et
    `repair_prompt(..., source_prompt="", instructions="")` : bornage/typage des
    entrées, composition du system prompt via `compose_system_prompt` ;
  - les entrées ne sont pas ajoutées comme messages persistés dans l'historique
    (elles restent des paramètres du nœud) ; le system prompt n'est pas stocké
    dans la session.
- `custom_packs/nex/nex_agent/routes.py` : `/api/nex_agent/chat` et
  `/api/nex_agent/validate` acceptent `source_prompt` et `instructions`
  (chaînes, longueur max 65536) et les transmettent au runtime.
- `custom_packs/nex/web/nex_agent/index.js` :
  - deux zones de saisie dans la modale (« Prompt à améliorer »,
    « Instructions »), placées avant/au-dessus de la zone de composition (ou
    dans un panneau configurable) ; valeurs persistées via `context.setParams`
    (debounce) ;
  - si la socket correspondante est connectée (`context.isConnected(key)`),
    résoudre la valeur via `context.resolveParams([key])`, l'afficher en
    lecture seule avec mention « connecté » ; la valeur câblée prime ;
  - envoyer les valeurs courantes dans `/chat` et `/validate` ; ne pas casser
    la persistance/les champs existants ; aucun nouvel appel réseau par frappe.
- Tests : `custom_packs/tests/test_nex_agent_prompts.py` (composition system
  prompt : profil seul, instructions seules, prompt source seul, les deux,
  espaces/vides), `test_nex_agent_routes.py` (chat/repair reçoivent les
  entrées, longueur invalide rejetée, non-régression payload sans entrées),
  schéma `NODE.describe()` (champs + ports optionnels), JS syntaxe.

Hors périmètre : modes enhancement/formatage dédiés, profils supplémentaires,
changement de la validation/du flux Valider, modification du cœur.

## Plan d'attaque

- Faits observés :
  - `runtime.start_turn` et `repair_prompt` appellent
    `prompts.system_prompt_for(profile)` et passent `system_prompt` à
    `factory.build_session` ; le system prompt n'est pas persisté.
  - `node_extensions` fournit `context.isConnected(key)` et
    `context.resolveParams([keys])` pour lire une valeur liée ; les champs du
    nœud restent la valeur par défaut/édition.
  - Les nœuds custom avec `ports` reçoivent les valeurs liées en arguments
    positionnels de `process(params, *values, …)` (cf. `utility_fields.py`).
- Étapes :
  1. Déclarer champs + ports optionnels sur `NODE` ; adapter `process`.
  2. Ajouter `compose_system_prompt` et les tests de composition.
  3. Étendre `start_turn`, `repair_prompt`, `/chat` et `/validate` (bornage
     65536, types) ; appeler avec les entrées.
  4. Ajouter les deux zones de saisie dans `createModal`, la résolution des
     entrées liées, la persistance et l'envoi dans chat/validate ;
     réinitialiser/rafraîchir à l'ouverture de la modale et lors des changements
     de connexion (render/redraw).
  5. Tests Python + JS ; vérifier la compatibilité sessions/workflows existants
     (champs absents = vides).
- Vérification prévue : `.venv/bin/python -m unittest discover -s custom_packs/tests`
  + `spaghui_app/tests` ; `node --input-type=module --check`.

## Critères d'acceptation

- [x] PRD parent validé et tickets vérifiés par l'utilisateur (2026-12-27).
- [x] `NODE.describe()` expose `source_prompt` et `instructions` (champs + ports
      optionnels) ; `process()` renvoie toujours `prompt` validé inchangé.
- [x] System prompt : vide = payload identique à avant ; `instructions` et
      `source_prompt` injectés au chat **et** au reformatage.
- [x] Modale : deux zones éditables, valeurs persistées, valeur câblée
      prioritaire et signalée, envoi dans `/chat` et `/validate`.
- [x] Workflows/sessions existants compatibles (défauts vides) ; sortie
      `prompt` inchangée.
- [x] Tests sans GPU/JS verts ; gates pack + cœur au vert.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit `[PRD-008/TICKET-01]`.

## Notes / décisions

- `prompts.compose_system_prompt(profile, instructions=, source_prompt=)` :
  vide+vide ⇒ prompt de profil strictement inchangé ; ajoute
  `Additional instructions:` puis `Prompt to improve:`. Utilisé par
  `runtime.start_turn` et `repair_prompt`.
- Nœud : champs `source_prompt` et `instructions` (text, multiline, max 65536) +
  ports optionnels texte `source_prompt`/`instructions` (`portTypes` text,
  `acceptedPortTypes` text|number pour source) ; `process(params, *linked,
  node_context=None)` ignore les entrées liées pour la sortie run `prompt`.
- Routes `/api/nex_agent/chat` et `/api/nex_agent/validate` transmettent
  `source_prompt`/`instructions` (strings) ; bornage 65536 dans le runtime.
- Modale : zones « Prompt à améliorer » et « Instructions » ; `resolveInputs`
  via `context.resolveParams`/`isConnected` (valeur câblée prioritaire, champ
  désactivé + mention « connecté au graphe »), saisie persistée debounce 250 ms,
  valeurs envoyées dans `/chat` et `/validate`.
- Tests : `test_compose_system_prompt_variants`, forwarding route chat/repair,
  system prompt chat/repair avec entrées, schéma NODE (ports/fields) ; pack
  99/99 ; JS valide.
