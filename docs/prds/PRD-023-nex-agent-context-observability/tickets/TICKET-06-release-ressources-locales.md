# TICKET-06 — Libération des ressources locales à la bascule et robustesse de release

- PRD : `PRD-023-nex-agent-context-observability`
- Statut : validé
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

- [x] PRD-023 validé par l'utilisateur le 2026-12-30 avant exécution.
- [x] Bascule Basalt/PolyStrata → Ollama local (ou managé → managé) libère le
      modèle concurrent avant chargement ; modèle cloud non concerné.
- [x] `release(all=True)` annule les tours actifs, retente les busy une fois,
      classe un serveur arrêté `not loaded`, décharge Basalt chargé quel que
      soit son nom.
- [x] Tests ajoutés (`test_nex_agent_release_switch.py`, 8 tests) ; gates
      `custom_packs/tests` 267/267, `spaghui_app/tests` 179/179.
- [x] Traces mises à jour (`STATUS.md`, PRD, CHANGELOG).
- [x] Commit atomique `[PRD-023/TICKET-06]`.

## Notes / décisions

- Livré : `release_ollama_models(..., keep=)` ; `release_competing_resources`
  best-effort pour Basalt/PolyStrata ; `OllamaNativeAdapter.ensure_ready`
  libère les concurrents + autres modèles Ollama (sauf cible) pour un modèle
  local et rien pour un cloud ; `runtime.release()` annule les tours actifs,
  retente une fois les busy (all et ciblé), décharge Basalt avec nom vide en
  `all=True`, classe un serveur injoignable (`probe_ok` KO) en `unloaded`/
  `not loaded` au lieu de `busy`, timeout d'unload 10 s ; tests existants
  ajustés (Basalt `all=True` attend `""`).
- Vérifié : OOM documenté §8.1 (Basalt 15 077 MiB + Ollama 9,6 Go) ; la
  sonde `/api/show` de PRD-023 n'alloue pas de VRAM.
