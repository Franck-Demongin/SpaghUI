#!/usr/bin/env python3
"""Gate STATUS.md (C-005) : fichier mince, état courant + prochaine action.

Contrôle mécanique exécuté par ``scripts/git-hooks/pre-commit`` lorsque
``STATUS.md`` est stagé (ou manuellement via ``.venv/bin/python scripts/check_status.py``).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

MAX_LINES = 150
REQUIRED_SECTIONS = ("## État courant", "## Prochaine action", "## Comment reprendre")
DATE_RE = re.compile(r"Dernière mise à jour\s*:\s*\d{4}-\d{2}-\d{2}")


def check_status(text: str) -> list[str]:
    errors: list[str] = []
    lines = text.splitlines()
    if len(lines) > MAX_LINES:
        errors.append(f"trop long : {len(lines)} lignes (plafond {MAX_LINES})")
    if not text.startswith("# STATUS"):
        errors.append("en-tête « # STATUS » manquant")
    if not DATE_RE.search(text):
        errors.append("ligne « Dernière mise à jour : AAAA-MM-JJ » manquante")
    headings = [line.strip() for line in lines if line.startswith("## ")]
    for heading in REQUIRED_SECTIONS:
        if heading not in headings:
            errors.append(f"section requise manquante : {heading}")
    extras = [h for h in headings if h not in REQUIRED_SECTIONS]
    for heading in extras:
        errors.append(f"section interdite (état courant + prochaine action seulement) : {heading}")
    if any(line.lstrip().startswith("|") for line in lines):
        errors.append("tableau markdown interdit dans STATUS.md (statuts PRD → docs/prds/README.md)")
    if re.search(r"^\s*\|\s*(?:PRD|ETUDE)-\d+", text, re.M):
        errors.append("lignes de tableau PRD/ETUDE interdites dans STATUS.md")
    # Prochaine action ne doit pas être vide (même « aucune » doit être écrit)
    try:
        start = lines.index("## Prochaine action") + 1
        end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
        body = [line for line in lines[start:end] if line.strip()]
        if not body:
            errors.append("section « Prochaine action » vide (écrire « Aucune » si rien n'est prévu)")
    except ValueError:
        pass
    return errors


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    path = Path(args[0]) if args else Path(__file__).resolve().parents[1] / "STATUS.md"
    if not path.is_file():
        print(f"check_status: introuvable : {path}", file=sys.stderr)
        return 1
    errors = check_status(path.read_text(encoding="utf-8"))
    if errors:
        print(f"check_status: {path.name} invalide :", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print(f"check_status: {path.name} OK ({len(path.read_text(encoding='utf-8').splitlines())} lignes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
