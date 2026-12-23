# Hello Image Info — custom node pack (SpaghUI, fork local)

Node pack natif SpaghUI de test (`hello_image_info`) : prend une image en entrée,
affiche ses informations dans le nœud et émet le tout en JSON texte.

> Pack **local au fork** : source versionnée dans `custom_packs/hello_image_info/`
> sur `main`, jamais inclus dans une PR amont. Aucune modification du code cœur.

## Contenu

- `__init__.py` : `NODE` (`hello_image_info`) + `WEB_MODULES`.
- `web/index.js` : panneau dans le nœud (infos clés + JSON scrollable).
- Entrées : `image` (obligatoire) ; `metadata` (optionnel, texte — connecter
  `out_metadata` de **Load Image** pour les EXIF/ICC/texte d'origine).
- Sortie : `out` (texte) = JSON indenté : dimensions, pixels, mégapixels, ratio,
  mode, canaux, alpha min/max, stats par canal (`min`/`max`/`mean`), ICC
  (`present`/`bytes`/`sha256`), `image.info` sanitisé, métadonnées JSON parsées,
  `metadata_error` si le JSON est invalide.

## Installation locale (runtime ignoré par git)

Le Custom Nodes Manager lit `data/custom_nodes/<pack>/`. Copier la source suivie
vers le runtime puis redémarrer SpaghUI :

```bash
cd /home/franck/Dev/SpaghUI
rm -rf data/custom_nodes/hello_image_info
cp -r custom_packs/hello_image_info data/custom_nodes/hello_image_info
```

Activer ensuite le pack dans **Custom Nodes Manager → Installed** (bouton
Enable ; un redémarrage est requis), ou écrire `data/custom_nodes_manager.json` :

```json
{"safeMode": false, "enabled": ["hello_image_info"], "pendingUninstall": []}
```

Vérifier au démarrage : `[Custom Nodes] hello_image_info ... [OK]`.

## Utilisation / test IRL

1. Charger une image dans **Load Image** (format supporté PNG/JPEG/WebP/TIFF/…).
2. Ajouter **Hello Image Info** ; connecter `Load Image.out` → `image` et
   `Load Image.out_metadata` → `metadata` (optionnel).
3. Connecter éventuellement `out` → **Show Text**.
4. Lancer le workflow : le panneau du nœud affiche dimensions/mode/alpha/ICC/
   métadonnées + JSON ; la sortie `out` contient le JSON complet.

## Tests

```bash
.venv/bin/python -m unittest discover -s custom_packs/tests
```
