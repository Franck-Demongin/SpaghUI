"""Exemple minimal de brouillon de custom node pour l'atelier Code.

Copier ce dossier dans data/custom_nodes/nex_agent_sandbox/projects/<pack>/
(nouveau dossier, sans __init__.py à la racine du sandbox) puis demander à
l'agent Code de le valider. Le CustomNodesManager ignore le sandbox.
"""
from nodes import Node


def process(params, *linked, node_context=None):
    return {"out": "ok"}


NODE = Node(
    "nexExample", "◇", "nex", process,
    outputs=(("out", "Out"),),
    output_types={"out": "text"},
    description="Exemple de brouillon validable dans le sandbox nexAgent Code.",
)
WEB_MODULES = {"nex_example": "panel.js"}
