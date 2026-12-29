"""Atelier registry for nexAgent (Prompt, Code; Workflow later)."""
from __future__ import annotations

from .base import Atelier
from .code import CodeAtelier
from .prompt import PromptAtelier

DEFAULT_ATELIER = "prompt"
_ATELIERS: dict[str, Atelier] = {
    atelier.id: atelier
    for atelier in (PromptAtelier(), CodeAtelier())
}


def normalize_atelier(value: object) -> str:
    """Validate and return an atelier id, defaulting blank values to Prompt."""
    ident = str(value or DEFAULT_ATELIER).strip() or DEFAULT_ATELIER
    if ident not in _ATELIERS:
        raise ValueError(f"Unknown atelier: {ident!r}.")
    return ident


def get_atelier(value: object = DEFAULT_ATELIER) -> Atelier:
    return _ATELIERS[normalize_atelier(value)]


def list_ateliers_payload() -> list[dict[str, object]]:
    return [atelier.payload() for atelier in _ATELIERS.values()]
