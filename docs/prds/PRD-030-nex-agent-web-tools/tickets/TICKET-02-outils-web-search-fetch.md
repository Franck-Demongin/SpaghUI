# TICKET-02 — Outils `web_search`/`web_fetch` et exposition Chat sécurisée

- PRD : `PRD-030-nex-agent-web-tools`
- Statut : à faire
- Dépend de : T01
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-030 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Enregistrer `web_search` et `web_fetch` dans le registre runtime, uniquement
pour Chat quand un fournisseur prêt couvre la capacité, avec validation d'URL
et bornes de sécurité.

## Périmètre

- `custom_packs/nex/nex_agent/tools/web.py` (ou équivalent) : `ToolSpec`
  `web_search` (arguments `query`, `max_results?` borné défaut ~5 plafond ~10)
  et `web_fetch` (`url`) ; handlers délèguent au fournisseur résolu par
  capacité (T01) ; résultats normalisés + troncature existante ; erreurs
  `ToolError` structurées/sans secret.
- Sécurité `web_fetch` : `http`/`https` seulement, refus identifiants/URL
  invalide, refus private/loopback/link-local/métadonnées après analyse de
  l'hôte (et redirections contrôlées), taille de réponse et timeout bornés,
  contenu non fiable (données seulement).
- Runtime : capacité Chat `web.search`/`web.fetch` activée (`ateliers/chat.py`
  + UI capability map si besoin) ; enregistrement conditionnel des outils dans
  `_tools_for`/registre Chat uniquement si capacité active ET fournisseur prêt ;
  sinon Chat fonctionne sans l'outil avec avertissement/notice non bloquant
  (`tool_warning`/payload) ; Prompt/Code inchangés (aucun outil web).
- Tests offline : résolution capacité/fournisseur, fallback, absence de
  fournisseur (outils omis + warning), Prompt/Code refus, boucle tool-calling
  mockée `web_search`/`web_fetch`, URL privées/invalides refusées, bornes,
  troncature, non-régression `poc_echo`/`tools=false`.

Hors périmètre : implémentation HTTP Ollama/Tavily (T03/T04), UI état/notice
(T05), cache/cartes de résultats.

## Plan d'attaque

- Contexte / faits observés : `runtime._tools_for`, `_supports_tools`,
  `tools/registry.py`, `tools/truncation.py`, `ateliers/base.py` capabilities,
  `ChatAtelier.tool_names = ("read_resource", "poc_echo")` (PRD-029).
- Étapes : définir adaptateurs d'outils/schémas → validation URL/bornes →
  branchement registre conditionnel → capacités Chat/warnings → tests offline.
- Vérification prévue : tests qui échouent si Prompt/Code voient un outil web,
  si un modèle sans provider reçoit un schéma d'outil, si une URL privée est
  acceptée, ou si une absence de fournisseur bloque le chat.

## Critères d'acceptation

- [ ] PRD-030 validé par l'utilisateur avant exécution.
- [ ] Outils `web_search`/`web_fetch` enregistrés/refusés selon allowlist,
      capacités et disponibilité fournisseur ; Chat dégradé proprement sinon.
- [ ] Validation d'URL/refus cibles privées/bornes/troncature effectifs ;
      résultats/erreurs sans secret.
- [ ] Tests offline ajoutés ; aucune régression Chat/Prompt/Code/PoC.
- [ ] Traces mises à jour ; gates au vert.
- [ ] Commit atomique référencé `[PRD-030/TICKET-02]`.

## Notes / décisions

- Noms neutres `web_search`/`web_fetch` ; le fournisseur effectif est résolu
  par le catalogue (pas de nom d'outil spécifique à Ollama/Tavily).
