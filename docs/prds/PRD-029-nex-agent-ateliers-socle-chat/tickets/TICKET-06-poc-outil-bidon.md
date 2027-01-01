# TICKET-06 — PoC outil bidon et allowlist Chat

- PRD : `PRD-029-nex-agent-ateliers-socle-chat`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-029 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Ajouter un outil bidon non mutant (`poc_echo`) au registre runtime et à
l'allowlist Chat, et garantir une dégradation propre pour les modèles sans
capacité `tools`.

## Périmètre

- `custom_packs/nex/nex_agent/tools/poc.py` (nouveau) : `ToolSpec` déterministe
  `poc_echo` (paramètre texte → réponse préfixée, sans réseau, sans fichier,
  sans secret, `mutating=False`), schéma function-calling simple.
- `custom_packs/nex/nex_agent/runtime.py` : enregistrement du tool dans
  `_tools_for` lorsqu'il figure dans `atelier_spec.tool_names` ; rien n'est
  exposé aux ateliers qui ne l'autorisent pas.
- `custom_packs/nex/nex_agent/ateliers/chat.py` : allowlist Chat =
  `("read_resource", "poc_echo")` ; capacité `tools` cohérente.
- Dégradation modèle sans capacité `tools` : le chat simple s'envoie sans
  schémas d'outils et signale l'avertissement (sans bloquer) ; vérifier/ajuster
  le chemin runtime concerné.
- Tests offline : schéma/exec refus hors allowlist (`prompt`/`code` ne peuvent
  pas appeler `poc_echo`), boucle tool-calling avec provider mocké qui émet un
  `tool_call` puis une réponse finale (aucun réseau), modèle `tools=false`
  dégradé, non-régression outils existants (`read_resource`, fichiers Code).

Hors périmètre : outils web réels Ollama/Tavily (PRD-030), configuration des
fournisseurs d'outils, UI de rendu des tools (T09), outils mutants/HITL.

## Plan d'attaque

- Contexte / faits observés : `tools/registry.py` (`ToolSpec`, `ToolRegistry`),
  `runtime.py:548-584` `_tools_for` construit le registre depuis
  `atelier_spec.tool_names` ; `runtime.py:763` injecte `schemas = registry.schemas()`
  dans la session provider ; boucle multi-tours déjà en place.
- Étapes : créer le `ToolSpec` → brancher l'enregistrement conditionnel →
  compléter l'allowlist Chat → traiter la dégradation `tools=false` et les
  notices → tests.
- Vérification prévue : test qui échoue si `poc_echo` est visible hors Chat, si
  la boucle ne renvoie pas le résultat au modèle, ou si un modèle sans `tools`
  échoue au lieu de dégrader.

## Critères d'acceptation

- [x] PRD-029 validé par l'utilisateur le 2027-01-01 avant exécution.
- [x] `poc_echo` enregistré uniquement pour les ateliers qui l'autorisent
      (Chat) ; appel hors allowlist refusé explicitement.
- [x] Boucle tool-calling bout-en-bout validée hors ligne avec un provider
      mocké ; aucun accès réseau/fichier dans le tool.
- [x] Modèle sans capacité `tools` : chat simple fonctionnel avec
      avertissement/notice non bloquant.
- [x] Tests ajoutés/mis à jour ; gates au vert.
- [x] Traces mises à jour : `STATUS.md`, PRD-029/ticket.
- [x] Commit atomique référencé `[PRD-029/TICKET-06]`.

## Notes / décisions

- Paramètres du PoC : `{"text": string}` → `"poc_echo: <text>"` ; nom et
  format définitifs proposés au PRD §5 point 6.
