---
type: entity
title: SpaghUI-Registry — registre communautaire des packs de nœuds
summary: SpaghUI-Registry : catalogue JSON, soumission par issue, releases GitHub et règles d'installation du Manager.
tags: [registry, custom-nodes, distribution, github, manager, fork]
created: 2026-12-28
updated: 2026-12-28
sources: [raw/2026-12-28-spagh-ui-registry.md]
---

# SpaghUI-Registry — registre communautaire des packs de nœuds

Registre public indépendant du cœur SpaghUI, tenu par `tritant` (contributeur
actif de SpaghUI) : [`tritant/SpaghUI-Registry`](https://github.com/tritant/SpaghUI-Registry),
MIT. Il référence des packs de custom nodes natifs ; le code, les releases, la
licence et le support restent dans le dépôt GitHub de chaque auteur. Voir la
source brute [2026-12-28-spagh-ui-registry.md](../raw/2026-12-28-spagh-ui-registry.md).

## Fonctionnement

- Catalogue généré sur la branche `catalog` :
  `raw.githubusercontent.com/tritant/SpaghUI-Registry/catalog/registry.json` et
  `.../releases.json` (lus par `spaghui_app/registry_browser.py`).
- Manifeste source par auteur : `packs/<github-login>/<pack-id>.json` ; schéma
  v1 : `id`, `name`, `author`, `description`, `repository`, `category`
  (`Image|Video|Audio|Text|3D|Models|Utilities|Other`), `license`,
  `min_spaghui_version` (`X.Y.Z`), `nodes` (`[{id, name}]`).
- Soumission via formulaire d'issue GitHub (`submit.yml`) : identité GitHub de
  l'auteur, dépôt public propriétaire, dernière release stable, métadonnées et
  doublons vérifiés par automatisation → PR → revue mainteneur → merge →
  régénération du catalogue. Changement de release = simple nouvelle release
  stable dans le dépôt du pack (pas de nouvelle soumission).
- Le registre ne télécharge/exécute pas le code à la validation et ne certifie
  pas la sécurité : les packs tournent sans sandbox avec les droits de SpaghUI.

## Installation côté SpaghUI 0.1.8

- Manager : release GitHub **stable** obligatoire, ZIP source du commit SHA,
  **`__init__.py` à la racine du dépôt du pack**, id du pack = dossier dans
  `data/custom_nodes/`, `NODES` alignés sur `nodes[].id`, `WEB_MODULES`/`ROUTES`
  supportés, `requirements.txt` optionnel (nouvelles distributions seulement),
  provenance `.spaghui-install.json`, vérification `min_spaghui_version` et
  collisions d'ID de nœuds.
- Le dépôt de l'application SpaghUI n'est pas un pack installable (pas de
  `__init__.py` à la racine) : il faut un dépôt public dédié au pack (ou un
  dépôt dont la racine est le pack).

## Cas de notre pack `nex`

- Source `custom_packs/nex/` dans le fork `Franck-Demongin/SpaghUI` : `NODES`
  (`nex_agent`, `nex_loader`, `nex_ksampler`), `WEB_MODULES`, `ROUTES`, `web/`,
  READMEs, licence AI Studio embarquée, mais pas de dépôt autonome ni `LICENSE`
  racine propre.
- Pas de dépendance pip au-delà du cœur ; APIs cœur utilisées jusqu'à 0.1.8
  (`getGraphSnapshot`, `getParams`/`setParams`, `getEditorState`, `iconButton`,
  `openImageMenu`, `openMaskPro`) et internes `diffusion` pour `nex_ksampler`
  → `min_spaghui_version = "0.1.8"` par prudence ; risque de casse si les
  internes cœur changent.
- Voir l'étude de diffusion ETUDE-003 (`docs/etudes/ETUDE-003-custom-nodes-distribution/`).

## Limites

- README registre encore marqué « Manager installation and updates are still in
  development » alors que SpaghUI 0.1.8 code déjà l'installation.
- Peu de packs publiés au 2026-12-28 (4) ; le processus de revue et les règles
  fines des workflows d'automatisation n'ont pas été inspectés au-delà de
  `CONTRIBUTING.md` et du schéma.
