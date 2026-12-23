"""Recherche déterministe dans le second cerveau (mots-clés, score).

Usage (depuis n'importe quel répertoire) :
    python3 .agents/skills/documentaliste/scripts/search.py "requête"
        [--limit N] [--raw]

Score = somme des occurrences de chaque mot de la requête (insensible à la
casse, mot entier) dans titre + tags + corps. `--raw` inclut brain/raw/. Sans
dépendance externe : à changer (BM25/vectoriel) seulement si le grep montre ses
limites.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BRAIN = ROOT / "brain"
NOTES = BRAIN / "notes"
RAW = BRAIN / "raw"


def tokenize(query: str) -> list[str]:
    """Découpe la requête en mots significatifs (>= 2 caractères)."""
    return re.findall(
        r"[a-zA-Z0-9àâçéèêëîïôùûüÿœæ']+[-]?[a-zA-Z0-9àâçéèêëîïôùûüÿœæ']*", query.lower()
    )


def token_pattern(tok: str) -> re.Pattern[str]:
    """Mot entier : évite les faux positifs par sous-chaîne (« assets » ⊃ « sse »)."""
    return re.compile(r"(?<![a-z0-9])" + re.escape(tok) + r"(?![a-z0-9])")


def score_text(tokens: list[str], text: str) -> int:
    """Nombre total d'occurrences (mot entier) des tokens dans le texte."""
    return sum(len(token_pattern(tok).findall(text)) for tok in tokens)


def note_meta(path: Path) -> tuple[str, str]:
    """Extrait titre et tags d'une note (frontmatter simple)."""
    text = path.read_text(encoding="utf-8")
    title, tags = path.stem, ""
    if text.startswith("---"):
        end = text.find("\n---", 3)
        head = text[3:end] if end != -1 else ""
        for line in head.splitlines():
            key, _, value = line.partition(":")
            if key.strip() == "title":
                title = value.strip().strip('"').strip("'")
            elif key.strip() == "tags":
                tags = value
    return title, tags


def search(tokens: list[str], roots: list[Path]) -> list[tuple[int, Path, str, str]]:
    """Retourne (score, chemin, titre, ligne pertinente) triés par score."""
    results: list[tuple[int, Path, str, str]] = []
    for root in roots:
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            title, tags = note_meta(path)
            score = score_text(tokens, text.lower()) + 3 * score_text(
                tokens, (title + " " + tags).lower()
            )
            if score == 0:
                continue
            first = ""
            for line in text.splitlines():
                if any(token_pattern(tok).search(line.lower()) for tok in tokens):
                    first = line.strip()[:100]
                    break
            results.append((score, path, title, first))
    results.sort(key=lambda r: (-r[0], str(r[1])))
    return results


def main() -> int:
    """Point d'entrée : affiche les meilleures correspondances."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--raw", action="store_true", help="inclure brain/raw/")
    args = parser.parse_args()

    tokens = tokenize(args.query)
    if not tokens:
        print("Requête vide après tokenisation.")
        return 1
    roots = [NOTES] + ([RAW] if args.raw else [])
    results = search(tokens, roots)
    if not results:
        print(
            "Aucune correspondance — la base ne couvre pas ce sujet ; "
            "recherche externe puis ingestion (cf. brain/SCHEMA.md)."
        )
        return 0
    print(f"{len(results)} correspondance(s) pour {tokens} :\n")
    for score, path, title, first in results[: args.limit]:
        rel = path.relative_to(BRAIN).as_posix()
        print(f"[{score:>4}] {rel} — {title}")
        if first:
            print(f"       ↳ {first}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
