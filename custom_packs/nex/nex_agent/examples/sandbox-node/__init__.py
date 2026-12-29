"""Exemple minimal de projet sandbox pour le pack nex_agent_sandbox.

Copier ce dossier dans data/custom_nodes/nex_agent_sandbox/example/ et copier
web/index.js vers data/custom_nodes/nex_agent_sandbox/web/example/index.js,
puis activer le pack nex_agent_sandbox dans le Custom Nodes Manager et
redémarrer SpaghUI.
"""
from nodes import Node


def process(params, *linked, node_context=None):
    return {"out": "ok"}


NODE = Node(
    "Sandbox Example", "◇", "Sandbox", process,
    outputs=(("out", "Out"),),
    output_types={"out": "text"},
    description="Exemple de projet sandbox validable et testable dans SpaghUI.",
)
WEB_MODULES = {"sandbox_example": "example/index.js"}
NODES = {"sandbox_example": NODE}
