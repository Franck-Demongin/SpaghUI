# TICKET-02 — Réinjection ponctuelle et épingle backend/projection

- PRD : `PRD-025-nex-agent-compaction-resources`
- Statut : à faire
- Dépend de : T01
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : attendre la validation explicite du PRD-025.

## Objectif

Permettre la réinjection ponctuelle d'une ressource référencée et l'épinglage
persistant d'une ressource dans la projection, à travers des routes scopées et
une projection adaptée (vision/placeholder), sans casser la compaction.

## Périmètre

- Routes `POST /api/nex_agent/<atelier>/session/resources/restore` et
  `/pin` (pin/unpin) : validation session/atelier, existence asset/fichier,
  blacklist, plafonds (défaut à trancher §5 n° 7), audit `resource`
  (`restore`/`pin`/`unpin`).
- Projection : `pinned_resources` injectées comme bloc de contexte dédié après
  le résumé (jamais inclus dans le span résumé), image en data URI si modèle
  vision sinon placeholder `[image — asset <label>]`, fichiers/artefacts par
  référence ; comptées dans `estimate_context_tokens` et le budget/compaction ;
  garde-fou si épingles seules > seuil (erreur/avertissement propre, pas de
  boucle).
- Restauration ponctuelle : prépare la réutilisation de l'asset/référence pour
  le prochain message sans dupliquer le contenu ; contrôles vision pour
  nouvelles pièces jointes.
- Tests sans GPU : projection avec/sans épingle, compaction répétée préservant
  les épingles, vision→non-vision→vision, plafonds, audit, erreurs propres.

## Plan d'attaque

- Contexte : `context_projection.projected_messages`,
  `runtime._load_chat_history`, compaction `prepare_compaction`/`compact_record`,
  routes scoped.
- Étapes : stockage/validation refs → projection/compaction → routes/audit →
  tests.

## Critères d'acceptation

- [ ] PRD-025 validé par l'utilisateur (date) avant exécution.
- [ ] Épingle survit aux compactions/réouverture/sessions ; jamais résumée.
- [ ] Réinjection ponctuelle réutilise l'asset/référence sans duplication.
- [ ] Placeholder/vision et garde-fous budget propres.
- [ ] Tests ajoutés ; gates `custom_packs/tests`, `spaghui_app/tests`.
- [ ] Commit atomique `[PRD-025/TICKET-02]`.

## Notes / décisions
