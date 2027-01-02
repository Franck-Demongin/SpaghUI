# `web/shared/` — modules pack-level

Ce dossier ne contient que des modules **partagés entre plusieurs nœuds du pack
`nex`** (`nex_agent`, `nex_loader`, futurs nœuds) :

- `icons.js` : helper du pack d'icônes (`iconSvg`, `iconEl`, `iconUrl`,
  `ensureIconStyles`), utilisé par `nex_agent` et `nex_loader` ;
- `render-source.js` : import/récupération de rendus, utilisé par `nex_agent`
  et `nex_loader`.

Règle d'organisation (PRD-037) : les composants spécifiques à un nœud vivent
dans le dossier de ce nœud (`web/nex_agent/`, `web/nex_agent/shared/` pour le
partage interne au nœud, `web/nex_loader/`, etc.). Dès qu'un composant devient
utile à plusieurs nœuds, il migre dans `web/shared/`. Les tests
`test_nex_web_structure.py` vérifient cette frontière et la résolution des
imports relatifs.
