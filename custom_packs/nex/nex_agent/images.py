"""Image asset validation, normalization and data URI encoding for nexAgent.

Images live in SpaghUI's content-addressed ``data/assets`` store; sessions only
keep metadata. Before sending to a vision model, bytes are normalized with
Pillow: PNG/JPEG/WebP input, EXIF orientation, max side 2048 px (no aspect
ratio restriction), max encoded weight 4 MiB, alpha -> PNG else JPEG.
"""
from __future__ import annotations

import base64
import hashlib
import io
import re
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from app_paths import PROJECT_ROOT

ASSET_ID = re.compile(r"[a-f0-9]{64}")
ASSETS = PROJECT_ROOT / "data" / "assets"
MAX_IMAGE_SIDE = 2048
MAX_IMAGE_BYTES = 4 * 1024 * 1024
MAX_IMAGES_PER_MESSAGE = 4
SUPPORTED_FORMATS = ("PNG", "JPEG", "WEBP")
_MIME_FORMATS = {"PNG": "image/png", "JPEG": "image/jpeg"}


@dataclass(frozen=True)
class NormalizedImage:
    asset: str
    label: str
    width: int
    height: int
    mime: str
    data_uri: str

    @property
    def encoded_bytes(self) -> int:
        return len(self.data_uri.split(",", 1)[1]) * 3 // 4 if "," in self.data_uri else 0


def validate_asset_id(asset: object) -> str:
    if not isinstance(asset, str) or not ASSET_ID.fullmatch(asset):
        raise ValueError("Invalid image asset ID (64 lowercase hexadecimal characters expected).")
    return asset


def load_asset_bytes(asset: str) -> bytes:
    asset = validate_asset_id(asset)
    for suffix in (".png", ".tif", ".tiff", ".webp", ".jpg", ".jpeg"):
        path = ASSETS / (asset + suffix)
        if path.is_file():
            try:
                return path.read_bytes()
            except OSError as exc:
                raise ValueError(f"Cannot read image asset {asset}: {exc}") from None
    raise ValueError(
        f"Image asset {asset} is missing from the local asset store; import it again with the image selector."
    )


def _to_data_uri(data: bytes, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")


def _encode(im: Image.Image, fmt: str) -> bytes:
    buffer = io.BytesIO()
    if fmt == "PNG":
        im.save(buffer, format="PNG", optimize=True, compress_level=6)
    else:
        im.save(buffer, format="JPEG", quality=88, optimize=True)
    return buffer.getvalue()


def _encode_bounded(im: Image.Image, fmt: str) -> bytes:
    current = im
    for _ in range(16):
        if fmt == "PNG":
            data = _encode(current, "PNG")
            if len(data) <= MAX_IMAGE_BYTES:
                return data
        else:
            for quality in (90, 82, 74, 66, 58):
                buffer = io.BytesIO()
                current.save(buffer, format="JPEG", quality=quality, optimize=True)
                data = buffer.getvalue()
                if len(data) <= MAX_IMAGE_BYTES:
                    return data
        if max(current.size) <= 32:
            break
        current = current.resize(
            (max(32, int(current.width * 0.85)), max(32, int(current.height * 0.85))),
            Image.Resampling.LANCZOS,
        )
    raise ValueError(f"Image could not be normalized under {MAX_IMAGE_BYTES} bytes.")


def normalize_image_bytes(raw: bytes, *, asset: str = "", label: str = "") -> NormalizedImage:
    if not isinstance(raw, (bytes, bytearray)) or not raw:
        raise ValueError("Invalid or empty image file.")
    try:
        with Image.open(io.BytesIO(raw)) as original:
            source_format = (original.format or "").upper()
            if source_format not in SUPPORTED_FORMATS:
                raise ValueError(
                    f"Unsupported image format {source_format or 'unknown'}; expected PNG, JPEG or WebP."
                )
            original.load()
            im = ImageOps.exif_transpose(original)
            has_alpha = (
                im.mode in ("RGBA", "LA")
                or (im.mode == "P" and "transparency" in im.info)
            )
            if has_alpha:
                im = im.convert("RGBA")
                fmt = "PNG"
            else:
                im = im.convert("RGB")
                fmt = "JPEG"
            if max(im.size) > MAX_IMAGE_SIDE:
                ratio = MAX_IMAGE_SIDE / max(im.size)
                im = im.resize(
                    (max(1, round(im.width * ratio)), max(1, round(im.height * ratio))),
                    Image.Resampling.LANCZOS,
                )
            data = _encode_bounded(im, fmt)
            mime = _MIME_FORMATS[fmt]
            return NormalizedImage(
                asset=asset, label=str(label or ""), width=im.width, height=im.height,
                mime=mime, data_uri=_to_data_uri(data, mime),
            )
    except ValueError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError(f"Invalid image file: {exc}") from None


def normalize_asset(asset: str, *, label: str = "") -> NormalizedImage:
    asset = validate_asset_id(asset)
    return normalize_image_bytes(load_asset_bytes(asset), asset=asset, label=label)


def asset_digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()
