# TICKET-02 — Statuts, erreurs, rafraîchissement et notifications providers

- PRD : `PRD-032-nex-agent-ui-providers-zones`
- Statut : à faire
- Dépend de : T01
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-032 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Afficher dans la section Providers / Models les états, capacités, clés,
erreurs/warnings et le rafraîchissement provider, avec blocage explicite et
notifications cohérentes.

## Périmètre

- Affichage : inventaire provider (`ok/degraded/error/empty`), warning/erreur,
  modèle (libellé/alias/provenance/état/erreur), capacités (vision/tools/
  contexte/thinking), `key_present` (booléen uniquement), `settings_reload_pending`,
  état de chargement ; aucune valeur secrète.
- Actions : refresh global (`Refresh providers`) et ciblé par provider (`↻`),
  cohérent avec `/api/nex_agent/providers?refresh=1` ; états de chargement/
  erreur ; toasts/notifications via service PRD-029 et statut Chat, sans
  doublon.
- Blocage modèle indisponible/en échec aligné Prompt/Code (message explicite,
  sélecteurs/Envoyer désactivés ou erreur à l'envoi) ; préserver les modèles
  `unverified` hors ligne.
- Tests offline/statiques + headless (inventaire dégradé, erreur provider,
  modèle en échec, clé absente, refresh ciblé, projection session toujours
  valide) ; `node --check`.

Hors périmètre : édition de clés/secrets, config providers TOML, footer
Settings (T03), backend providers (réutiliser le payload PRD-027/028).

## Plan d'attaque

- Contexte / faits observés : payload providers PRD-027/028
  (`providers_payload`, `/api/nex_agent/providers`), helpers `modelStateLabel`,
  `inventoryStateLabel`, `formatModelOption`, `modelBlockReason`, badges/warnings
  Prompt legacy ; tokens toasts PRD-029.
- Étapes : définir le rendu compact d'état/capacités → brancher refresh/erreurs
  → blocage/notifications → tests.
- Vérification prévue : test qui échoue si un secret apparaît, si un modèle en
  échec reste sélectionnable/envoyable, ou si le refresh ciblé ne rafraîchit
  pas le bon provider.

## Critères d'acceptation

- [ ] PRD-032 validé par l'utilisateur avant exécution.
- [ ] États/capacités/clés/erreurs/warnings visibles sans secret ; refresh
      global/ciblé fonctionnel ; blocage modèle indisponible explicite.
- [ ] Toasts/statut non dupliqués ; projection session PRD-026 préservée.
- [ ] Tests ajoutés ; gates au vert ; commit atomique `[PRD-032/TICKET-02]`.

## Notes / décisions

- Réutiliser les helpers de formatage existants si possible ; pas de nouveau
  réseau hors payload/refresh existants.
