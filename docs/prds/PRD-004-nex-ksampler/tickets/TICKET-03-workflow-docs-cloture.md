# TICKET-03 — Workflow local Krea 2, documentation et clôture

- PRD : PRD-004-nex-ksampler
- Statut : validé
- Dépend de : T01, T02
- Dernière maj : 2026-12-27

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

- [x] PRD-004 validé, T01/T02 clos.
- [x] Workflow Local/Krea2 utilise `nex_ksampler` et reste valide JSON.
- [x] README node + index packs + brain + CHANGELOG/STATUS/PRD à jour.
- [x] Gate(s) au vert : `unittest`, `custom_packs/tests`, `check_install.py`,
      lint brain.
- [x] Validation IRL utilisateur consignée (2026-12-27 : tests fonctionnels et gains de performance probants).
- [x] Commit atomique référencé `[PRD-004/TICKET-03]`.

## Notes / décisions

- Workflow `workflow/Local/Krea2/Krea2 Turbo (local).json` : nœud
  `708da659…` passé de `ksampler` à `nex_ksampler`, `cacheId` retiré, JSON
  valide (commit T02 car nécessaire à la validation GPU).
- Docs : `custom_packs/nex/nex_ksampler/README.md`, index
  `custom_packs/nex/README.md` + `custom_packs/README.md`, brain
  `raw/2026-12-26-krea2-fp8-scaled-nex-ksampler.md` +
  `notes/krea2-fp8-scaled.md` (liens croisés, 10 notes, lint 0 erreur),
  `CHANGELOG.md`, `STATUS.md`, PRD/ticket.
- Validation IRL utilisateur le 2026-12-27 : workflow `Local/Krea2` exécuté
  avec `nex_ksampler`, image non bruitée et tests fonctionnels validés ; gains
  de performance confirmés (optimisation PRD-006 : 1216×1664 22,03 s vs
  45,11 s, PSNR 32,58 dB). Clôture T03/PRD-004 actée.

