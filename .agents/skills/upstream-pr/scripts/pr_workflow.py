#!/usr/bin/env python3
"""Workflow semi-déterministe pour les PR amont de SpaghUI (fork local).

Sous-commandes :
    status              — vue lecture seule (remotes, worktrees, avance/retard).
    start <slug>        — crée/réutilise le worktree PR et une branche depuis upstream/main.
    check               — garde-fou : vérifie qu'une branche PR est propre pour l'amont.
    sync-main           — intègre la branche PR dans `main` local (merge --no-ff, sans push).
    cleanup             — retire le worktree PR propre et la branche fusionnée.

Stdlib uniquement. `check` s'exécute dans le worktree PR (ou via --path).
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

FORBIDDEN_EXACT = {
    "AGENTS.md", "CONVENTIONS.md", "GLOSSARY.md", "STATUS.md", "BACKLOG.md",
    "CHANGELOG.md", "PROCESS.md", "docs/PROCESS.md", "docs/README.md",
    "pyproject.toml", "uv.lock", ".python-version", "main.py", "MANIFEST.sha256",
}
FORBIDDEN_PREFIXES = (
    "brain/", "docs/prds/", "docs/process/", "docs/etudes/", "docs/templates/",
    ".agents/", ".agent-workflow-kit/", "_pending/", "scripts/git-hooks/",
    "models/", "data/", "cache/", "tmp/",
)
REVIEW_WARNINGS = {
    "requirements.txt": "pins locaux du fork (cu132/uv) — justifier ou retirer",
    "VERSION": "version amont — ne modifier qu'avec l'accord de l'auteur",
    "scripts/installer_linux.sh": "vérifier que le correctif est générique (pas de chemin local)",
    "scripts/update_dependencies.py": "vérifier la compatibilité avec requirements.txt amont",
    "scripts/check_install.py": "vérifier la compatibilité amont",
    ".gitignore": "vérifier qu'aucune règle locale du fork n'est ajoutée",
}
FORBIDDEN_SUFFIXES = (
    ".safetensors", ".ckpt", ".pth", ".pt", ".gguf", ".bin", ".onnx", ".engine",
    ".env", ".pem", ".key", ".so", ".dll",
)
MAX_FILE_BYTES = 5 * 1024 * 1024
COMMIT_REF_RE = re.compile(r"(\[PRD-[0-9A-Za-z_-]+|\[TICKET-|PRD-[0-9]{3}|TICKET-[0-9]{2})")
PROCESS_WORDS_RE = re.compile(r"\b(feu vert|brain|CONVENTIONS|STATUS\.md|TICKET)\b", re.I)
SLUG_RE = re.compile(r"^(feat|fix)/[a-z0-9][a-z0-9._-]*$")


def git(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


def git_ok(args: list[str], cwd: Path) -> str:
    result = git(args, cwd)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"git {' '.join(args)} a échoué")
    return result.stdout.strip()


def repo_root(path: Path) -> Path:
    return Path(git_ok(["rev-parse", "--show-toplevel"], path)).resolve()


def primary_worktree(cwd: Path) -> Path:
    """Retourne le worktree principal (celui qui porte l'organisation locale)."""
    out = git_ok(["worktree", "list", "--porcelain"], cwd)
    for line in out.splitlines():
        if line.startswith("worktree "):
            return Path(line.removeprefix("worktree ")).resolve()
    return repo_root(cwd)


def pr_worktree_path(main_root: Path) -> Path:
    return main_root.parent / (main_root.name + "-upstream")


def parse_worktrees(cwd: Path) -> list[dict[str, str]]:
    out = git_ok(["worktree", "list", "--porcelain"], cwd)
    entries: list[dict[str, str]] = []
    current: dict[str, str] = {}
    for line in out.splitlines():
        if not line.strip():
            if current:
                entries.append(current)
                current = {}
            continue
        key, _, value = line.partition(" ")
        current[key] = value
    if current:
        entries.append(current)
    return entries


def ensure_upstream(cwd: Path) -> bool:
    remotes = git_ok(["remote"], cwd).splitlines()
    if "upstream" not in remotes:
        print("ERREUR : remote 'upstream' absent. Ajouter :\n"
              "  git remote add upstream https://github.com/orion4d/SpaghUI.git\n"
              "  git fetch upstream", file=sys.stderr)
        return False
    result = git(["rev-parse", "--verify", "upstream/main"], cwd)
    if result.returncode != 0:
        print("ERREUR : référence 'upstream/main' absente. Lancer : git fetch upstream",
              file=sys.stderr)
        return False
    return True


def branch_of(worktree: Path) -> str:
    return git_ok(["rev-parse", "--abbrev-ref", "HEAD"], worktree)


def worktree_clean(worktree: Path) -> bool:
    return git_ok(["status", "--porcelain", "--untracked-files=normal"], worktree) == ""


def cmd_status(args: argparse.Namespace) -> int:
    cwd = Path(args.path).expanduser().resolve() if args.path else Path.cwd()
    try:
        root = repo_root(cwd)
    except RuntimeError as exc:
        print(f"ERREUR : {exc}", file=sys.stderr)
        return 1
    main_root = primary_worktree(root)
    print(f"Workspace principal : {main_root}")
    branch = branch_of(main_root)
    print(f"Branche locale      : {branch}")
    remotes = git_ok(["remote"], main_root).splitlines()
    print("Remotes             : " + (", ".join(remotes) or "aucun"))
    ok = ensure_upstream(main_root)
    if ok:
        upstream_head = git_ok(["log", "-1", "--format=%h %ad %s", "--date=short", "upstream/main"], main_root)
        print(f"upstream/main       : {upstream_head}")
        counts = git_ok(["rev-list", "--left-right", "--count", "upstream/main...main"], main_root).split()
        print(f"main vs upstream    : {counts[0]} commit(s) amont en retard, {counts[1]} commit(s) local(aux) en avance")
    worktrees = parse_worktrees(main_root)
    pr_path = pr_worktree_path(main_root)
    print("Worktrees :")
    for entry in worktrees:
        path = Path(entry["worktree"])
        state = entry.get("branch", "(detached)").removeprefix("refs/heads/")
        extra = ""
        if path == pr_path:
            extra = "  [worktree PR]" if path.is_dir() else ""
            if path.is_dir():
                extra += " propre" if worktree_clean(path) else " SALE"
        print(f"  - {path} — {state}{extra}")
    if pr_path.is_dir() and ok:
        pr_branch = branch_of(pr_path)
        if pr_branch != "HEAD":
            ahead = git_ok(["rev-list", "--count", f"upstream/main..{pr_branch}"], pr_path)
            files = git_ok(["diff", "--name-only", f"upstream/main...{pr_branch}"], pr_path).splitlines()
            print(f"PR en cours         : {pr_branch} — {ahead} commit(s), {len(files)} fichier(s)")
            print("Contrôle suggéré    : python3 .agents/skills/upstream-pr/scripts/pr_workflow.py check --path " + str(pr_path))
    return 0 if ok else 1


def cmd_start(args: argparse.Namespace) -> int:
    cwd = Path.cwd()
    try:
        root = repo_root(cwd)
    except RuntimeError as exc:
        print(f"ERREUR : {exc}", file=sys.stderr)
        return 1
    main_root = primary_worktree(root)
    if not ensure_upstream(main_root):
        return 1
    slug = args.slug.strip()
    branch = slug if slug.startswith(("feat/", "fix/")) else f"feat/{slug}"
    if not SLUG_RE.match(branch):
        print("ERREUR : nom de branche invalide (attendu feat/<slug> ou fix/<slug>, "
              "minuscules/chiffres/._-).", file=sys.stderr)
        return 1
    if not args.no_fetch:
        print("git fetch upstream…", flush=True)
        fetched = git(["fetch", "upstream"], main_root)
        if fetched.returncode != 0:
            print(f"ERREUR fetch upstream : {fetched.stderr.strip()}", file=sys.stderr)
            return 1
    base = git_ok(["rev-parse", "upstream/main"], main_root)
    pr_path = pr_worktree_path(main_root)

    existing_branch = git(["show-ref", "--verify", "--quiet", f"refs/heads/{branch}"], main_root)
    if pr_path.is_dir():
        current = branch_of(pr_path)
        if current == branch:
            print(f"Worktree PR déjà prêt sur {branch} : {pr_path}")
            return 0
        if not worktree_clean(pr_path):
            print(f"ERREUR : le worktree PR {pr_path} est sale (branche {current}). "
                  "Committer/nettoyer ou lancer cleanup avant de démarrer.", file=sys.stderr)
            return 1
        if current != "HEAD":
            print(f"ERREUR : le worktree PR est déjà sur la branche {current}. "
                  "Terminer/cleanup avant de démarrer une autre PR.", file=sys.stderr)
            return 1
        if existing_branch.returncode == 0:
            print(f"ERREUR : la branche {branch} existe déjà. Utiliser la branche "
                  "existante ou la supprimer (git worktree list / git branch).", file=sys.stderr)
            return 1
        switched = git(["-C", str(pr_path), "switch", "-c", branch, "upstream/main"], main_root)
        if switched.returncode != 0:
            print(f"ERREUR switch : {switched.stderr.strip()}", file=sys.stderr)
            return 1
        print(f"Branche {branch} créée dans le worktree existant {pr_path} (base {base[:10]}).")
    else:
        if existing_branch.returncode == 0:
            print(f"ERREUR : la branche {branch} existe déjà.", file=sys.stderr)
            return 1
        created = git(["worktree", "add", "-b", branch, str(pr_path), "upstream/main"], main_root)
        if created.returncode != 0:
            print(f"ERREUR création worktree : {created.stderr.strip()}", file=sys.stderr)
            return 1
        print(f"Worktree PR créé : {pr_path}\nBranche {branch} créée depuis upstream/main ({base[:10]}).")
    print("Prochaines étapes :\n"
          f"  cd {pr_path}\n"
          "  # coder/tester uniquement du code upstream-compatible\n"
          "  python3 /home/franck/Dev/SpaghUI/.agents/skills/upstream-pr/scripts/pr_workflow.py check\n"
          "  # puis proposer titre/description à l'utilisateur avant tout push")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    cwd = Path(args.path).expanduser().resolve() if args.path else Path.cwd()
    try:
        root = repo_root(cwd)
    except RuntimeError as exc:
        print(f"ERREUR : {exc}", file=sys.stderr)
        return 1
    main_root = primary_worktree(root)
    pr_path = pr_worktree_path(main_root)
    errors: list[str] = []
    warnings: list[str] = []
    if root == main_root:
        errors.append("le contrôle doit s'exécuter dans le worktree PR "
                      f"({pr_path}), pas dans le workspace principal")
    if not ensure_upstream(root):
        return 1
    branch = branch_of(root)
    if branch in ("main", "master", "dev", "HEAD"):
        errors.append(f"branche '{branch}' interdite pour une PR amont (créer feat/<slug> depuis upstream/main)")
    if not re.match(r"^(feat|fix)/", branch) and branch not in ("main", "dev", "HEAD"):
        warnings.append(f"nom de branche '{branch}' : préférer feat/<slug> ou fix/<slug>")
    if git(["merge-base", "--is-ancestor", "upstream/main", "HEAD"], root).returncode != 0:
        errors.append("la branche n'est pas basée sur upstream/main (merge-base non ancêtre)")
    status = git_ok(["status", "--porcelain", "--untracked-files=normal"], root)
    if status:
        errors.append("arbre de travail non propre :\n  " + "\n  ".join(status.splitlines()))
    diff = git_ok(["diff", "--name-only", "upstream/main...HEAD"], root).splitlines()
    if not diff:
        errors.append("aucun changement par rapport à upstream/main")
    for name in sorted(diff):
        if name in FORBIDDEN_EXACT or any(name.startswith(prefix) for prefix in FORBIDDEN_PREFIXES):
            errors.append(f"fichier interdit dans une PR amont : {name}")
        if name in REVIEW_WARNINGS:
            warnings.append(f"{name} : {REVIEW_WARNINGS[name]}")
        if name.lower().endswith(FORBIDDEN_SUFFIXES):
            errors.append(f"extension interdite (poids/secret/binaire) : {name}")
        path = root / name
        if path.is_file() and path.stat().st_size > MAX_FILE_BYTES:
            errors.append(f"fichier > 5 Mio dans le diff : {name}")
        if path.is_symlink():
            warnings.append(f"lien symbolique dans le diff : {name}")
    subjects = git_ok(["log", "--format=%s", "upstream/main..HEAD"], root).splitlines()
    for subject in subjects:
        if COMMIT_REF_RE.search(subject):
            errors.append(f"référence de process dans un message de commit : {subject!r}")
        elif PROCESS_WORDS_RE.search(subject):
            warnings.append(f"vocabulaire de process dans un commit : {subject!r}")

    print(f"Contrôle PR — worktree {root}")
    print(f"  branche : {branch}")
    print(f"  commits : {len(subjects)}")
    print("  fichiers :")
    for name in diff:
        print(f"    - {name}")
    for warning in warnings:
        print(f"  WARN    {warning}")
    for error in errors:
        print(f"  ERREUR  {error}")
    if errors:
        print("ECHEC — la branche n'est pas prête pour une PR amont propre.")
        return 1
    print("OK — branche prête pour une PR propre vers upstream/main.")
    print(f"Après feu vert explicite : git -C {root} push -u origin {branch}")
    return 0


def cmd_sync_main(args: argparse.Namespace) -> int:
    """Intègre la branche de travail dans `main` local (C-010), sans push."""
    cwd = Path(args.path).expanduser().resolve() if args.path else Path.cwd()
    try:
        root = repo_root(cwd)
    except RuntimeError as exc:
        print(f"ERREUR : {exc}", file=sys.stderr)
        return 1
    main_root = primary_worktree(root)
    if root == main_root:
        print("ERREUR : lancer sync-main depuis le worktree PR, pas depuis le workspace principal.",
              file=sys.stderr)
        return 1
    branch = branch_of(root)
    print(f"Contrôle préalable de la branche {branch}…")
    if cmd_check(argparse.Namespace(path=str(root))) != 0:
        print("ERREUR : contrôle PR non vert — intégration locale annulée.", file=sys.stderr)
        return 1
    if branch_of(main_root) != "main":
        print(f"ERREUR : {main_root} n'est pas sur la branche 'main'.", file=sys.stderr)
        return 1
    if not worktree_clean(main_root):
        print(f"ERREUR : le workspace principal {main_root} n'est pas propre — "
              "committer/nettoyer avant l'intégration locale.", file=sys.stderr)
        return 1
    if git(["merge-base", "--is-ancestor", branch, "main"], main_root).returncode == 0:
        print(f"Branche {branch} déjà intégrée dans main (rien à faire).")
        return 0
    merged = git(["merge", "--no-ff", "--no-edit", branch], main_root)
    if merged.returncode != 0:
        if git(["rev-parse", "-q", "--verify", "MERGE_HEAD"], main_root).returncode == 0:
            git(["merge", "--abort"], main_root)
        print("ERREUR : conflit lors du merge local — merge annulé, rien n'a été forcé.\n"
              + (merged.stderr.strip() or merged.stdout.strip()), file=sys.stderr)
        return 1
    head = git_ok(["log", "-1", "--format=%h %s"], main_root)
    print(f"Intégration locale OK : {branch} → main ({head}) — aucun push effectué.")
    return 0


def cmd_cleanup(args: argparse.Namespace) -> int:
    cwd = Path.cwd()
    try:
        root = repo_root(cwd)
    except RuntimeError as exc:
        print(f"ERREUR : {exc}", file=sys.stderr)
        return 1
    main_root = primary_worktree(root)
    pr_path = pr_worktree_path(main_root)
    if not pr_path.is_dir():
        print(f"Aucun worktree PR à nettoyer ({pr_path}).")
        return 0
    if not worktree_clean(pr_path):
        print(f"ERREUR : worktree PR sale ({pr_path}) — committer ou nettoyer d'abord.",
              file=sys.stderr)
        return 1
    branch = branch_of(pr_path)
    removed = git(["worktree", "remove", str(pr_path)], main_root)
    if removed.returncode != 0:
        print(f"ERREUR suppression worktree : {removed.stderr.strip()}", file=sys.stderr)
        return 1
    print(f"Worktree PR retiré : {pr_path}")
    if branch != "HEAD":
        deleted = git(["branch", "-d", branch], main_root)
        if deleted.returncode == 0:
            print(f"Branche locale supprimée : {branch}")
        else:
            print(f"Branche locale conservée ({branch}) : pas fusionnée localement "
                  f"(git branch -D {branch} après merge/fermeture si nécessaire).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    status = sub.add_parser("status", help="vue lecture seule de l'état fork/PR")
    status.add_argument("--path", help="chemin dans le workspace (défaut : cwd)")
    status.set_defaults(func=cmd_status)
    start = sub.add_parser("start", help="créer/réutiliser le worktree PR et la branche")
    start.add_argument("slug", help="slug ou branche (ex. fibo2-nvfp4 ou feat/fibo2-nvfp4)")
    start.add_argument("--no-fetch", action="store_true", help="ne pas exécuter git fetch upstream")
    start.set_defaults(func=cmd_start)
    check = sub.add_parser("check", help="garde-fou de PR amont propre")
    check.add_argument("--path", help="worktree PR (défaut : cwd)")
    check.set_defaults(func=cmd_check)
    sync = sub.add_parser("sync-main", help="intégrer la branche PR dans main local (merge --no-ff, sans push)")
    sync.add_argument("--path", help="worktree PR (défaut : cwd)")
    sync.set_defaults(func=cmd_sync_main)
    cleanup = sub.add_parser("cleanup", help="retirer le worktree PR propre et la branche fusionnée")
    cleanup.set_defaults(func=cmd_cleanup)
    args = parser.parse_args()
    try:
        return args.func(args)
    except RuntimeError as exc:
        print(f"ERREUR : {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
