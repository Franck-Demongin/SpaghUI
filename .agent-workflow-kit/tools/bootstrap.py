#!/usr/bin/env python3
"""Installe le cadre de travail (templates du kit) dans un projet cible.

Déterministe, sans dépendance externe. Ne remplace jamais un fichier existant
sans `--force`. Copie `templates/` en miroir dans la cible, remplace
`{{PROJECT_NAME}}` et `{{DATE}}`, copie `PROCESS.md` dans `docs/PROCESS.md`,
crée les dossiers de base, régénère `brain/INDEX.md` et peut installer le hook
git (`--install-hook`).

Usage :
    python3 tools/bootstrap.py --target /chemin/projet --name "MonProjet" \
        --date 2026-01-31 [--dry-run] [--force] [--no-index] [--install-hook]
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = KIT_ROOT / "templates"
PROCESS = KIT_ROOT / "PROCESS.md"
EMPTY_DIRS = ("brain/raw", "brain/notes", "docs/prds", "docs/process", "docs/etudes")
EXECUTABLE = {"scripts/git-hooks/pre-commit"}


def render(text: str, name: str, day: str) -> str:
    """Remplace les marqueurs du kit (jamais les contenus existants)."""
    return text.replace("{{PROJECT_NAME}}", name).replace("{{DATE}}", day)


def install(target: Path, name: str, day: str, *, force: bool, dry_run: bool,
            no_index: bool, install_hook: bool) -> int:
    created: list[str] = []
    overwritten: list[str] = []
    skipped: list[str] = []

    actions: list[tuple[str, Path, str | None]] = []
    for src in sorted(TEMPLATES.rglob("*")):
        if src.is_dir():
            continue
        rel = src.relative_to(TEMPLATES)
        content = render(src.read_text(encoding="utf-8"), name, day)
        actions.append(("template", target / rel, content))
    actions.append(("process", target / "docs" / "PROCESS.md",
                    render(PROCESS.read_text(encoding="utf-8"), name, day)))

    for kind, dest, content in actions:
        rel = dest.relative_to(target).as_posix()
        exists = dest.exists()
        if exists and not force:
            skipped.append(rel)
            continue
        if dry_run:
            print(("[écraserait]" if exists else "[créerait] ") + rel)
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content or "", encoding="utf-8")
        src_rel = rel
        if kind == "template" and src_rel in EXECUTABLE:
            dest.chmod(dest.stat().st_mode | 0o111)
        (overwritten if exists else created).append(rel)

    for rel in EMPTY_DIRS:
        directory = target / rel
        if dry_run:
            if not directory.is_dir():
                print(f"[créerait dossier] {rel}/")
            continue
        directory.mkdir(parents=True, exist_ok=True)
        keep = directory / ".gitkeep"
        if not any(directory.iterdir()):
            keep.write_text("", encoding="utf-8")

    if not dry_run and not no_index:
        index_script = target / ".agents/skills/documentaliste/scripts/index.py"
        if index_script.is_file():
            result = subprocess.run([sys.executable, str(index_script)],
                                    capture_output=True, text=True)
            if result.returncode != 0:
                print("Avertissement : échec de la régénération de brain/INDEX.md :",
                      result.stderr.strip(), file=sys.stderr)

    if install_hook and not dry_run:
        if not (target / ".git").exists():
            print("Avertissement : pas de dépôt git dans la cible — hook non installé.",
                  file=sys.stderr)
        else:
            result = subprocess.run(
                ["git", "-C", str(target), "config", "core.hooksPath", "scripts/git-hooks"],
                capture_output=True, text=True)
            if result.returncode == 0:
                print("Hook git installé : core.hooksPath = scripts/git-hooks")
            else:
                print("Avertissement : impossible d'installer le hook :",
                      result.stderr.strip(), file=sys.stderr)

    if dry_run:
        print("Simulation terminée (aucune écriture).")
        return 0

    print(f"Installation dans {target}")
    print(f"  créés     : {len(created)}")
    print(f"  écrasés   : {len(overwritten)}")
    print(f"  ignorés   : {len(skipped)} (existants, utiliser --force pour écraser)")
    for rel in skipped:
        print(f"    - {rel}")
    print("Prochaines étapes :")
    print('  1. grep -rn "ADAPTER\\|{{" AGENTS.md CONVENTIONS.md GLOSSARY.md STATUS.md docs/')
    print("  2. Adapter AGENTS.md, CONVENTIONS.md, GLOSSARY.md, STATUS.md, BACKLOG.md")
    print("  3. Ingérer les premières notes dans brain/ puis lancer :")
    print("     python3 .agents/skills/documentaliste/scripts/lint.py")
    print("  4. Vérifier la reprise à froid (prompts/reprise.md du kit)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default=".", help="dossier du projet cible (défaut : .)")
    parser.add_argument("--name", default="Projet", help="nom du projet ({{PROJECT_NAME}})")
    parser.add_argument("--date", default=date.today().isoformat(),
                        help="date AAAA-MM-JJ ({{DATE}}, défaut : aujourd'hui)")
    parser.add_argument("--dry-run", action="store_true", help="afficher sans écrire")
    parser.add_argument("--force", action="store_true", help="écraser les fichiers existants")
    parser.add_argument("--no-index", action="store_true", help="ne pas régénérer brain/INDEX.md")
    parser.add_argument("--install-hook", action="store_true",
                        help="configurer git core.hooksPath scripts/git-hooks")
    args = parser.parse_args()

    if not TEMPLATES.is_dir() or not PROCESS.is_file():
        print("Kit incomplet : templates/ ou PROCESS.md manquant.", file=sys.stderr)
        return 1
    target = Path(args.target).expanduser().resolve()
    if not target.is_dir():
        print(f"Cible introuvable ou non répertoire : {target}", file=sys.stderr)
        return 1
    if not args.name.strip():
        print("--name ne peut pas être vide.", file=sys.stderr)
        return 1
    return install(target, args.name.strip(), args.date, force=args.force,
                   dry_run=args.dry_run, no_index=args.no_index,
                   install_hook=args.install_hook)


if __name__ == "__main__":
    raise SystemExit(main())
