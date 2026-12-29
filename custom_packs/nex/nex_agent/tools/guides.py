"""Read-only architectural guide tool for nexAgent Code atelier."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .registry import ToolError, ToolSpec

GUIDES_DIR = Path(__file__).resolve().parents[1] / "guides"
STATIC_TOPICS = ("architecture", "node-api", "web-panel", "routes", "policies", "examples")
TOPICS = STATIC_TOPICS + ("environment",)


def _normalize_topic(value: object) -> str:
    topic = str(value or "architecture").strip().lower().replace("_", "-")
    if not topic:
        return "architecture"
    return topic


def build_guide_tool(
    project_root: Path,
    sandbox_root: Path,
    *,
    list_projects: Callable[[], list[dict[str, Any]]] | None = None,
    allowed_tools: tuple[str, ...] | list[str] = (),
) -> ToolSpec:
    root = Path(project_root).resolve()
    sandbox = Path(sandbox_root).resolve()

    def environment_text() -> str:
        projects: list[dict[str, Any]] = []
        if callable(list_projects):
            try:
                projects = list(list_projects())
            except Exception:
                projects = []
        project_lines = ", ".join(
            f"{item.get('name', '?')}{' (sans __init__.py)' if item.get('has_init') is False else ''}"
            for item in projects
        ) or "(aucun projet)"
        return "\n".join([
            "# Environnement courant",
            "",
            f"- Racine SpaghUI : `{root}`",
            f"- Pack sandbox : `{sandbox}`",
            f"- Projets sandbox : {project_lines}",
            f"- Outils autorisés dans cet atelier : {', '.join(allowed_tools) or '(aucun)'}",
            "- Écritures : HITL obligatoire ; auto-validation de session uniquement sur les fichiers du sandbox.",
            "- Dépendances : bibliothèque standard + dépendances déjà présentes dans le core SpaghUI uniquement ; aucune installation.",
            "- Activation/restart : geste utilisateur uniquement (Custom Nodes Manager + redémarrage).",
            "- Blacklist lecture active : secrets/.env, clés, .git, .venv, caches, poids de modèles, sessions.",
            f"- Sujets du guide : {', '.join(TOPICS)}",
        ])

    def handler(args: dict[str, Any]) -> str:
        topic = _normalize_topic(args.get("topic"))
        if topic in {"list", "topics", "help"}:
            return "Sujets disponibles : " + ", ".join(TOPICS)
        if topic == "environment":
            return environment_text()[:24000]
        if topic not in STATIC_TOPICS:
            raise ToolError(
                f"Sujet de guide inconnu : {topic!r}. Sujets : {', '.join(TOPICS)}"
            )
        path = GUIDES_DIR / f"{topic}.md"
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise ToolError(f"Guide indisponible ({topic}): {exc}") from exc
        return text[:24000]

    return ToolSpec(
        "read_guide",
        "Read the SpaghUI architecture, node API, web panel, routes, permissions and dependency policy for the Code atelier.",
        {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "enum": list(TOPICS) + ["list"],
                    "description": "Guide topic (default: architecture).",
                },
            },
            "additionalProperties": False,
        },
        handler,
    )
