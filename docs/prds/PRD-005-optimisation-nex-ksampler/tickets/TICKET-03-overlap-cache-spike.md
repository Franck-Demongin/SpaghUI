# TICKET-03 — Spike recouvrement prefetch ou cache bf16 résident

- PRD : PRD-005-optimisation-nex-ksampler
- Statut : à faire
- Dépend de : T02
- Dernière maj : 2026-12-26

> **Prérequis (C-003)** : PRD-005 validé et T02 clos ; runs GPU bornés.

## Objectif (atomique)

Évaluer par une expérimentation bornée si le recouvrement de la déquantification
avec le prefetch des blocs ou un cache bf16 des blocs résidents apporte un gain
supplémentaire mesurable, et le cas échéant le conserver proprement.

## Périmètre

- Deux options à évaluer dans `custom_packs/nex/nex_ksampler/` uniquement :
  1. **Overlap** : déquantifier fp8 → bf16 sur le flux de transfert/prefetch
     (slots bf16 au lieu de fp8, hooks DynamicVRAM compatibles), pour que le
     compute n'attende plus la conversion ;
  2. **Cache résident** : mémoriser la version bf16 des blocs actuellement
     résidents en GPU (budget VRAM explicite, invalidation à l'offload),
     utile aussi au CFG > 1.
- Mesure du gain vs état T02 (même protocole baseline), VRAM pic, stabilité
  sur ≥ 2 runs consécutifs (pas de fuite/OOM).
- Décision : conserver le levier si gain ≥ seuil §5 et stabilité OK ; sinon
  retirer le code et documenter le résultat négatif (aucun code mort).

Hors périmètre : modification du cœur (`krea2_runtime`, `dynamic_vram`,
`krea2_int8`), benchmark long, autres modèles.

## Plan d'attaque

- Faits : `krea2_runtime._prefetch`/`krea2_int8` sont liés aux `ConvRotLinear`
  (`precision() → None` pour FP8) ; le prefetch générique copie les blocs fp8
  (`reused=144`) ; 9,5 Go libres après offload sur 16 Go.
- Étapes :
  1. Choisir l'option la plus prometteuse selon T01/T02 (overlap si la
     conversion pèse sur le chemin critique, cache si la VRAM libre le permet).
  2. Prototyper de façon isolée dans le module custom, avec garde/flag de
     configuration pour A/B ; vérifier compatibilité `DynamicVRAM` (`Unit`
     buffers, hooks, offload).
  3. Mesurer A/B borné, comparer à T02, contrôler l'image et la VRAM.
  4. Garder + nettoyer, ou retirer + consigner le négatif.
- Vérification prévue : bench chiffré, tests pack/cœur, lint, absence de
  régression.

## Critères d'acceptation

- [ ] PRD-005 validé et T02 clos.
- [ ] Option évaluée avec mesures chiffrées A/B et relevé VRAM.
- [ ] Décision tracée (gardé avec seuil atteint, ou retiré sans code mort).
- [ ] Tests/gates au vert ; aucune fuite/OOM sur runs consécutifs.
- [ ] Traces mises à jour : `STATUS.md`, PRD, ticket.
- [ ] Commit atomique référencé `[PRD-005/TICKET-03]`.

## Notes / décisions

À remplir à l'exécution.
