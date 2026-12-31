# TICKET-02 — Rechargement de configuration sûr et invalidation

- PRD : `PRD-028-nex-agent-provider-lifecycle`
- Statut : à faire
- Dépend de : T01
- Dernière maj : 2026-12-31

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-028 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Rendre le rechargement de configuration atomique et non destructif : ne jamais
tuer un serveur managé pendant un tour actif, et invalider correctement les
caches/sessions lors d'un changement de config ou de configs Basalt.

## Périmètre

- `runtime.py:factory()` : signature étendue (settings + configs Basalt
  découvertes/PRD-027 si applicable) ; validation complète avant toute
  application ; si un tour actif utilise l'ancienne factory/config, appliquer
  au repos suivant (ou retourner l'ancienne + état `reload_pending` documenté)
  sans `old.stop()` ; arrêt des anciens processus possédés uniquement hors tour
  actif ; reload immédiat conservé au repos.
- Invalidation des caches du factory (thinking, contexte, inventaire/résolution
  config) sur changement settings/configs ; revalidation non destructive des
  sessions orphelines (provider/modèle supprimé) — lisibles, erreur explicite à
  la modification/au tour, pas de suppression automatique.
- `providers_payload()`/réponses : exposer un état de reload en attente si
  retenu (additif), sans casser la forme existante.
- Tests : `touch`/commentaire settings au repos (reload immédiat), modification
  avec tour actif (aucun kill, application différée/erreur explicite), config
  invalide (pas de perte de l'ancienne), config Basalt modifiée (invalidation),
  sessions orphelines lisibles, non-régression sessions/tours.

Hors périmètre : inventaire non bloquant/cache TTL (T04), UI détaillée (T05),
release (T03).

## Plan d'attaque

- Contexte / faits observés : ETUDE-005 F-08 ; `runtime.py:157-185,307-327`,
  `_run_turn` détient la factory locale (`runtime.py:662,758-760`),
  `factory.py:131-141`.
- Étapes : définir la politique de reload pendant tour (proposition : différé
  au prochain appel hors tour + état visible ; trancher en notes) → implémenter
  signature/validation/application différée → invalidation caches/configs →
  tests de concurrence/reload.
- Vérification prévue : test qui échoue si `old.stop()` est appelé pendant un
  tour actif ; test reload commentaire ; test config invalide ; test session
  orpheline ; gates + vérification manuelle que le serveur managé reste vivant.

## Critères d'acceptation

- [ ] PRD-028 validé par l'utilisateur (date) avant exécution.
- [ ] Un reload de `settings.toml` ou changement de config Basalt ne tue pas un
      serveur managé pendant un tour actif ; l'ancienne config reste utilisable
      jusqu'à la fin du tour.
- [ ] Reload au repos immédiat et arrêt propre conservé ; config invalide ne
      remplace pas l'état valide en cours.
- [ ] Caches invalidés sur config modifiée ; sessions orphelines lisibles et
      signalées explicitement, sans suppression.
- [ ] Politique de reload (différé/erreur) documentée dans README/PRD/CHANGELOG.
- [ ] Tests ajoutés/mis à jour ; gates projet au vert ; commit atomique
      `[PRD-028/TICKET-02]`.

## Notes / décisions

- Trancher en début de ticket : reload différé au prochain appel hors tour
  (préféré pour ne pas casser l'UI) vs refus explicite ; consigner la décision.
- Préserver le comportement existant « reload settings arrête les serveurs
  possédés » au repos (pas de régression fonctionnelle).
