# TICKET-03 — Ressources locales et libération par modèle

- PRD : `PRD-028-nex-agent-provider-lifecycle`
- Statut : à faire
- Dépend de : T01
- Dernière maj : 2026-12-31

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-028 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Libérer réellement chaque modèle local chargé (multi-modèles Basalt inclus) et
ne plus masquer les échecs de libération, en préservant les contrats `busy` et
`NEX_AGENT_RELEASE_BUSY` existants.

## Périmètre

- `runtime.py` : suivre les couples `(provider, model effectif)` réellement
  utilisés/chargés (pas seulement le modèle demandé) ; `_touched_local`,
  `release(all=False|True)`, `release_local_resources()` utilisent l'état réel ;
  arrêt/relâchement compatible PRD-012/023/024.
- `providers/resources.py` / `adapters.py` :
  - Basalt : libérer explicitement chaque modèle chargé (`/v1/unload` avec nom)
    ou procédure « tous modèles » vérifiée selon version ; ne plus utiliser `{}`
    comme « tout libérer » en v0.12 ; vérifier l'état post-release ; `404 modèle
    inconnu` = erreur de configuration claire, pas `busy` infini.
  - `release_competing_resources()` : ne plus avaler les exceptions ; si la
    libération échoue (busy/5xx), ne pas lancer le provider concurrent ou
    remonter l'erreur explicitement (trancher avec preuve) ; préserver un
    serveur externe non tué.
  - Ollama : libérer l'ancien modèle lors d'un changement de modèle même si
    l'état serveur est déjà prêt (`keep=target`).
- Tests : multi-modèles Basalt (plusieurs modèles chargés), unload ciblé/all,
  busy/404/5xx, release avant workflow (`NEX_AGENT_RELEASE_BUSY`), Ollama switch
  keep, non-régression release_switch/routes/basalt.

Hors périmètre : machine d'état initiale (T01), reload config (T02), UI (T05).

## Plan d'attaque

- Contexte / faits observés : ETUDE-005 F-05/F-11 ; `runtime.py:1749-1895`,
  `resources.py:297-349`, `adapters.py:513-522`, handler Basalt v0.12
  `672-702` (`/v1/unload` sans modèle = `router.shown()` uniquement).
- Étapes : définir la stratégie de libération (par modèle / all vérifié) et le
  comportement d'échec → implémenter suivi modèle effectif → adapter Basalt/
  Ollama/competing → tests mocks HTTP/processus et tests runtime existants.
- Vérification prévue : test qui échoue si deux modèles Basalt restent chargés
  après `release(all=True)` simulé ; test qui échoue si un échec d'unload est
  silencieux ; test busy/workflow préservé ; gates.

## Critères d'acceptation

- [ ] PRD-028 validé par l'utilisateur (date) avant exécution.
- [ ] `release(all=True)` libère tous les modèles Basalt chargés (ou échoue
      explicitement) ; `release` ciblé libère le modèle effectif.
- [ ] Un échec d'unload (busy/5xx/404) n'est plus silencieux ; le provider
      concurrent n'est pas lancé sans libération confirmée (stratégie tranchée
      et documentée).
- [ ] Contrats `busy`/`NEX_AGENT_RELEASE_BUSY`/arrêt serveur conservés ; aucun
      serveur externe tué.
- [ ] Ollama libère l'ancien modèle au changement ; aucun modèle résident
      inutile en test.
- [ ] Tests ajoutés/mis à jour ; gates projet au vert ; commit atomique
      `[PRD-028/TICKET-03]`.

## Notes / décisions

- Trancher le point ouvert §5 n°8 : refus explicite du provider concurrent vs
  retry borné sur `busy` ; consigner la décision avec test de non-régression
  workflow `NEX_AGENT_RELEASE_BUSY`.
- Ne pas modifier `~/Dev/Basalt/` ni lancer de chargement lourd pour les tests
  unitaires (mocks) ; IRL bornée en T06.
