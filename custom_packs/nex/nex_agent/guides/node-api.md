# Contrat d'un custom node SpaghUI

## Exports d'un projet sandbox

Dans `nex_agent_sandbox/<projet>/__init__.py` :

- définir un `Node` et exporter `NODES = {"sandbox_<slug>": NODE}` ;
- l'identifiant (`kind`) doit être `snake_case`, préfixé **`sandbox_`** et
  unique dans tout le catalogue ; 48 caractères maximum ;
- le nom affiché (`Node.name`) est lisible (ex. `"Sandbox Switcher"`), la
  catégorie conseillée est `"Sandbox"` ;
- exporter éventuellement `WEB_MODULES = {"sandbox_<slug>": "<projet>/index.js"}`
  (chemin relatif à `nex_agent_sandbox/web/`), `EDITOR_INPUTS`, `ROUTES`.

## Node

```python
from nodes import Node

def process(params, *linked, node_context=None):
    name = params.get("name", "")
    if not isinstance(name, str):
        raise ValueError("name must be a string")
    return {"out": name.strip()}

NODE = Node(
    "Sandbox Example", "◇", "Sandbox", process,
    ports=(("input", "Entrée"),),
    port_types={"input": "text"},
    optional_ports=frozenset({"input"}),
    outputs=(("out", "Sortie"),),
    output_types={"out": "text"},
    fields={
        "name": {"kind": "text", "label": "Nom", "default": "World", "maximumLength": 64},
    },
    description="Exemple de node sandbox.",
)
NODES = {"sandbox_example": NODE}
```

- `params` : dict des champs résolus par le workflow (valeurs par défaut des
  champs si absents).
- `*linked` : valeurs des ports d'entrée dans l'ordre de `ports` ; un port
  optionnel non branché vaut `None` (ou vide selon le type). Ne pas supposer
  qu'un port est relié sans vérifier.
- `node_context=None` : si `uses_node_context=True`, `node_context.save(dict)`
  stocke un petit état UI (visible via `context.getEditorState()` côté panneau).
- Retour : dict aligné sur `outputs` ; les images sont des `PIL.Image`, les
  types texte/nombre/booléen/couleur sont des valeurs Python natives.
- Erreurs : lever `ValueError` avec un message clair. `process` doit être
  déterministe et ne pas appeler de LLM/réseau sauf nœud agentique explicite.
- Ne pas utiliser de chemins absolus machine, de secrets ni d'accès hors des
  chemins autorisés.

## Types de champs autorisés

`text`, `number`, `select`, `boolean`, `color` (pas `bool` ni `booléen`).
Un champ `select` utilise `options: [[valeur, "Libellé"], ...]`.

## Types de ports/sorties usuels

`image`, `text`, `number`, `boolean`, `color`, `any` (selon les définitions
cœur existantes). Pour plusieurs ports : `ports=(("a", "A"), ("b", "B"))`,
`port_types={"a": "image", "b": "image"}`,
`optional_ports=frozenset({"a", "b"})`.

## Bonnes pratiques

- Préfixer tous les kinds sandbox par `sandbox_` ; ne jamais réutiliser un kind
  existant (`nex_*`, nœuds cœur).
- Valider les paramètres et renvoyer des erreurs courtes et actionnables.
- Tester la logique via `validate_sandbox_node` après chaque modification.
