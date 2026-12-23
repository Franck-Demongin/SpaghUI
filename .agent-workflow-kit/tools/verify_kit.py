#!/usr/bin/env python3
"""Auto-test du kit : bootstrap + outils brain + gate pré-commit.

Usage : python3 tools/verify_kit.py
Crée des dépôts temporaires, installe le cadre, vérifie que l'index, le lint,
la recherche et le hook se comportent comme attendu. Stdlib uniquement.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = KIT_ROOT / "tools" / "bootstrap.py"
FORBIDDEN = ("PolyStrata", "SpaghUI", "orion4d")

EXPECTED = (
    "AGENTS.md", "CONVENTIONS.md", "GLOSSARY.md", "STATUS.md", "BACKLOG.md",
    "CHANGELOG.md", "brain/SCHEMA.md", "brain/INDEX.md", "brain/LOG.md",
    "docs/PROCESS.md", "docs/README.md", "docs/templates/PRD.md",
    "docs/templates/TICKET.md", "docs/etudes/templates/ETUDE.md",
    "docs/etudes/README.md", "docs/prds/README.md", "docs/process/README.md",
    ".agents/skills/documentaliste/SKILL.md",
    ".agents/skills/documentaliste/references/gabarits.md",
    ".agents/skills/documentaliste/scripts/index.py",
    ".agents/skills/documentaliste/scripts/search.py",
    ".agents/skills/documentaliste/scripts/lint.py",
    ".agents/skills/relecteur/SKILL.md",
    "scripts/git-hooks/pre-commit",
)

GOOD_NOTE = """---
type: concept
title: Alpha beta
summary: Note de test sur alpha beta pour la recherche.
tags: [test, alpha]
created: 2026-01-31
updated: 2026-01-31
sources: [raw/2026-01-31-source-test.md]
---

# Alpha beta

