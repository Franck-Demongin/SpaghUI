"""Exemple minimal de projet sandbox pour l'atelier Code.

Copier ce dossier dans data/custom_nodes/<projet>/ (il contient déjà le
marqueur .nex_agent_sandbox.json) puis activer le pack dans le Custom Nodes
Manager et redémarrer SpaghUI pour tester le node.
"""
from nodes import Node


def process(params, *linked, node_context=None):
    return {"out": "ok"}


NODE = Node(
    "nexExample", "◇", "nex", process,
    outputs=(("out", "Out"),),
    output_types={"out": "text"},
    description="Exemple de projet sandbox validable et testable dans SpaghUI.",
)
WEB_MODULES = {"nex_example": "panel.js"}
NODES = {"nex_example": NODE}
