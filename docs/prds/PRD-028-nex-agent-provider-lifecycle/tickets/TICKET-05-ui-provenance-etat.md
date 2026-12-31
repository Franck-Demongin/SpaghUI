# TICKET-05 — UI providers : provenance, alias, état, erreurs et rafraîchissement

- PRD : `PRD-028-nex-agent-provider-lifecycle`
- Statut : à faire
- Dépend de : T04, PRD-027 (livré)
- Dernière maj : 2026-12-31

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-028 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Afficher dans la modale `nexAgent` la provenance, l'alias/libellé, l'état et
les erreurs/avertissements des modèles providers, avec un rafraîchissement
explicite, sans casser la propriété de session PRD-026.

## Périmètre

- `custom_packs/nex/web/nex_agent/index.js` (et éventuels helpers partagés) :
  - sélecteur modèle : libellé lisible + alias/fichier/provenance (ex.
    `muse-stq30 — Muse-Glimmer-1.5`), distinction modèle servi (probe) vs
    déclaré non vérifié (config/fallback) ;
  - badges/état : `ready/loading/unloaded/failed/unverified`, erreur/avertissement
    provider/modèle, auth manquante, inventaire dégradé ; pas de faux badge
    « prêt » sur un fallback ;
  - comportement d'envoi : message explicite/blocage si modèle indisponible ou
    en échec (sans bloquer les sessions legacy ni les modèles valides) ;
  - rafraîchissement global et par provider (bouton existant + refresh ciblé si
    retenu T04), état de chargement visible, pas de gel de modale ;
  - sélecteurs/sessions : conserver strictement PRD-026 (projection
    `state.session`, mise à jour immédiate, verrouillage tour actif, défauts
    backend alignés T04).
- Tests : Node/statiques sur rendu des nouveaux champs/états/alias/erreurs,
  payload rétrocompatible (ancien payload sans nouveaux champs continue de
  fonctionner), `node --check`.
- Documentation : README/UI `nex_agent` (légende états/provenance/refresh).

Hors périmètre : refonte visuelle complète de la modale, modification de la
logique d'inventaire (PRD-027/T04), surcharge fenêtre de contexte.

## Plan d'attaque

- Contexte / faits observés : ETUDE-005 F-09/F-12 ; `index.js:963-1008`,
  `1425-1450`, `1819-1860`, `2077` ; champs additifs PRD-027/T01 et route
  T04.
- Étapes : définir le rendu des états/provenance à partir du payload réel →
  implémenter sans régression PRD-026 → brancher refresh/état de chargement →
  tests Node/statiques → vérification manuelle légère si possible.
- Vérification prévue : test rendu des labels/états/erreurs, test compatibilité
  ancien payload, test `node --check`, revue des interactions session
  (changement provider/modèle, tour actif, réouverture).

## Critères d'acceptation

- [ ] PRD-028 validé par l'utilisateur (date) avant exécution.
- [ ] L'UI distingue clairement alias/libellé, provenance et état de chaque
      modèle ; fallback dégradé et erreurs visibles.
- [ ] Un modèle indisponible/en échec ne peut plus être envoyé par erreur
      (message explicite), sans casser sessions legacy/modèles valides.
- [ ] Refresh global/par provider fonctionne sans geler la modale ; état de
      chargement visible.
- [ ] Aucune régression PRD-026 : session propriétaire, projection, verrou tour
      actif, persistance atelier actif inchangés.
- [ ] Tests ajoutés/mis à jour ; `node --check` et gates au vert ; commit
      atomique `[PRD-028/TICKET-05]`.

## Notes / décisions

- Format exact des labels et badges à figer à partir des champs PRD-027/T01 ;
  prévoir absence gracieuse des nouveaux champs (rétrocompatibilité).
- Ne pas déplacer la propriété de config/session hors de `state.session`.
