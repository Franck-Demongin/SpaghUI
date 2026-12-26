"""nex_loader — SpaghUI custom node (pack nex, local fork)."""
from __future__ import annotations

import re

from PIL import Image

from color_models import alpha_channel
from nodes import Node
from nodes.source import DEMO, load_asset

NODE_ID = "nex_loader"
ASSET_ID = re.compile(r"[a-f0-9]{64}")


def process(params, *, node_context=None):
    """Load the image selected by ``source`` (``"demo"`` or a stored asset ID)."""
    source = params.get("source", "demo")
    if not isinstance(source, str):
        raise ValueError('Source must be "demo" or an imported image ID.')
    source = source.strip()
    if source == "demo":
        image = DEMO
    else:
        if not ASSET_ID.fullmatch(source):
            raise ValueError('Source must be "demo" or an imported image ID (64 hexadecimal characters).')
        try:
            image = load_asset(source)
        except ValueError as exc:
            raise ValueError("The selected image is missing from the local asset store. "
                             "Import it again with Browse….") from exc
    mask = alpha_channel(image)
    if mask is None:
        mask = Image.new("L", image.size, 255)
    if node_context is not None:
        node_context.save({"source": source, "width": image.width, "height": image.height})
    return {"out": image, "out_mask": mask,
            "out_width": image.width, "out_height": image.height}


NODE = Node(
    "nexLoader", "▧", "Input and Output", process,
    ports=(),
    outputs=(("out", "Image"), ("out_mask", "Mask"), ("out_width", "Width"),
             ("out_height", "Height")),
    output_types={"out_width": "number", "out_height": "number"},
    fields={
        "source": {"kind": "text", "label": "Source", "default": "demo",
                   "maximumLength": 64},
        # Display-only original file name filled by the Browse… picker. Hidden
        # keeps it out of MCP reach while params may still store it.
        "label": {"kind": "text", "label": "File name", "default": "",
                  "maximumLength": 240, "hidden": True},
    },
    uses_node_context=True,
    preview_provider=True,
    description="Loads the image selected by its Source field: \"demo\" for the sample "
                "image or a stored local image ID. The Source field can be changed "
                "directly through MCP, unlike the built-in Load Image node.",
)
