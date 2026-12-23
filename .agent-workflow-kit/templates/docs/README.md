# Documentation de {{PROJECT_NAME}}

Carte de `docs/` — ne pas dupliquer ici le contenu des documents.

## Pilotage et process

- [`PROCESS.md`](PROCESS.md) — méthode de travail complète (artefacts, cycle de
  vie, protocoles agent, gates, anti-patterns) — cadre générique.
- [`templates/PRD.md`](templates/PRD.md) et [`templates/TICKET.md`](templates/TICKET.md)
  — gabarits d'initiative (copiés dans chaque dossier `PRD-NNN-<slug>/`).
- [`etudes/README.md`](etudes/README.md) — mécanisme « étude » et template
  [`etudes/templates/ETUDE.md`](etudes/templates/ETUDE.md).
- [`prds/README.md`](prds/README.md) — initiatives produit / tech / docs.
- [`process/README.md`](process/README.md) — initiatives process (méthode,
  outillage, harness, skills, brain).

## Documentation du produit / projet

<!-- ADAPTER : lister les docs existantes du projet (installation, utilisation,
     API, architecture, référence…) avec un lien et une phrase de description.
     Ne pas déplacer les docs existantes : les référencer ici. -->
- [`../README.md`](../README.md) — présentation et démarrage rapide.
- <!-- ... -->

## Règles d'écriture

- Une doc de référence décrit l'existant (pas de journal) ; l'historique va
  dans `CHANGELOG.md`, les décisions dans les PRD/études, les connaissances
  durables dans `brain/`.
- Les chemins et commandes cités doivent être vérifiés avant commit.
- Langue : <!-- ADAPTER : ex. français pour les docs de pilotage, conserver la
  langue d'origine des docs produit existantes. -->
