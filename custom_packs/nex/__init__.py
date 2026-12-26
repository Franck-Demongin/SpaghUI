"""nex — SpaghUI native custom node pack (local fork).

One pack folder groups every ``nex_*`` node. Each node lives in its own
subpackage (code + README) so the pack stays readable as it grows.
"""
from __future__ import annotations

from .nex_loader import NODE as NEX_LOADER_NODE

NODES = {"nex_loader": NEX_LOADER_NODE}
WEB_MODULES = {"nex_loader": "nex_loader/index.js"}