Concept de test avec un lien vers [l'autre note](autre-note.md).
"""

OTHER_NOTE = """---
type: experience
title: Autre note
summary: Seconde note de test reliée à la première.
tags: [test]
created: 2026-01-31
updated: 2026-01-31
sources: []
---

# Autre note

Retour vers [alpha beta](alpha-beta.md).
"""


def run(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, *args], cwd=cwd,
                          capture_output=True, text=True)


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def test_bootstrap_and_tools(tmp: Path) -> None:
    target = tmp / "projet"
    target.mkdir()
    result = run([str(BOOTSTRAP), "--target", str(target), "--name", "Demo",
                  "--date", "2026-01-31"], cwd=KIT_ROOT)
    check(result.returncode == 0, f"bootstrap échoué : {result.stderr}")
    for rel in EXPECTED:
        check((target / rel).is_file(), f"fichier manquant après bootstrap : {rel}")
    for path in target.rglob("*"):
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="replace")
            check("{{" not in text, f"marqueur non remplacé dans {path.relative_to(target)}")
            for word in FORBIDDEN:
                check(word not in text, f"référence projet interdite ({word}) dans {path.relative_to(target)}")
    check("Demo" in (target / "AGENTS.md").read_text(encoding="utf-8"),
          "nom du projet non substitué")
    check("2026-01-31" in (target / "STATUS.md").read_text(encoding="utf-8"),
          "date non substituée")

    index = target / ".agents/skills/documentaliste/scripts/index.py"
    lint = target / ".agents/skills/documentaliste/scripts/lint.py"
    search = target / ".agents/skills/documentaliste/scripts/search.py"
    for script, extra in ((index, ["--check"]), (lint, [])):
        r = run([str(script), *extra], cwd=tmp)  # hors racine : doit fonctionner
        check(r.returncode == 0, f"{script.name} a échoué : {r.stdout} {r.stderr}")

    raw = target / "brain/raw/2026-01-31-source-test.md"
    raw.write_text("# Source de test\n\nContenu de test alpha.\n", encoding="utf-8")
    (target / "brain/notes/alpha-beta.md").write_text(GOOD_NOTE, encoding="utf-8")
    (target / "brain/notes/autre-note.md").write_text(OTHER_NOTE, encoding="utf-8")
    r = run([str(index)], cwd=tmp)
    check(r.returncode == 0, f"index.py échoué : {r.stderr}")
    r = run([str(index), "--check"], cwd=tmp)
    check(r.returncode == 0, f"index --check désynchronisé : {r.stdout}")
    r = run([str(lint)], cwd=tmp)
    check(r.returncode == 0, f"lint.py devrait passer : {r.stdout}")
    r = run([str(search), "alpha", "--limit", "5"], cwd=tmp)
    check(r.returncode == 0 and "alpha-beta.md" in r.stdout,
          f"search.py n'a pas trouvé la note : {r.stdout}")

    # Le lint doit échouer sur une note invalide.
    bad = target / "brain/notes/Bad Note.md"
    bad.write_text("# pas de frontmatter\n", encoding="utf-8")
    r = run([str(lint)], cwd=tmp)
    check(r.returncode == 1, f"lint.py aurait dû échouer : {r.stdout}")
    bad.unlink()

    # Un summary trop long doit échouer aussi.
    long_note = target / "brain/notes/trop-long.md"
    long_note.write_text(GOOD_NOTE.replace(
        "summary: Note de test sur alpha beta pour la recherche.",
        "summary: " + "x" * 130), encoding="utf-8")
    r = run([str(lint)], cwd=tmp)
    check(r.returncode == 1, "lint.py aurait dû refuser un summary > 120")
    long_note.unlink()
    run([str(index)], cwd=tmp)

    # Ne jamais écraser un fichier existant sans --force.
    existing = target / "AGENTS.md"
    existing.write_text("CONTENU EXISTANT\n", encoding="utf-8")
    r = run([str(BOOTSTRAP), "--target", str(target), "--name", "Demo",
             "--date", "2026-01-31"], cwd=KIT_ROOT)
    check(r.returncode == 0, f"bootstrap idempotent échoué : {r.stderr}")
    check(existing.read_text(encoding="utf-8") == "CONTENU EXISTANT\n",
          "bootstrap a écrasé un fichier existant sans --force")
    r = run([str(BOOTSTRAP), "--target", str(target), "--name", "Demo",
             "--date", "2026-01-31", "--force"], cwd=KIT_ROOT)
    check(r.returncode == 0 and "Demo" in existing.read_text(encoding="utf-8"),
          "bootstrap --force n'a pas remplacé le fichier")

    # Simulation : aucune écriture.
    empty = tmp / "vide"
    empty.mkdir()
    r = run([str(BOOTSTRAP), "--target", str(empty), "--dry-run"], cwd=KIT_ROOT)
    check(r.returncode == 0 and not any(empty.iterdir()),
          "bootstrap --dry-run a écrit dans la cible")


def test_hook(tmp: Path) -> None:
    target = tmp / "githook"
    target.mkdir()
    subprocess.run(["git", "init", "-q", str(target)], check=True)
    r = run([str(BOOTSTRAP), "--target", str(target), "--name", "Demo",
             "--date", "2026-01-31", "--install-hook"], cwd=KIT_ROOT)
    check(r.returncode == 0, f"bootstrap hook échoué : {r.stderr}")
    hooks = subprocess.run(["git", "-C", str(target), "config", "core.hooksPath"],
                           capture_output=True, text=True)
    check(hooks.stdout.strip() == "scripts/git-hooks", "core.hooksPath non configuré")

    # Une note invalide stagée doit faire échouer le hook.
    bad = target / "brain/notes/Invalide.md"
    bad.write_text("# sans frontmatter\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(target), "add", "brain/notes/Invalide.md"], check=True)
    hook = subprocess.run(["bash", str(target / "scripts/git-hooks/pre-commit")],
                          cwd=target, capture_output=True, text=True)
    check(hook.returncode == 1, f"le hook aurait dû bloquer : {hook.stdout} {hook.stderr}")

    # Sans brain/ stagé, le hook ne bloque jamais.
    subprocess.run(["git", "-C", str(target), "reset", "-q"], check=True)
    (target / "README.txt").write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(target), "add", "README.txt"], check=True)
    hook = subprocess.run(["bash", str(target / "scripts/git-hooks/pre-commit")],
                          cwd=target, capture_output=True, text=True)
    check(hook.returncode == 0, f"le hook a bloqué un commit hors brain/ : {hook.stdout} {hook.stderr}")


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="agent-workflow-kit-") as raw_tmp:
        tmp = Path(raw_tmp)
        test_bootstrap_and_tools(tmp)
        test_hook(tmp)
    print("OK : kit vérifié (bootstrap, index, lint, recherche, hook pré-commit).")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f"ECHEC : {exc}", file=sys.stderr)
        raise SystemExit(1)
