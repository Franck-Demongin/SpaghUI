# TICKET-03 — Ressources locales et libération par modèle

- PRD : `PRD-028-nex-agent-provider-lifecycle`
- Statut : validé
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

- [x] PRD-028 validé par l'utilisateur le 2026-12-31 avant exécution.
- [x] `release(all=True)` libère tous les modèles Basalt chargés (ou échoue
      explicitement) ; `release` ciblé libère le modèle effectif.
- [x] Un échec d'unload (busy/5xx/404) n'est plus silencieux ; le provider
      concurrent n'est pas lancé sans libération confirmée (stratégie tranchée
      et documentée).
- [x] Contrats `busy`/`NEX_AGENT_RELEASE_BUSY`/arrêt serveur conservés ; aucun
      serveur externe tué.
- [x] Ollama libère l'ancien modèle au changement ; aucun modèle résident
      inutile en test.
- [x] Tests ajoutés/mis à jour ; gates projet au vert ; commit atomique
      `[PRD-028/TICKET-03]`.

## Notes / décisions

- Point ouvert §5 n°8 tranché : **refus explicite du lancement concurrent** si
  la libération d'un provider concurrent échoue (busy/5xx/404) sur un serveur
  joignable ; un serveur injoignable n'a rien à libérer (best-effort sans
  erreur). Contrat `busy`/`NEX_AGENT_RELEASE_BUSY` conservé pour le release
  workflow/UI ; un 404 de modèle ciblé devient une erreur explicite
  (`result["errors"]`, optionnel) et n'est plus retryé en `busy` infini.
- `resources.basalt_loaded_models()` lit `/v1/models` : renvoie les ids
  `status=loaded` ; `[]` si le serveur répond sans modèle chargé ; fallback ids
  uniques si statut absent (v0.11) ; `None` si endpoint injoignable/illisible.
- `release(all=True)` Basalt décharge chaque modèle chargé (nom explicite) ;
  repli historique `{}` seulement si `/v1/models` illisible ; agrégation
  busy/config_error. `release(all=False)` ciblé utilise le modèle effectif.
- `release_competing_resources()` Basalt/PolyStrata ne masque plus les échecs :
  busy/5xx lèvent une erreur avant lancement concurrent ; serveur injoignable
  ignoré.
- Ollama : libère l'ancien modèle au changement (T01) ; le suivi
  `_touched_local` utilise le modèle effectif après `ensure_ready`
  (`start_turn`/`repair_prompt`), plus seulement le modèle demandé.
- Tests : `custom_packs/tests/test_nex_agent_resource_release.py` (6 tests) ;
  tests existants adaptés aux nouveaux contrats (mocks `basalt_loaded_models`,
  refus concurrent) ; `custom_packs/tests` 375/375 OK, `spaghui_app/tests`
  179/179 OK. Aucun serveur/modèle réel modifié par les tests.
