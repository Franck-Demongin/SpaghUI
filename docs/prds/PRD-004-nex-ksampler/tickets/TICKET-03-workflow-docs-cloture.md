# TICKET-03 — Workflow local Krea 2, documentation et clôture

- PRD : PRD-004-nex-ksampler
- Statut : à faire
- Dépend de : T01, T02
- Dernière maj : 2026-12-26

> **Prérequis (C-003)** : PRD-004 validé et T01/T02 clos.

## Objectif (atomique)

Le workflow `workflow/Local/Krea2/Krea2 Turbo (local).json` utilise
`nex_ksampler` et la documentation du pack, du cerveau et du fork décrit le
nouveau node et le format FP8 scaled.

## Périmètre

- `workflow/Local/Krea2/Krea2 Turbo (local).json` : remplacer le node
  `ksampler` (id `708da659-…`) par `nex_ksampler` en conservant id, params,
  entrées/sorties ; retirer `cacheId` si présent.
- `custom_packs/nex/nex_ksampler/README.md` : contrat, fonctionnement du loader
  FP8 scaled (`.comfy_quant` synthétiques depuis `_quantization_metadata`),
  limites, tests.
- `custom_packs/nex/README.md` + `custom_packs/README.md` : ajouter
  `nex_ksampler` à l'index des nœuds.
- `brain/raw/2026-12-26-krea2-fp8-scaled-nex-ksampler.md` + note
  `brain/notes/krea2-fp8-scaled.md` (ou note dédiée) : format checkpoint Comfy
  FP8 scaled (`_quantization_metadata` sans `.comfy_quant`), cause du bruit,
  wrapper, limites (LoRA, conversion à la volée) ; liens depuis `nex-loader.md`
  / `fork-spaghui.md`.
- `CHANGELOG.md`, `STATUS.md`, `docs/prds/PRD-004-nex-ksampler/PRD.md` (§7,
  critères, tickets), `docs/prds/README.md` (état terminé).
- Validation IRL utilisateur consignée (image non bruitée, workflow Local).

Hors périmètre : modification cœur, PR amont, nouveau modèle, refonte UI.

## Plan d'attaque

- Étapes :
  1. Éditer le JSON du workflow local (remplacer `"type": "ksampler"` par
     `"type": "nex_ksampler"` pour le nœud ciblé) et vérifier JSON + index.
  2. Rédiger README node, mettre à jour index/README pack.
  3. Ingérer la connaissance dans le brain (raw + note + INDEX/LOG/lint).
  4. Mettre à jour CHANGELOG/STATUS/PRD/tickets ; checklist de clôture.
- Vérification prévue : JSON valide, `unittest` cœur, `custom_packs/tests`,
  `check_install.py --mode cuda --require-cuda`, lint brain, `git status`.

## Critères d'acceptation

- [ ] PRD-004 validé, T01/T02 clos.
- [ ] Workflow Local/Krea2 utilise `nex_ksampler` et reste valide JSON.
- [ ] README node + index packs + brain + CHANGELOG/STATUS/PRD à jour.
- [ ] Gate(s) au vert : `unittest`, `custom_packs/tests`, `check_install.py`,
      lint brain.
- [ ] Validation IRL utilisateur consignée.
- [ ] Commit atomique référencé `[PRD-004/TICKET-03]`.

## Notes / décisions

À remplir à l'exécution.
