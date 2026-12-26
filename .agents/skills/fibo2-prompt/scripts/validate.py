#!/usr/bin/env python3
"""Pré-valide un prompt FIBO 2.0 (texte libre ou JSON VGL) sans GPU.

Reproduit les contrôles de `conditioning.caption` (SpaghUI) : JSON strict,
clés spéciales, `text_render`, marqueurs `<image_N>`, longueur du champ et
nettoyage `clean()`. Le budget exact de 16 384 tokens reste contrôlé au runtime.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MAX_PROMPT = 65536
MAX_REFERENCES = 16
IMAGE_TOKEN = "<|image_pad|>"
SLOT_RE = re.compile(r"<image_([0-9]+)>")
SCORE_KEYS = ("aesthetic_score", "preference_score")


def invalid_constant(value: str):
    raise ValueError("Invalid FIBO JSON number: " + value)


def clean(obj):
    if isinstance(obj, dict):
        return {
            key: value
            for key, item in obj.items()
            if key not in SCORE_KEYS and (value := clean(item)) not in (None, "", [], {})
        }
    if isinstance(obj, list):
        return [value for item in obj if (value := clean(item)) not in (None, "", [], {})]
    return obj


def removed_items(obj, path: str = "") -> list[str]:
    out: list[str] = []
    if isinstance(obj, dict):
        for key, item in obj.items():
            name = f"{path}.{key}" if path else key
            if key in SCORE_KEYS:
                out.append(name)
                continue
            if clean(item) in (None, "", [], {}):
                out.append(f"{name} (vide)")
            else:
                out.extend(removed_items(item, name))
    elif isinstance(obj, list):
        for index, item in enumerate(obj):
            name = f"{path}[{index}]"
            if clean(item) in (None, "", [], {}):
                out.append(f"{name} (vide)")
            else:
                out.extend(removed_items(item, name))
    return out


def slot_errors(text: str, images: int | None, errors: list[str], label: str) -> None:
    for match in SLOT_RE.finditer(text or ""):
        if images is None:
            continue
        number = int(match.group(1))
        if not 1 <= number <= images:
            errors.append(
                f"{label}: {match.group(0)} has no active reference. "
                "Check the image connections and Mute settings."
            )


def validate(text: str, requested: str, images: int | None) -> tuple[list[str], list[str], dict]:
    errors: list[str] = []
    notes: list[str] = []
    info: dict = {}

    if images is not None and not 0 <= images <= MAX_REFERENCES:
        errors.append(f"--images attend un entier entre 0 et {MAX_REFERENCES}.")

    if not text.strip():
        errors.append("Enter a FIBO prompt or an edit instruction.")
        return errors, notes, info
    if len(text) > MAX_PROMPT:
        errors.append(f"Prompt trop long: {len(text)} caractères (max {MAX_PROMPT}).")
    if IMAGE_TOKEN in text:
        errors.append(
            "Use <image_1> and <image_2> in instructions. "
            "Image tokens are generated automatically."
        )

    starts_json = text.lstrip().startswith("{")
    if requested == "json" and not starts_json:
        errors.append("--json: le prompt doit être un objet JSON commençant par {.")
        return errors, notes, info
    if requested == "text" and starts_json:
        errors.append(
            "--text: un texte commençant par { est interprété comme JSON par FIBO; "
            "retirer l'accolade ou utiliser --json."
        )
        return errors, notes, info

    mode = "json" if starts_json else "text"
    info["mode"] = mode
    info["chars"] = len(text)

    if mode == "json":
        try:
            obj = json.loads(text, parse_constant=invalid_constant)
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid FIBO JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}.")
            return errors, notes, info
        except (ValueError, RecursionError) as exc:
            errors.append(str(exc) if isinstance(exc, ValueError) else "FIBO JSON nesting is too deep.")
            return errors, notes, info
        if not isinstance(obj, dict):
            errors.append("Le JSON VGL doit être un objet (pas une liste ni une valeur nue).")
            return errors, notes, info

        instruction = None
        if "edit_instruction" in obj:
            instruction = obj.pop("edit_instruction")
            if not isinstance(instruction, str) or not instruction.strip():
                errors.append("edit_instruction must be a non-empty string.")
        elif images:
            errors.append(
                "For JSON edits, add an edit_instruction or enter a plain instruction."
            )

        content = obj.get("structured_caption", obj)
        if isinstance(content, str):
            if not content.strip():
                errors.append("structured_caption cannot be blank.")
            info["structure"] = "structured_caption (texte)"
        elif isinstance(content, dict):
            if "short_description" in content and not isinstance(content["short_description"], str):
                errors.append("short_description must be a string.")
            entries = content.get("text_render", [])
            if not isinstance(entries, list) or len(entries) > 128:
                errors.append("text_render must be a JSON list of up to 128 entries.")
            else:
                for index, item in enumerate(entries):
                    value = item.get("text") if isinstance(item, dict) else None
                    if not isinstance(value, str) or not value.strip() or len(value) > 4096:
                        errors.append(
                            f"text_render[{index}].text must be a non-empty string of up to 4096 characters."
                        )
            keep = set(content) == {"short_description", "text_render"}
            stripped = clean(content)
            if not instruction and not stripped and not keep:
                errors.append("The FIBO caption is empty.")
            info["structure"] = "objet caption"
            info["keys"] = sorted(stripped) if isinstance(stripped, dict) else []
            info["removed"] = removed_items(content)
            if "text_render" in content:
                info["text_render"] = len(entries) if isinstance(entries, list) else 0
        else:
            errors.append("structured_caption must be an object or a non-empty string.")

        if instruction is not None:
            info["edit_instruction"] = True
            if images == 0:
                errors.append("Connect an image to use edit_instruction.")
            if isinstance(instruction, str):
                slot_errors(instruction, images, errors, "edit_instruction")
            if images is None and not any(err.startswith("Connect an image") for err in errors):
                notes.append("Images inconnues: vérifier --images N (edit_instruction exige ≥1 référence).")
        else:
            info["edit_instruction"] = False
    else:
        info["structure"] = "texte libre"
        slot_errors(text, images, errors, "prompt")
        if images is None and SLOT_RE.search(text):
            notes.append("Marqueurs <image_N> présents: vérifier --images N / --t2i.")
        if images:
            notes.append("Mode édition texte libre: instruction appliquée aux références connectées.")

    if images is None and mode == "json":
        notes.append(
            "Images inconnues: avec --images 0, edit_instruction est interdit; "
            "avec --images N (>0), edit_instruction est requis."
        )
    return errors, notes, info


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt", nargs="?", help="fichier de prompt, ou '-' pour stdin")
    parser.add_argument("-s", "--string", dest="text", help="prompt fourni directement en argument")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--json", dest="mode", action="store_const", const="json",
                       help="exiger un prompt JSON VGL")
    modes.add_argument("--text", dest="mode", action="store_const", const="text",
                       help="exiger un prompt texte libre")
    parser.add_argument("--images", type=int, default=None,
                        help="nombre de références actives (0 = text-to-image)")
    parser.add_argument("--t2i", action="store_true", help="raccourci pour --images 0")
    parser.set_defaults(mode="auto")
    args = parser.parse_args(argv)

    if args.t2i:
        if args.images is not None and args.images != 0:
            parser.error("--t2i est incompatible avec --images N (N > 0).")
        args.images = 0

    if args.text is not None and args.prompt is not None:
        parser.error("Fournir soit un fichier/'-' soit -s/--string, pas les deux.")
    if args.text is not None:
        text = args.text
    else:
        source = args.prompt
        if source is None:
            parser.error("Prompt manquant: fichier, '-' (stdin) ou -s/--string.")
        try:
            text = sys.stdin.read() if source == "-" else Path(source).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            print(f"ERREUR lecture prompt: {exc}", file=sys.stderr)
            return 1

    errors, notes, info = validate(text, args.mode, args.images)
    if errors:
        print("ERREUR — prompt FIBO 2.0 invalide:")
        for error in errors:
            print(f"  - {error}")
        return 1
    mode_label = "JSON VGL" if info.get("mode") == "json" else "texte libre"
    print(f"OK — prompt FIBO 2.0 valide ({mode_label}, {info.get('chars', len(text))} caractères)")
    if info.get("keys"):
        print("  clés : " + ", ".join(info["keys"]))
    if "text_render" in info:
        print(f"  text_render : {info['text_render']} entrée(s)")
    removed = info.get("removed") or []
    if removed:
        print("  nettoyé par clean() : " + ", ".join(removed[:12]) + (" …" if len(removed) > 12 else ""))
    if info.get("edit_instruction") is not None:
        print("  edit_instruction : " + ("oui" if info["edit_instruction"] else "non"))
    context = args.images if args.images is not None else "inconnu"
    print(f"  références : {context}")
    for note in notes:
        print(f"  note : {note}")
    print("  budget 16 384 tokens (références incluses) vérifié au runtime.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
