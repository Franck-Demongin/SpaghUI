# TICKET-02 — Déquantification FP8 rapide dans `nex_ksampler`

- PRD : PRD-005-optimisation-nex-ksampler
- Statut : à faire
- Dépend de : T01
- Dernière maj : 2026-12-26

> **Prérequis (C-003)** : PRD-005 validé et T01 clos.

## Objectif (atomique)

Le loader FP8 de `nex_ksampler` utilise un module linéaire optimisé (variante
gagnante de T01) à la place de `ScaledLinear` brut, avec fallback exact pour
les cas non scalaires et un gain mesuré sur le workflow Krea 2.

## Périmètre

- `custom_packs/nex/nex_ksampler/` : module linéaire FP8 custom ou wrapper
  (scale scalaire appliqué sans passe poids supplémentaire, ex.
  `comfy_kitchen.dequantize_per_tensor_fp8`, buffer de travail réutilisable,
  biais pré-casté) branché via `linear_loader` du loader custom
  (`krea2_fp8.py`), sans modifier le cœur.
- Fallback : scales non scalaires / formats autres / checkpoints `.comfy_quant`
  natifs et autres familles → comportement cœur inchangé.
- Buffer/workspace : vérifier la compatibilité `DynamicVRAM` (buffers du module
  déplacés/offloadés, pas de tenseur GPU résident hors budget, pas de fuite
  entre runs).
- Tests unitaires sans GPU (sélection variante, scale scalaire vs par-ligne,
  fallback, restauration du patch) + bench borné avant/après (1024² et
  1216×1664, seed 42, ≥ 3 runs).
- Consignation des gains et de la variante retenue.

Hors périmètre : spike overlap/cache (T03), modification cœur, matmul FP8 natif.

## Plan d'attaque

- Entrées : résultats T01 (part réelle conversion vs GEMM, vainqueur
  micro-benchmark).
- Étapes :
  1. Implémenter le module/loader optimisé selon T01, en gardant le même
     contrat que `ScaledLinear` (attributs/buffers compatibles DynamicVRAM :
     `weight`, `scale`, `bias` en buffers) et une conversion numérique
     équivalente (vérifier max abs diff sur petit tenseur).
  2. Ajouter les tests sans GPU de la logique de sélection/fallback.
  3. Copier dans le runtime de test, lancer le workflow borné avant/après,
     comparer les temps médians et l'image (seed fixe) ; vérifier VRAM/absence
     d'OOM.
  4. Garder la variante si le seuil §5 du PRD est atteint, sinon documenter
     l'échec et retirer le code mort.
- Vérification prévue : tests pack/cœur au vert, bench chiffré, image
  identique/équivalente, logs DynamicVRAM stables.

## Critères d'acceptation

- [ ] PRD-005 validé et T01 clos.
- [ ] Module optimisé branché sans modification du cœur, fallback testé.
- [ ] Tests sans GPU au vert ; `unittest` cœur + lint brain au vert.
- [ ] Gain mesuré ≥ seuil retenu (sinon résultat négatif documenté et code retiré).
- [ ] Aucune régression VRAM/OOM/fuite ; qualité visuelle contrôlée.
- [ ] Traces mises à jour : `STATUS.md`, PRD, ticket.
- [ ] Commit atomique référencé `[PRD-005/TICKET-02]`.

## Notes / décisions

À remplir à l'exécution.
