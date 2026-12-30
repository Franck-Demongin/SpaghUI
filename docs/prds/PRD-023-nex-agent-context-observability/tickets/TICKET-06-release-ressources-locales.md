# TICKET-06 — Libération des ressources locales à la bascule et robustesse de release

- PRD : `PRD-023-nex-agent-context-observability`
- Statut : à faire
- Dépend de : T03
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : PRD-023 validé le 2026-12-30 ; incident IRL §8.

## Objectif

Libérer le modèle local concurrent avant de démarrer/charger un autre modèle
local (bascule provider/modèle) et rendre `release()` fiable (annulation des
tours actifs, retry borné, classement correct `busy`/`not loaded`).

## Périmètre

- `providers/resources.py` : `release_ollama_models(base_url, *, timeout=2.0,
  keep: str | None = None)` ignore le modèle `keep` (pour ne pas décharger la
  cible) ; comportement existant conservé sans `keep`.
- `providers/adapters.py` :
  - `BasaltAdapter.release_competing_resources` et
    `PolystrataAdapter.release_competing_resources` : déchargement best-effort
    (`unload_basalt_model`/`unload_polystrata_model`, timeout court, `busy`/
    erreurs avalés, serveur laissé vivant) ;
  - `OllamaNativeAdapter.ensure_ready` : si le modèle cible est **local**
    (`resolve_local`), appeler `ctx.release_competing(provider_id)` puis
    décharger les autres modèles Ollama chargés (`keep` = modèle cible) ; ne
    rien libérer pour un modèle cloud ;
  - vérifier que managé → Ollama local, Ollama local → managé et managé →
    managé libèrent bien le concurrent.
- `runtime.py` :
  - `release(all=True) | release(all=False)` : annuler les tours actifs ciblés
    (`cancel_active_turns` borné) avant déchargement, puis retenter une fois
    les providers restés `busy` ; conserver `_touched_local` cohérent ;
  - Basalt en `all=True` : décharger via `unload_basalt_model(chat_url, "")`
    (le serveur décharge le modèle affiché/chargé, pas `spec.default_model`) ;
  - `_release_managed` : une erreur de transport / serveur injoignable (sonde
    `/health` KO) est classée `not loaded` (retiré de `_touched_local`, pas de
    `busy`), pas `busy` ;
  - `release_local_resources()` garde son contrat (cancel + retry + marqueur
    `NEX_AGENT_RELEASE_BUSY`).
- Tests sans GPU : `release_ollama_models(keep=...)` ; release_competing
  Basalt/PolyStrata (mock unload, busy/erreur avalés) ; Ollama `ensure_ready`
  local libère concurrent + autres modèles Ollama, cloud ne libère pas ;
  `release(all=True)` avec tour actif (cancel) et busy puis retry ; serveur
  injoignable → `not loaded` ; mise à jour des tests existants qui attendaient
  `qwen4-stq4` comme argument d'unload all.

Hors périmètre : UI (T07), refonte du cycle de vie des serveurs managés,
changement des options utilisateur.

## Plan d'attaque

- Contexte / faits : §8.1 de PRD-023 ; l'asymétrie `release_competing` et le
  classement `busy` sont confirmés par lecture de `adapters.py`,
  `runtime.py`, `factory.py` (ProviderRuntime.exited) et `resources.py`.
- Étapes : resources `keep` → release_competing adapters → Ollama local
  ensure_ready → runtime release (cancel/retry/not loaded/Basalt "") → tests.

## Critères d'acceptation

- [ ] PRD-023 validé par l'utilisateur le 2026-12-30 avant exécution.
- [ ] Bascule Basalt/PolyStrata → Ollama local (ou managé → managé) libère le
      modèle concurrent avant chargement ; modèle cloud non concerné.
- [ ] `release(all=True)` annule les tours actifs, retente les busy une fois,
      classe un serveur arrêté `not loaded`, décharge Basalt chargé quel que
      soit son nom.
- [ ] Tests ajoutés ; gates au vert (`custom_packs/tests`, `spaghui_app/tests`).
- [ ] Traces mises à jour (`STATUS.md`, PRD, CHANGELOG).
- [ ] Commit atomique `[PRD-023/TICKET-06]`.

## Notes / décisions
