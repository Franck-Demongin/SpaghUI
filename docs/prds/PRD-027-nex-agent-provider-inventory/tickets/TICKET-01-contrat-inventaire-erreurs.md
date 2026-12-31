# TICKET-01 — Contrat d'inventaire, erreurs structurées et provenance

- PRD : `PRD-027-nex-agent-provider-inventory`
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-31

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-027 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Étendre le contrat `ModelDescriptor`/`InventoryResult` et les helpers HTTP pour
exposer provenance, état, erreurs structurées et inventaire dégradé, sans casser
le payload ni l'UI existants.

## Périmètre

- `providers/adapters.py` : champs additifs `ModelDescriptor` (label/alias,
  provenance, état, erreur/avertissement, chargé/courant si retenus) et
  sérialisation complète `as_dict()` ; `InventoryResult` distingue erreur fatale
  et inventaire dégradé (warning/source).
- `providers/http.py` : helper de requête JSON retournant statut/erreur
  structurée (sans casser `request_json` ni ses appelants) ; `probe_ok` ne
  considère plus 401/403/404/500 comme prêt (503 « starting » traité par les
  boucles d'attente).
- `runtime.py:providers_payload()` : exposer les champs additifs
  (`inventory_state`, `warning`, état/provenance par modèle), conserver tous les
  champs existants (`models`, `error`, `error_kind`, `key_present`, etc.) ;
  en mode dégradé, conserver les modèles sélectionnables avec avertissement.
- Tests : sérialisation additive, distinction erreur/dégradé, codes HTTP,
  compatibilité des champs existants.

Hors périmètre : découverte Basalt (T02), parsing des capacités v0.12 (T03),
refonte UI (PRD-028), suppression des contrats morts (T05).

## Plan d'attaque

- Contexte / faits observés : ETUDE-005 F-02/F-09/F-13 ; `adapters.py:75-106`,
  `runtime.py:187-240`, `http.py:14-54`. Aujourd'hui `loaded/current/error` ne
  sont ni remplis ni sérialisés ; `probe_ok` accepte tout `HTTPError` ; le
  fallback Basalt retourne un succès sans erreur.
- Étapes : définir le schéma additif (noms/types/défauts) → implémenter helpers
  HTTP structurés + `probe_ok` → étendre les descriptors/adapters sans changer
  les appelants → adapter `providers_payload` (additif, dégradé visible) →
  tests provider/routes/UI payload.
- Vérification prévue : tests unitaires qui échouent sans les nouveaux champs
  (state/provenance/warning) ; test 401/500 non prêt ; test payload
  rétrocompatible (anciens champs toujours présents) ; gate
  `custom_packs/tests` + `spaghui_app/tests`.

## Critères d'acceptation

- [x] PRD-027 validé par l'utilisateur le 2026-12-31 avant exécution.
- [x] `as_dict()` expose de façon additive provenance/état/erreur/avertissement.
- [x] `InventoryResult` ne masque plus une erreur fatale ; fallback dégradé
      explicitement marqué et modèles conservés.
- [x] `probe_ok` ne traite plus 4xx/5xx comme disponible (503 géré par
      l'attente) ; tests des codes HTTP.
- [x] Payload `/api/nex_agent/providers` rétrocompatible (champs existants
      inchangés) ; aucune régression UI/tests existants.
- [x] Tests ajoutés/mis à jour ; gates projet au vert.
- [x] Traces mises à jour : `STATUS.md`, PRD, `CHANGELOG.md` si notable.
- [x] Commit atomique référencé `[PRD-027/TICKET-01]`.

## Notes / décisions

- Livré : `ModelDescriptor` additif (`label`, `alias`, `provenance`, `state`,
  `warnings`) + sérialisation complète (`loaded/current/error/warnings`) ;
  `InventoryResult` porte `warning`/`degraded`/`state` ; `InventoryError.status`.
- `http.fetch_json_result()`/`JsonFetchResult` conserve statut/erreur/détail ;
  `request_json()` garde son contrat `dict|None` ; `probe_ok()` ne considère
  plus 4xx/5xx comme prêt.
- `AdapterContext.request_json_result` est câblé par `ProviderFactory` (enveloppe
  `fetch_json` injecté pour les tests) ; `providers_payload()` expose `warning`,
  `degraded`, `inventory_state` de façon additive.
- Tests ajoutés : `custom_packs/tests/test_nex_agent_inventory_contract.py`
  (6 tests) ; tests providers/Basalt existants ciblés OK.
- Fallback Basalt dégradé réel câblé en T02.
