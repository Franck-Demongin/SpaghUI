"""Contrôle de santé du second cerveau (brain/).

Usage (depuis n'importe quel répertoire) :
    python3 .agents/skills/documentaliste/scripts/lint.py [--stale-days N]

Vérifie le mécaniquement vérifiable (frontmatter, liens cassés, orphelins,
index, log, notes périmées, noms, summaries, tags, sources) ; les contradictions
et pages manquantes relèvent du jugement de l'agent (cf. SKILL.md, workflow
lint). Code de sortie 1 si des erreurs sont trouvées.
"""

from __future__ import annotations

import argparse
import re
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BRAIN = ROOT / "brain"
NOTES = BRAIN / "notes"
INDEX = BRAIN / "INDEX.md"
LOG = BRAIN / "LOG.md"

REQUIRED = ("type", "title", "summary", "tags", "created", "updated")
VALID_TYPES = ("source", "entity", "concept", "synthesis", "experience")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LOG_ENTRY_RE = re.compile(
    r"^## \[(\d{4}-\d{2}-\d{2})\] (ingest|query|lint|revise|init) \| .+$"
)
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)#]+\.md)\)")
TAG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
KEBAB_FILE_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*\.md$")
SUMMARY_MAX = 120


def frontmatter(text: str) -> dict[str, str]:
    """Extrait un frontmatter YAML simple (clés plates)."""
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    meta: dict[str, str] = {}
    for line in text[3:end].splitlines():
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()
    return meta


def parse_list(value: str) -> list[str]:
    """Parse une valeur YAML en liste plate (« [a, b] » ou « a, b »)."""
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1]
    return [
        item.strip().strip('"').strip("'") for item in value.split(",") if item.strip()
    ]


def main() -> int:
    """Point d'entrée : exécute les contrôles et rend un rapport."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stale-days", type=int, default=90)
    args = parser.parse_args()

    errors: list[str] = []
    warns: list[str] = []
    if not NOTES.is_dir():
        print(f"Lint brain/ : dossier notes introuvable ({NOTES})")
        return 1
    notes = sorted(NOTES.rglob("*.md"))
    texts = {p: p.read_text(encoding="utf-8") for p in notes}

    # 1. Frontmatter complet et valide.
    metas: dict[Path, dict[str, str]] = {}
    for path, text in texts.items():
        meta = frontmatter(text)
        metas[path] = meta
        for key in REQUIRED:
            if not meta.get(key):
                errors.append(f"{path.name} : champ frontmatter manquant « {key} »")
        if meta.get("type") and meta["type"] not in VALID_TYPES:
            errors.append(f"{path.name} : type invalide « {meta['type']} »")
        for key in ("created", "updated"):
            if meta.get(key) and not DATE_RE.match(meta[key]):
                errors.append(f"{path.name} : date « {key} » invalide « {meta[key]} »")

    # 2. Liens relatifs cassés + 3. liens entrants (orphelins).
    notes_resolved = {p.resolve(): p for p in notes}
    incoming: dict[Path, int] = {p: 0 for p in notes}
    for path, text in texts.items():
        for target in LINK_RE.findall(text):
            resolved = (path.parent / target).resolve()
            if resolved in notes_resolved:
                incoming[notes_resolved[resolved]] += 1
            elif (
                target.startswith(("notes/", "../notes/", "../../notes/"))
                or resolved.parent == NOTES.resolve()
                or NOTES.resolve() in resolved.parents
            ):
                errors.append(f"{path.name} : lien cassé vers {target}")
    for path, count in incoming.items():
        if count == 0:
            warns.append(f"{path.name} : page orpheline (aucun lien entrant)")

    # 4. Index : chaque note référencée, aucune cible fantôme.
    index_text = INDEX.read_text(encoding="utf-8") if INDEX.exists() else ""
    index_targets = {(INDEX.parent / t).resolve() for t in LINK_RE.findall(index_text)}
    for path in notes:
        if path.resolve() not in index_targets:
            errors.append(f"{path.name} : absente de INDEX.md (relancer index.py)")
    for target in index_targets:
        if not target.exists():
            errors.append(
                f"INDEX.md : référence vers un fichier inexistant {target.name}"
            )

    # 5. Log parsable.
    if LOG.exists():
        for lineno, line in enumerate(LOG.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("## ") and not LOG_ENTRY_RE.match(line):
                errors.append(f"LOG.md:{lineno} : entrée non parsable « {line[:60]} »")

    # 6. Notes périmées.
    cutoff = date.today() - timedelta(days=args.stale_days)
    for path, meta in metas.items():
        updated = meta.get("updated", "")
        if DATE_RE.match(updated) and date.fromisoformat(updated) < cutoff:
            warns.append(f"{path.name} : périmée (dernière mise à jour {updated})")

    # 7. Règles mécaniques du SCHEMA.
    seen_summaries: dict[str, Path] = {}
    for path, meta in metas.items():
        if not KEBAB_FILE_RE.match(path.name):
            errors.append(f"{path.name} : nom de fichier non kebab-case")
        summary = meta.get("summary", "").strip().strip('"').strip("'")
        if summary and len(summary) > SUMMARY_MAX:
            errors.append(
                f"{path.name} : summary de {len(summary)} caractères (> {SUMMARY_MAX})"
            )
        if summary:
            if summary in seen_summaries:
                autre = seen_summaries[summary].name
                errors.append(f"{path.name} : summary dupliqué avec {autre}")
            else:
                seen_summaries[summary] = path
        tags = parse_list(meta.get("tags", ""))
        if not tags:
            errors.append(f"{path.name} : liste de tags vide")
        for tag in tags:
            if not TAG_RE.match(tag):
                errors.append(f"{path.name} : tag non conforme « {tag} »")
        for source in parse_list(meta.get("sources", "")):
            if not (BRAIN / source).exists():
                errors.append(f"{path.name} : source introuvable « {source} »")

    print(
        f"Lint brain/ : {len(notes)} note(s), {len(errors)} erreur(s), {len(warns)} avertissement(s)"
    )
    for item in errors:
        print(f"  ERREUR  {item}")
    for item in warns:
        print(f"  WARN    {item}")
    if not errors and not warns:
        print("  base saine ✓")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
