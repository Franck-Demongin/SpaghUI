"""Hello Image Info — SpaghUI native custom node pack (local PoC)."""
from __future__ import annotations

import hashlib
import json
import math

from PIL import Image, ImageStat

from nodes import Node


def _digest(raw: bytes) -> dict:
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def _sanitize(value, depth=0):
    """Convert an arbitrary image.info value into bounded JSON-safe data."""
    if isinstance(value, bytes):
        return _digest(value)
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)
    if isinstance(value, str):
        return value if len(value) <= 4096 else value[:4096] + "…"
    if depth >= 4:
        return str(value)[:1024]
    if isinstance(value, (list, tuple)):
        return [_sanitize(item, depth + 1) for item in value[:64]]
    if isinstance(value, dict):
        return {str(key)[:256]: _sanitize(item, depth + 1)
                for key, item in list(value.items())[:64]}
    return str(value)[:1024]


def _reject_constant(token):
    raise ValueError(f"invalid JSON constant: {token}")


def _parse_metadata(metadata):
    if metadata is None:
        return None, None
    if not isinstance(metadata, str):
        raise ValueError("Metadata input must be text.")
    text = metadata.strip()
    if not text:
        return None, None
    try:
        return json.loads(text, parse_constant=_reject_constant), None
    except (json.JSONDecodeError, ValueError) as exc:
        return None, str(exc)


def image_info(image: Image.Image, metadata=None):
    """Build the JSON-serializable description of a PIL image."""
    if not isinstance(image, Image.Image):
        raise ValueError("Connect an image to Hello Image Info.")
    width, height = image.size
    bands = image.getbands()
    stats = ImageStat.Stat(image)
    extrema = stats.extrema
    means = [round(float(value), 3) for value in stats.mean]
    pixels = width * height
    divisor = math.gcd(width, height)
    icc = image.info.get("icc_profile")
    has_alpha = "A" in bands
    alpha = None
    if has_alpha:
        low, high = image.getchannel("A").getextrema()
        alpha = {"min": low, "max": high}
    parsed, metadata_error = _parse_metadata(metadata)
    return {
        "width": width,
        "height": height,
        "pixels": pixels,
        "megapixels": round(pixels / 1_000_000, 2),
        "aspect_ratio": f"{width // divisor}:{height // divisor}",
        "mode": image.mode,
        "bands": len(bands),
        "channels": list(bands),
        "has_alpha": has_alpha,
        "alpha": alpha,
        "pixel_stats": {
            "min": [channel[0] for channel in extrema],
            "max": [channel[1] for channel in extrema],
            "mean": means,
        },
        "icc_profile": _digest(icc) if isinstance(icc, bytes) else None,
        "image_info": _sanitize(dict(image.info)),
        "metadata": parsed,
        "metadata_error": metadata_error,
    }


def process(params, image, metadata=None, *, node_context=None):
    info = image_info(image, metadata)
    if node_context is not None:
        node_context.params = dict(params)
        node_context.save({"image_info": info})
    return {"out": json.dumps(info, ensure_ascii=False, indent=2, allow_nan=False)}


NODE = Node(
    "Hello Image Info", "ℹ", "Test", process,
    ports=(("image", "Image"), ("metadata", "Metadata (optional)")),
    port_types={"image": "image", "metadata": "text"},
    optional_ports=frozenset({"metadata"}),
    outputs=(("out", "Info JSON"),),
    output_types={"out": "text"},
    preserve_mode=True,
    preserve_color_model=True,
    uses_node_context=True,
    description="Displays image dimensions, mode, channel statistics and metadata "
                "in the node, and outputs the complete information as JSON text. "
                "Connect Load Image out_metadata to the optional Metadata input "
                "to include original EXIF/ICC/PNG metadata.",
)

WEB_MODULES = {"hello_image_info": "index.js"}
