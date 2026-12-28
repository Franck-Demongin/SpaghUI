# Documentation de SpaghUI (fork local)

Carte de `docs/`. Les docs amont sont conservées telles quelles ; les docs de
pilotage du fork sont marquées comme telles.

## Pilotage et process (fork local — hors PR amont)

- [`PROCESS.md`](PROCESS.md) — méthode de travail complète (artefacts, cycle de
  vie, protocoles agent, gates, anti-patterns) — cadre générique.
- [`templates/PRD.md`](templates/PRD.md), [`templates/TICKET.md`](templates/TICKET.md) —
  gabarits copiés dans chaque dossier `PRD-NNN-<slug>/`.
- [`etudes/README.md`](etudes/README.md) + [`etudes/templates/ETUDE.md`](etudes/templates/ETUDE.md)
  — mécanisme « étude ».
- [`prds/README.md`](prds/README.md) — initiatives produit / tech / docs.
- [`process/README.md`](process/README.md) — initiatives process (méthode,
  outillage, skills, brain).
- [`../custom_packs/README.md`](../custom_packs/README.md) — custom nodes du
  fork (packs autonomes ; la doc d'un nœud vit dans son `README.md`).
  Référence UI : [`../custom_packs/nex/examples/icons.html`](../custom_packs/nex/examples/icons.html)
  — catalogue autonome des icônes SVG utilisées par l'UI cœur et le pack `nex`
  (aperçus, snippets copiables, style stroke/fill).
- `../brain/` — connaissance (notes, sources brutes, index, log) ;
  `../.agents/skills/` — skills `documentaliste`, `relecteur`, `upstream-pr`.
- `../.agent-workflow-kit/` — kit d'origine du cadre (à ne pas mettre dans une PR
  amont).

## Documentation amont (à jour avec le dépôt d'origine)

- [`../README.md`](../README.md) — présentation, installation, usage, nœuds.
- [`../INSTALLATION.md`](../INSTALLATION.md) — installation Windows/Linux.
- [`MODELS.md`](MODELS.md) — modèles locaux et dossiers.
- [`MCP.md`](MCP.md) — serveur MCP.
- [`UPDATES.md`](UPDATES.md) — mises à jour (⚠️ pointe le dépôt amont).
- [`PUBLISHING.md`](PUBLISHING.md) — synchronisation/publication des releases.
- `RELEASE_NOTES_*.md` — notes de version amont.

## Règles d'écriture

- Une doc de référence décrit l'existant (pas de journal) ; l'historique va dans
  `CHANGELOG.md`, les décisions dans les PRD/études, les connaissances durables
  dans `brain/`.
- Les docs de pilotage du fork sont en français ; les docs upstream-compatibles
  (destinées à une PR amont) suivent la langue et le style de l'auteur (anglais).
- Vérifier les chemins et commandes cités avant commit ; ne pas déplacer les docs
  amont existantes.
