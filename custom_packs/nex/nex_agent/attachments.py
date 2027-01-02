"""Shared attachment pipeline for nexAgent (PRD-029 T05).

Descriptors are metadata-only references:
- images: ``{"asset": "<64hex>", "label": "name.png"}`` (existing data/assets flow);
- text files: ``{"store_key": "<hash>.<ext>", "label": "name.ext"}`` uploaded via
  the SpaghUI core ``POST /api/files`` (``data/files`` store, read with
  ``media_files.upload_path``).

``AttachmentAdapter`` implementations validate/adapt one format, the factory
selects the adapter and enforces per-message limits. PDF and complex formats
are refused explicitly in v1; adding a format only needs a new adapter.
"""
from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import media_files
from app_paths import PROJECT_ROOT

from . import images

MAX_ATTACHMENTS_PER_MESSAGE = 4
MAX_TEXT_ATTACHMENT_BYTES = 1024 * 1024
MAX_TEXT_CONTEXT_CHARS = 16000
STORE_KEY = re.compile(r"[a-f0-9]{64}(?:\.[a-z0-9]{1,10})?")
TEXT_EXTENSIONS = (".txt", ".md", ".json", ".csv", ".yaml", ".yml", ".xml", ".log")
_TEXT_MIME = {
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".json": "application/json",
    ".csv": "text/csv",
    ".yaml": "application/yaml",
    ".yml": "application/yaml",
    ".xml": "application/xml",
    ".log": "text/plain",
}


@dataclass(frozen=True)
class AdaptedAttachment:
    """Normalized attachment ready for metadata persistence and context replay."""

    kind: str
    label: str
    metadata: dict[str, Any]
    context_text: str = ""
    image: Any = field(default=None, repr=False)


