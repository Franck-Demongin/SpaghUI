# LOG — second cerveau (brain/)

Journal chronologique append-only. Format : `## [AAAA-MM-JJ] <op> | <titre>`,
op ∈ {ingest, query, lint, revise, init}.

## [{{DATE}}] init | Création de la base

Base créée : structure `raw/` + `notes/`, `SCHEMA.md`, `INDEX.md` et `LOG.md`.
Skills `documentaliste` (scripts + références) et `relecteur` posés dans
`.agents/skills/`. Hook pré-commit pour le lint brain dans `scripts/git-hooks/`.
