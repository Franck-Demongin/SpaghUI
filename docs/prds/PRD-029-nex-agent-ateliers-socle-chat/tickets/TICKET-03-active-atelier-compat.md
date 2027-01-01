# TICKET-03 — Compatibilité `active_atelier` et défaut des nouveaux nœuds

- PRD : `PRD-029-nex-agent-ateliers-socle-chat`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-029 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Faire de `chat` le défaut des nouveaux nœuds (`active_atelier`) : les
workflows portant explicitement `prompt`/`code` gardent leur valeur, sans
traitement spécial de l'existant.

## Périmètre

- `custom_packs/nex/nex_agent/__init__.py` : champ `active_atelier` →
  options `[["chat","Chat"],["prompt","Prompt"],["code","Code"]]`, défaut
  `"chat"`.
- `custom_packs/nex/web/nex_agent/index.js` : normalisation/whitelist de
  `active_atelier` à partir du payload ateliers (Chat inclus), restauration à
  la réouverture/au rechargement, `setParams` inchangé ; tant que l'UI Chat
  n'est pas livrée (T09), un `active_atelier="chat"` non monté ne doit pas
  casser la modale (fallback visuel documenté, sans écraser le param).
- Vérifier la sérialisation des params de workflow : `context.getParams()`
  (`spaghui_app/web/node-extensions.js`) applique le défaut du champ si le
  paramètre n'est pas stocké ; un ancien workflow **sans** `active_atelier`
  suit donc `chat` (assumé : les conversations actuelles sont migrées dans
  `legacy` en T02, aucun fallback `prompt` requis).
- Tests : schéma nœud (options/ordre/défaut), workflow avec `"prompt"`/`"code"`
  explicite conservé, workflow legacy sans champ → défaut `chat`, tests
  statiques UI adaptés (`test_nex_agent_ui_ateliers.py`,
  `test_nex_agent_ui_session_ownership.py`).

Hors périmètre : rendu de l'atelier Chat (T07→T09), migration de workflows
existants (aucune écriture automatique), sessions legacy (T02), modification
du cœur (`node-extensions.js`).

## Plan d'attaque

- Contexte / faits observés : `nex_agent/__init__.py:58`
  (`active_atelier` défaut `"prompt"`, options prompt/code) ;
  `index.js:381` whitelist `["prompt","code"]` avec fallback `"prompt"` ;
  `node-extensions.js:220` `getParams()` remplace l'absence par `spec.default` ;
  `workflow/Local/*/*.json` contiennent déjà `"active_atelier": "prompt"` (PRD-026).
- Étapes : mettre à jour le schéma nœud → adapter normalisation front/fallback →
  documenter la règle de compat → tests.
- Vérification prévue : test qui échoue si un workflow contenant
  `"active_atelier":"prompt"` ouvre Chat, ou si un nouveau nœud n'a pas `chat`,
  ou si l'absence de param casse la modale ; test backend confirmant le défaut
  core `chat`.

## Critères d'acceptation

- [x] PRD-029 validé par l'utilisateur le 2027-01-01 avant exécution.
- [x] Nouveaux nœuds et core : `active_atelier` par défaut `chat`, Chat en
      premier dans les options ; workflows explicites `prompt`/`code`
      conservés.
- [x] Workflow legacy sans `active_atelier` : suit le défaut `chat`, sans
      crash UI ; aucune compatibilité spéciale.
- [x] Tests ajoutés/mis à jour ; gates au vert ; `node --check` OK.
- [x] Traces mises à jour : `STATUS.md`, PRD-029/ticket, `CHANGELOG.md` si
      notable.
- [x] Commit atomique référencé `[PRD-029/TICKET-03]`.

## Notes / décisions

- Décision utilisateur du 2027-01-01 (§5 point 2) : plus de contraintes liées
  aux conversations/sessions existantes (migrées dans `legacy`, T02) ; seul le
  paramètre explicite `prompt`/`code` conserve sa valeur naturellement.