class AttachmentAdapter(ABC):
    """Format adapter: detection, descriptor validation and adaptation."""

    kind: str = ""

    @abstractmethod
    def matches(self, descriptor: dict[str, Any]) -> bool:
        raise NotImplementedError

    @abstractmethod
    def validate(self, descriptor: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def adapt(self, descriptor: dict[str, Any], *, project_root: Path = PROJECT_ROOT) -> AdaptedAttachment:
        raise NotImplementedError


def _clean_label(value: Any, fallback: str) -> str:
    if value is None:
        return fallback
    if not isinstance(value, str):
        raise ValueError("Attachment label must be a string.")
    label = value.strip()
    if len(label) > 240:
        raise ValueError("Attachment label is limited to 240 characters.")
    return label or fallback


class ImageAttachmentAdapter(AttachmentAdapter):
    kind = "image"

    def matches(self, descriptor: dict[str, Any]) -> bool:
        return "asset" in descriptor or descriptor.get("kind") == "image"

    def validate(self, descriptor: dict[str, Any]) -> dict[str, Any]:
        asset = images.validate_asset_id(descriptor.get("asset"))
        return {"asset": asset, "label": _clean_label(descriptor.get("label"), "")}

    def adapt(self, descriptor: dict[str, Any], *, project_root: Path = PROJECT_ROOT) -> AdaptedAttachment:
        cleaned = self.validate(descriptor)
        normalized = images.normalize_asset(cleaned["asset"], label=cleaned["label"])
        metadata = {
            "asset": normalized.asset,
            "label": normalized.label,
            "width": normalized.width,
            "height": normalized.height,
            "mime": normalized.mime,
        }
        return AdaptedAttachment(kind=self.kind, label=normalized.label or normalized.asset[:12],
                                 metadata=metadata, image=normalized)


class TextAttachmentAdapter(AttachmentAdapter):
    kind = "text"

    def matches(self, descriptor: dict[str, Any]) -> bool:
        return "store_key" in descriptor or descriptor.get("kind") == "text"

    def validate(self, descriptor: dict[str, Any]) -> dict[str, Any]:
        key = descriptor.get("store_key")
        if not isinstance(key, str) or not STORE_KEY.fullmatch(key):
            raise ValueError("Invalid file store key (upload the file with POST /api/files first).")
        fallback = key.split(".", 1)[0][:12]
        label = _clean_label(descriptor.get("label"), key)
        suffix = Path(label).suffix.lower() or Path(key).suffix.lower()
        if suffix == ".pdf":
            raise ValueError("PDF attachments are not supported in v1.")
        if suffix not in TEXT_EXTENSIONS:
            raise ValueError(
                f"Unsupported text attachment format {suffix or '(none)'}; "
                f"allowed: {', '.join(TEXT_EXTENSIONS)}."
            )
        return {"kind": "text", "store_key": key, "label": label or fallback}

    def adapt(self, descriptor: dict[str, Any], *, project_root: Path = PROJECT_ROOT) -> AdaptedAttachment:
        cleaned = self.validate(descriptor)
        key = cleaned["store_key"]
        label = cleaned["label"]
        try:
            path = media_files.upload_path(key)
            raw = path.read_bytes()
        except ValueError:
            raise
        except OSError as exc:
            raise ValueError(f"Cannot read text attachment: {exc}") from None
        if len(raw) > MAX_TEXT_ATTACHMENT_BYTES:
            raise ValueError(
                f"Text attachment is too large ({len(raw)} bytes > {MAX_TEXT_ATTACHMENT_BYTES} bytes)."
            )
        if b"\x00" in raw[:8192]:
            raise ValueError("Binary file refused for text attachment.")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("Text attachment must be valid UTF-8.") from None
        truncated = len(text) > MAX_TEXT_CONTEXT_CHARS
        body = text[:MAX_TEXT_CONTEXT_CHARS] if truncated else text
        context = f"[Attached text file: {label} ({len(raw)} bytes)]\n{body}"
        if truncated:
            context += f"\n[... {len(text) - MAX_TEXT_CONTEXT_CHARS} more characters truncated ...]"
        suffix = Path(label).suffix.lower() or Path(key).suffix.lower()
        metadata = {
            "kind": "text",
            "store_key": key,
            "label": label,
            "mime": _TEXT_MIME.get(suffix, "text/plain"),
            "size": len(raw),
            "path": f"data/files/{key}",
            "context_chars": len(context),
            "truncated": truncated,
        }
        return AdaptedAttachment(kind=self.kind, label=label, metadata=metadata,
                                 context_text=context)


class AttachmentFactory:
    """Registry of attachment adapters with validation and adaptation."""

    def __init__(self, adapters: list[AttachmentAdapter] | None = None) -> None:
        self._adapters: list[AttachmentAdapter] = list(
            adapters if adapters is not None
            else (ImageAttachmentAdapter(), TextAttachmentAdapter())
        )

    def register(self, adapter: AttachmentAdapter) -> None:
        if not isinstance(adapter, AttachmentAdapter):
            raise TypeError("adapter must implement AttachmentAdapter.")
        if any(existing.kind == adapter.kind for existing in self._adapters):
            raise ValueError(f"Duplicate attachment adapter kind: {adapter.kind!r}")
        self._adapters.append(adapter)

    def adapters(self) -> list[str]:
        return [adapter.kind for adapter in self._adapters]

    def adapter_for(self, descriptor: Any) -> AttachmentAdapter:
        if not isinstance(descriptor, dict):
            raise ValueError("Each attachment must be an object.")
        for adapter in self._adapters:
            if adapter.matches(descriptor):
                return adapter
        raise ValueError(
            "Unsupported attachment descriptor; expected an image {asset, label?} "
            "or a text file {store_key, label}."
        )

    def validate_all(self, value: Any) -> list[dict[str, Any]]:
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError("attachments must be a list of image or text file objects.")
        if len(value) > MAX_ATTACHMENTS_PER_MESSAGE:
            raise ValueError(
                f"At most {MAX_ATTACHMENTS_PER_MESSAGE} attachments are allowed per message."
            )
        cleaned: list[dict[str, Any]] = []
        for descriptor in value:
            adapter = self.adapter_for(descriptor)
            cleaned.append(adapter.validate(descriptor))
        return cleaned

    def adapt_all(self, value: Any, *, project_root: Path = PROJECT_ROOT) -> list[AdaptedAttachment]:
        cleaned = self.validate_all(value)
        adapted: list[AdaptedAttachment] = []
        for descriptor in cleaned:
            adapter = self.adapter_for(descriptor)
            adapted.append(adapter.adapt(descriptor, project_root=project_root))
        return adapted


def read_text_attachment(store_key: Any) -> dict[str, Any]:
    """Read a validated text attachment for the read-only document viewer."""
    if not isinstance(store_key, str) or not STORE_KEY.fullmatch(store_key):
        raise ValueError("Invalid file store key (upload the file with POST /api/files first).")
    suffix = Path(store_key).suffix.lower()
    if suffix == ".pdf":
        raise ValueError("PDF attachments are not supported in v1.")
    if suffix not in TEXT_EXTENSIONS:
        raise ValueError(
            f"Unsupported text attachment format {suffix or '(none)'}; "
            f"allowed: {', '.join(TEXT_EXTENSIONS)}."
        )
    try:
        raw = media_files.upload_path(store_key).read_bytes()
    except ValueError:
        raise
    except OSError as exc:
        raise ValueError(f"Cannot read text attachment: {exc}") from None
    if len(raw) > MAX_TEXT_ATTACHMENT_BYTES:
        raise ValueError(
            f"Text attachment is too large ({len(raw)} bytes > {MAX_TEXT_ATTACHMENT_BYTES} bytes)."
        )
    if b"\x00" in raw[:8192]:
        raise ValueError("Binary file refused for text attachment.")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("Text attachment must be valid UTF-8.") from None
    return {"store_key": store_key, "content": text, "size": len(raw)}


_DEFAULT_FACTORY: AttachmentFactory | None = None


def attachment_factory() -> AttachmentFactory:
    global _DEFAULT_FACTORY
    if _DEFAULT_FACTORY is None:
        _DEFAULT_FACTORY = AttachmentFactory()
    return _DEFAULT_FACTORY


def attachment_context_text(attachment: Any) -> str:
    """Return the adapted context text for a stored text attachment metadata."""
    if not isinstance(attachment, dict):
        return ""
    if attachment.get("asset"):
        return ""
    if not (attachment.get("store_key") or attachment.get("kind") == "text"):
        return ""
    label = str(attachment.get("label") or attachment.get("store_key") or "file")
    try:
        adapted = attachment_factory().adapter_for(attachment).adapt(attachment)
    except ValueError as exc:
        return f"[Attachment {label} unavailable: {exc}]"
    return adapted.context_text


def context_text_blocks(attachments: Any) -> list[str]:
    """Adapt stored/current attachment metadata to user-context text blocks."""
    if not isinstance(attachments, list):
        return []
    blocks: list[str] = []
    for attachment in attachments:
        text = attachment_context_text(attachment)
        if text:
            blocks.append(text)
    return blocks
