# TICKET-04 — Inventaire non bloquant, cache et timeouts

- PRD : `PRD-028-nex-agent-provider-lifecycle`
- Statut : à faire
- Dépend de : PRD-027 (livré)
- Dernière maj : 2026-12-31

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-028 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Rendre l'inventaire providers non bloquant et borné (cache TTL, timeouts,
exécution hors boucle événementielle), sans changer la forme existante du
payload `/api/nex_agent/providers`.

## Périmètre

- `routes.py` / `runtime.py:providers_payload()` : exécuter l'inventaire sans
  bloquer la boucle événementielle (ex. `asyncio.to_thread`/exécuteur stdlib
  ou collecte bornée) ; préserver l'ordre/forme du payload, les champs
  existants et les ajouts PRD-027.
- Cache par provider avec TTL et invalidation (changement config/serveur,
  refresh explicite) ; budget/timeout par provider ; suppression des coûts
  N×2 probes par modèle (PolyStrata) et sous-processus 20 s bloquant répété ;
  parallélisation bornée ou séquentielle avec budget global.
- Possibilité de rafraîchir un provider (route/paramètre additif ou mécanisme
  interne pour T05) sans casser `/api/nex_agent/providers` ; erreur d'un
  provider isolée (les autres restent listés).
- Tests : provider lent/mort ne dépasse pas le budget, `providers_payload`
  répond pendant qu'un mock réseau dort, cache hit/miss/invalidation, payload
  identique aux champs près, provider en erreur n'empêche pas les autres.

Hors périmètre : UI d'affichage/refresh (T05), changement de la logique
d'inventaire Basalt/capacités (PRD-027), modification des timeouts des tours
LLM eux-mêmes.

## Plan d'attaque

- Contexte / faits observés : ETUDE-005 F-10 ; `routes.py:44-49`,
  `runtime.py:187-240`, `resources.py:45-95`, `adapters.py:670-705` ;
  `providers_payload` boucle synchrone avec sous-processus et probes.
- Étapes : mesurer/budgeter les coûts par provider → introduire cache TTL +
  invalidation (partagé avec T02) → offload/parallélisation route → tests avec
  mocks lents/morts → vérifier non-régression UI payload.
- Vérification prévue : test asynchrone/temps borné montrant que la route ne
  bloque pas ; test cache/invalidation ; test forme payload rétrocompatible ;
  gates.

## Critères d'acceptation

- [ ] PRD-028 validé par l'utilisateur (date) avant exécution.
- [ ] `/api/nex_agent/providers` ne bloque plus la boucle événementielle et
      respecte un budget borné par provider ; un provider mort n'empêche pas
      les autres.
- [ ] Cache TTL/invalidation effectif et documenté ; un refresh permet de voir
      un changement sans redémarrer SpaghUI.
- [ ] Forme du payload conservée (champs existants) ; ajouts PRD-027 inclus.
- [ ] Coûts N×2/PolyStrata réduits ou bornés ; aucun chargement de modèle par
      l'inventaire.
- [ ] Tests ajoutés/mis à jour ; gates projet au vert ; commit atomique
      `[PRD-028/TICKET-04]`.

## Notes / décisions

- Valeurs TTL/timeout et emplacement du cache à figer dans ce ticket et
  documenter (README/PRD).
- Ne pas introduire de dépendance externe ; rester stdlib/serveur existant.
