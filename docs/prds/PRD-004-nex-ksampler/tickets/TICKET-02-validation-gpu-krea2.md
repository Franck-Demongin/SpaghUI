# TICKET-02 — Validation GPU bornée Krea 2 FP8 scaled

- PRD : PRD-004-nex-ksampler
- Statut : validé
- Dépend de : T01
- Dernière maj : 2026-12-26

> **Prérequis (C-003)** : PRD-004 validé et T01 clos ; charge GPU lourde
> annoncée et bornée (13,1 Go FP8 + texte 8 Go, 16 Go VRAM).

## Objectif (atomique)

Le workflow Krea 2 local échantillonne avec `nex_ksampler` et
`krea2_turbo_fp8_scaled.safetensors` en produisant une image cohérente (plus de
bruit), avec temps et VRAM mesurés.

## Périmètre

- Copie du pack dans `data/custom_nodes/nex/` (runtime ignoré) et serveur de
  test borné (port dédié, config `data/server.json` restaurée) ou onglet MCP
  comme PRD-003.
- Adaptation temporaire/nécessaire du workflow Local/Krea2 pour utiliser
  `nex_ksampler` (8 steps, CFG 1, euler/simple, prompt paysage par défaut).
- Relevé : durée totale, durée sampler/chargement, VRAM libre/allocated,
  absence d'OOM ; vérification visuelle de l'image (non bruitée).
- Ajustement mémoire si OOM (workspace DynamicVRAM, `memory_mode`, bornage
  taille image) ; documenter la solution retenue.
- Smoke serveur : `[Custom Nodes] nex ... [OK]`, `nex_ksampler` visible dans
  `/api/nodes`/`/api/mcp/nodes`.

Hors périmètre : benchmark long, réglage qualité/steps, LoRA FP8, modification
du cœur, téléchargement de modèle.

## Plan d'attaque

- Contexte / faits observés : `ScaledLinear.forward` convertit FP8→BF16 à
  chaque projection (temporaire par matrice ~72 Mio pour 6144×6144) ;
  `krea2_int8` désactivé (pas de ConvRot) ; `DynamicVRAM` gère les buffers ;
  `int8_workspace` ne réserve pas ce temporaire.
- Étapes :
  1. Copier le pack, lancer un serveur de test borné, vérifier le catalogue.
  2. Ouvrir/éditer le workflow local avec `nex_ksampler` et lancer ciblé
     `Preview Image` (8 steps) ; surveiller la progression et les logs.
  3. Si OOM : essayer les leviers dans l'ordre — marge workspace, réduire la
     résolution (ex. 1024×1024), examiner `memory_mode` ; ne pas modifier le
     cœur.
  4. Récupérer la preview, vérifier visuellement, nettoyer (serveur de test
     arrêté, `data/server.json` restauré).
- Vérification prévue : image PNG non bruitée (comparaison visuelle),
  journal du run `completed` sans erreur, relevés consignés dans le ticket.

## Critères d'acceptation

- [x] PRD-004 validé et T01 clos avant exécution.
- [x] Pack chargé (`nex ... [OK]`) et `nex_ksampler` visible côté serveur.
- [x] Run Krea 2 FP8 scaled `completed`, image cohérente, temps/VRAM relevés.
- [x] Ajustement mémoire documenté (ou « aucun nécessaire »).
- [x] Runtime/config utilisateur restaurés (`data/server.json` 8189).
- [x] Traces mises à jour : `STATUS.md`, PRD, ticket.
- [x] Commit atomique référencé `[PRD-004/TICKET-02]`.

## Notes / décisions

- Runtime : `custom_packs/nex/` copié dans `data/custom_nodes/nex/` ; serveur de
  test 8190 (`data/server.json` sauvegardé puis restauré sur 8189, serveur de
  test arrêté).
- Chargement : `[Custom Nodes] nex ... [OK] (0.00s, 2 node(s))` ; `/api/nodes`
  372 types ; `nex_ksampler` présent avec les champs attendus.
- Run GPU borné (`/api/runs`, workflow `Local/Krea2/Krea2 Turbo (local).json`
  modifié `nex_ksampler`, cible `Preview Image`, 1216×1664, 8 steps, CFG 1,
  euler/simple) : **`completed` en 45,11 s** (nexKSampler 39,89 s ;
  DiT 37,54 s dont prepare 2,32 s ; VAE decode 1,01 s). Dynamic VRAM :
  transformer 5079 / 12534 MiB résident, 32 layers, transferts fixes
  (reused=144, skips=0), free 9581 MiB après ; aucun OOM, aucun ajustement
  mémoire nécessaire.
- Image : paysage montagne/lac/lever de soleil cohérent, plus de bruit
  (`/tmp/nex-krea-result.png`). Note : le prompt par défaut « Landscape
  photograph… » donne une scène naturelle avec feuillage au premier plan.

