"""nex — SpaghUI native custom node pack (local fork).

One pack folder groups every ``nex_*`` node. Each node lives in its own
subpackage (code + README) so the pack stays readable as it grows.
"""
from __future__ import annotations

from .nex_agent import NODE as NEX_AGENT_NODE
from .nex_agent.routes import ROUTES
from .nex_ksampler import NODE as NEX_KSAMPLER_NODE
from .nex_loader import NODE as NEX_LOADER_NODE

NODES = {
    "nex_agent": NEX_AGENT_NODE,
    "nex_loader": NEX_LOADER_NODE,
    "nex_ksampler": NEX_KSAMPLER_NODE,
}
WEB_MODULES = {
    "nex_agent": "nex_agent/index.js",
    "nex_loader": "nex_loader/index.js",
}
