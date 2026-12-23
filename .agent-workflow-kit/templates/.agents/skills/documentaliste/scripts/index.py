"""Régénère brain/INDEX.md depuis le frontmatter des notes du wiki.

Usage (depuis n'importe quel répertoire) :
    python3 .agents/skills/documentaliste/scripts/index.py [--check]

`--check` compare l'index généré à l'index existant et sort 1 en cas de
désynchronisation (mode lint). Dépendances : stdlib uniquement.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BRAIN = ROOT / "brain"
NOTES = BRAIN / "notes"
INDEX = BRAIN / "INDEX.md"

REQUIRED = ("type", "title", "summary", "tags", "created", "updated")

CATS: dict[str, str] = {
    "source": "Sources",
    "entity": "Entités",
    "concept": "Concepts",
    "synthesis": "Synthèses",
    "experience": "Expériences",
}


@dataclass
class Note:
    """Métadonnées d'une note du wiki."""

    path: Path
    type: str = ""
    title: str = ""
    summary: str = ""
    tags: list[str] = field(default_factory=list)
    created: str = ""
    updated: str = ""


def parse_frontmatter(text: str) -> dict[str, object]:
    """Extrait un frontmatter YAML simple (clés plates, tags/sources en ligne)."""
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    meta: dict[str, object] = {}
    for line in text[3:end].splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key, value = key.strip(), value.strip()
        if key in ("tags", "sources"):
            meta[key] = [t.strip().strip('"').strip("'")
                         for t in value.strip("[]").split(",") if t.strip()]
        else:
            meta[key] = value.strip('"').strip("'")
    return meta


def load_notes() -> list[Note]:
    """Charge toutes les notes du wiki avec leur frontmatter."""
    notes: list[Note] = []
    # rglob pour accepter des sous-dossiers optionnels dans notes/ (ex. thèmes).
    for path in sorted(NOTES.rglob("*.md")):
        meta = parse_frontmatter(path.read_text(encoding="utf-8"))
        note = Note(path=path)
        for key in REQUIRED:
            setattr(note, key, meta.get(key, ""))
        note.tags = list(meta.get("tags", []))  # type: ignore[arg-type]
        notes.append(note)
    return notes


def render_index(notes: list[Note]) -> str:
    """Produit le contenu markdown de l'index, groupé par type de page."""
    lines = [
        "# INDEX — second cerveau (brain/)",
        "",
        "> Catalogue généré par `.agents/skills/documentaliste/scripts/index.py` — ne pas éditer à la main.",
        (
            f"> Généré le {datetime.now().strftime('%Y-%m-%d %H:%M')} — "
            f"{len(notes)} note(s)."
        ),
        "",
    ]
    for type_, cat in CATS.items():
        group = [n for n in notes if n.type == type_]
        if not group:
            continue
        lines.append(f"## {cat}")
        lines.append("")
        for note in sorted(group, key=lambda n: n.title.lower()):
            rel = note.path.relative_to(BRAIN).as_posix()
            tags = f" — {' · '.join(note.tags)}" if note.tags else ""
            lines.append(f"- [{note.title}]({rel}) — {note.summary}{tags}")
        lines.append("")
    inconnus = [n for n in notes if n.type not in CATS]
    if inconnus:
        lines.append("## Non classés")
        lines.append("")
        for note in inconnus:
            rel = note.path.relative_to(BRAIN).as_posix()
            lines.append(f"- [{note.path.stem}]({rel}) — type inconnu : {note.type!r}")
        lines.append("")
    return "\n".join(lines)


def _sans_horodatage(content: str) -> str:
    """Retire la ligne « Généré le … » : elle diffère à chaque génération et ne
    doit pas déclencher un faux « désynchronisé » en mode `--check`."""
    return "\n".join(
        line for line in content.splitlines() if not line.startswith("> Généré le ")
    )


def main() -> int:
    """Point d'entrée : régénère ou vérifie l'index."""
    check = "--check" in sys.argv[1:]
    if not NOTES.is_dir():
        print(f"Dossier introuvable : {NOTES}", file=sys.stderr)
        return 1
    notes = load_notes()
    content = render_index(notes)
    if check:
        current = INDEX.read_text(encoding="utf-8") if INDEX.exists() else ""
        if _sans_horodatage(current) != _sans_horodatage(content):
            print("INDEX.md désynchronisé — relancer index.py")
            return 1
        print(f"INDEX.md à jour ({len(notes)} notes)")
        return 0
    INDEX.write_text(content, encoding="utf-8")
    print(f"INDEX.md régénéré : {len(notes)} note(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
