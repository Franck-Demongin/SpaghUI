# custom_packs — custom nodes du fork local

Chaque pack de nœuds natifs SpaghUI du fork est un **petit projet autonome**
dans son propre dossier `custom_packs/<pack>/`. Sa documentation vit avec son
code : le `README.md` du pack est la **source de vérité** (usage, contrat des
nœuds, installation runtime, limites).

> **Hors PR amont** : ces packs appartiennent au fork local (`main`), jamais à
> une branche/PR destinée à `orion4d/SpaghUI`. Ils ne modifient pas le code cœur
> et ne changent pas `VERSION` (qui reste celle de l'amont).

## Packs

| Pack | Nœuds | Documentation |
|---|---|---|
| `nex` | `nex_loader` (« nexLoader ») — chargement d'image, `source` modifiable via MCP, masque alpha | [`nex/README.md`](nex/README.md) |

## Convention d'un pack

- **Préfixe** : tous les types de nœuds d'un pack commencent par `<pack>_`
  (ex. `nex_loader`) pour rester groupés dans le Custom Nodes Manager ; les
  futurs nœuds maison vont dans `nex` avec le préfixe `nex_`.
- **Structure** : `custom_packs/<pack>/__init__.py` (exporte `NODES` ou `NODE`
  et éventuellement `WEB_MODULES`), `custom_packs/<pack>/README.md`, et
  `custom_packs/<pack>/web/` pour le panneau web du nœud s'il y en a un.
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
