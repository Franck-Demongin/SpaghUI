# Note de compatibilité — Basalt v0.12 et PRD-027

Date : 2026-12-31. Référence : PRD-012 (provider Basalt géré) + PRD-027
(socle providers, inventaire et capacités par modèle).

## Contexte

PRD-012 a été livré et validé avec Basalt **v0.11.0** et une config mono-modèle
(`configs/qwen4-stq40.json`, alias `qwen4-stq4`) : lancement managé sur un seul
fichier `config`, inventaire basé sur `/v1/models` sinon `default_model`
déclaré, capacités thinking/vision statiques dans `settings.toml`. Basalt
**v0.12.0** ajoute le multi-modèles, des métadonnées par modèle dans
`/v1/models`, `/props?model=` et un déchargement ciblé par modèle.

## Ce que PRD-027 change (justifié dans PRD-027 §3)

1. **Découverte des configs** : lecture de `<directory>/configs/*.json` (hors
   `*.totals.json`/JSON invalides) en plus de `spec.config` ; inventaire union
   `/v1/models` + configs + modèles déclarés, avec provenance/alias/libellé.
2. **Résolution du lancement** : `basalt_launch_command(spec, model)` choisit la
   config déclarant le modèle demandé (alias ou nom de fichier) ; `spec.config`
   reste le fallback v0.11, `command` prioritaire ; modèle absent des configs
   découvertes = erreur explicite.
3. **Inventaire dégradé non silencieux** : serveur injoignable => modèles
   config déclarés restent sélectionnables mais marqués `source=config`,
   `state=unverified`, `degraded`/`warning`/`inventory_state` dans le payload ;
   l'erreur n'est plus effacée.
4. **Capacités par modèle v0.12** : parsing `reasoning`, modalités, contexte,
   statut/erreur depuis `/v1/models` ; `/props?model=` pour contexte/vision ;
   fallback statique/config v0.11 ; `capabilities.context_window` config reste
   prioritaire (PRD-023).
5. **Validation de session** : un modèle absent d'un inventaire en ligne
   autoritaire est refusé explicitement ; hors ligne/erreur d'inventaire, la
   préparation reste permissive. `check_models` reste accepté pour compatibilité
   mais la validation effective utilise l'inventaire.
6. **Compatibilité conservée** : `kind="basalt"`, clés `settings.toml`,
   `lifecycle`, `command`, contrat `unload/busy`, superviseur et logs inchangés ;
   v0.11 fonctionne par fallback des champs absents.

## Ce qui reste hors PRD-027

Machine d'état serveur complète, bascule/chargement à chaud, rechargement config
sûr, libération multi-modèles, inventaire non bloquant/cache et UI
provenance/état/refresh sont traités par **PRD-028** (brouillon/validé selon
avancement, dépend de PRD-027).


## Complément PRD-028 (cycle de vie, ressources, UI)

- `ProviderRuntime` expose un état vérifiable (`idle/starting/ready/failed/stopped`,
  `loaded_model`, `identity`, `served_models`, `last_error`) ; `start_managed`
  ne marque plus prêt avant vérification ; un crash du processus possédé est
  détecté et relancé à l'usage suivant.
- `ensure_ready(desired)` vérifie identité (`service=basalt`), `/v1/models`, le
  modèle cible et son état ; serveur externe ne servant pas le modèle demandé =
  erreur explicite sans le tuer ; processus possédé servant un autre modèle =
  arrêt/relance avec la config résolue ; PolyStrata bascule réellement si
  autorisée et refuse sinon (plus de modèle silencieusement différent).
- Reload settings/configs Basalt différé hors tour actif (`settings_reload_pending`),
  config invalide sans effet ; caches invalidés via nouvelle factory.
- Release Basalt par modèle chargé (`basalt_loaded_models` -> `/v1/unload` par
  nom), échecs `busy`/5xx/404 explicites (`errors` optionnel) sans retry busy
  infini ; `release_competing_resources` refuse le lancement concurrent si la
  libération échoue.
- Inventaire cache TTL 30 s par provider + refresh `?refresh=1[&provider=id]`,
  route hors boucle événementielle ; UI provenance/alias/état/erreurs/refresh
  et blocage explicite des modèles indisponibles/en échec.
