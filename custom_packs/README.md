# custom_packs — custom nodes du fork local

Chaque pack de nœuds natifs SpaghUI du fork est un **petit projet autonome**
dans son propre dossier `custom_packs/<pack>/`. Sa documentation vit avec son
code : le `README.md` du pack est la **source de vérité** (usage, contrat des
nœuds, installation runtime, limites).

> **Hors PR amont** : ces packs appartiennent au fork local (`main`), jamais à
> une branche/PR destinée à `orion4d/SpaghUI`. Ils ne modifient pas le code cœur
> et ne changent pas `VERSION` (qui reste celle de l'amont).

## Vocabulaire : pack, dossier, node

- **Pack** = un *package* de nœuds, dossier unique qui regroupe tous ceux d'un
  même projet. Pour nous : pack **`nex`**. C'est ce nom qui apparaît dans le
  Custom Nodes Manager comme pack activable/désactivable.
- **Chemins** : source suivie `custom_packs/nex/`, copie runtime
  `data/custom_nodes/nex/`. Le cœur ne charge **que** `data/custom_nodes/<pack>/`
  (`spaghui_app/custom_nodes_manager.py` scanne ce dossier, nom de dossier
  `[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,127}`) : un dossier `data/nex/` ne serait pas
  vu. La copie runtime est jetable, la source fait foi.
- **Node (type)** = identifiant technique unique dans le catalogue, en
  `snake_case` comme les nœuds cœur (`load_diffusion_model`, `source`…) :
  `nex_loader` (`[a-zA-Z0-9_-]{1,48}`). Préfixe `nex_` obligatoire pour tous les
  nœuds du pack.
- **Nom affiché** = `Node.name`, visible dans l'éditeur : `nexLoader` (marque +
  fonction, camelCase). Le nom de dossier n'est pas un nom de nœud.
- **Plusieurs nœuds par pack** : `__init__.py` exporte `NODES = {"nex_loader":
  NODE, ...}` ; le pack `nex` contiendra tous les futurs nœuds `nex_*` sans
  changer de dossier ni d'activation. Chaque nœud vit dans son sous-dossier
  `custom_packs/nex/<type>/` (code `__init__.py` + `README.md`), son panneau
  dans `custom_packs/nex/web/<type>/index.js` et `WEB_MODULES` mappe
  `type → "<type>/index.js"`.

## Packs

| Pack | Nœuds | Documentation |
|---|---|---|
| `nex` | `nex_loader` (« nexLoader ») — chargement d'image MCP + masque ; `nex_ksampler` (« nexKSampler ») — KSampler + Krea 2 FP8 scaled ; `nex_agent` (« nexAgent ») — ateliers Prompt/Code, chat multi-providers, outils/HITL, prompts/injection, garde-fous VRAM | [`nex/README.md`](nex/README.md) |

## Convention d'un pack

- **Préfixe** : tous les types de nœuds d'un pack commencent par `<pack>_`
  (ex. `nex_loader`) pour rester groupés dans le Custom Nodes Manager ; les
  futurs nœuds maison vont dans `nex` avec le préfixe `nex_`.
- **Structure** : `custom_packs/<pack>/README.md` (vue du pack) et
  `custom_packs/<pack>/__init__.py` (agrégateur exportant `NODES` et
  `WEB_MODULES`) ; un sous-dossier par nœud
  `custom_packs/<pack>/<type>/__init__.py` + `README.md` (code + doc du nœud) ;
  panneau web dans `custom_packs/<pack>/web/<type>/index.js`.
- **Tests** : centralisés dans `custom_packs/tests/test_<pack>.py` (stdlib
  `unittest`, sans serveur quand c'est possible) :

  ```bash
  .venv/bin/python -m unittest discover -s custom_packs/tests
  ```

- **Sources suivies, runtime ignoré** : les sources vivent dans `custom_packs/`
  (versionnées dans git) ; l'exécution lit la copie dans
  `data/custom_nodes/<pack>/` (ignorée avec `data/`) et l'activation se fait
  dans `data/custom_nodes_manager.json` (`"enabled": ["<pack>"]`) ou via le
  Custom Nodes Manager, puis redémarrage :

  ```bash
  rm -rf data/custom_nodes/<pack>
  cp -r custom_packs/<pack> data/custom_nodes/<pack>
  ```

- **Documentation projet** : l'histoire (PRD, `CHANGELOG.md`, `STATUS.md`) et la
  connaissance durable (`brain/`) restent hors du pack ; seules les références
  d'usage du nœud vont dans son `README.md`.
