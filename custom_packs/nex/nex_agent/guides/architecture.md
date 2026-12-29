# Architecture SpaghUI pour l'agent Code

## Vue d'ensemble

- SpaghUI est une application locale : serveur HTTP Python (`ThreadingHTTPServer`,
  bibliothèque standard) + éditeur web vanilla dans `spaghui_app/web/` (pas de
  build Node, pas de framework front).
- Un workflow est un graphe JSON d'onglets contenant des nœuds. Chaque nœud a un
  type, des champs (`fields`), des ports d'entrée et des sorties. Le moteur
  exécute `process(params, *linked, node_context=None)` dans l'ordre des ports
  déclarés ; `linked` contient les valeurs des ports (dans l'ordre de
  déclaration, `None`/vide pour un port optionnel non branché). Le retour est un
  dict dont les clés correspondent aux sorties du nœud.
- Les nœuds cœur vivent dans `nodes/` et `spaghui_app/`. **Ne jamais modifier le
  cœur dans l'atelier Code** sans demande utilisateur explicite et séparée.

## Packs et découverte

- Les custom nodes sont chargés depuis `data/custom_nodes/<pack>/` uniquement :
  le `CustomNodesManager` scanne les enfants **directs** de `data/custom_nodes`
  qui contiennent un `__init__.py` racine. Un sous-dossier imbriqué n'est pas
  découvert tout seul.
- Le pack racine exporte `NODES` (dict `kind -> Node`) ou `NODE`, et
  optionnellement `WEB_MODULES`, `EDITOR_INPUTS`, `ROUTES`.
- L'activation se fait dans le Custom Nodes Manager (`enabled` dans
  `data/custom_nodes_manager.json`) et **le code n'est chargé qu'au redémarrage
  de SpaghUI**. Un pack désactivé n'apparaît pas dans la bibliothèque de nœuds.
- Le code des custom nodes s'exécute **dans le processus SpaghUI**, sans
  sandbox OS : toute activation est un choix explicite de l'utilisateur.

## Pack sandbox de l'atelier Code

- Tous les nodes en cours vivent dans un pack commun :
  `data/custom_nodes/nex_agent_sandbox/`, à activer **une seule fois** dans le
  Manager puis à recharger par redémarrage.
- Structure d'un projet sandbox :
  - `nex_agent_sandbox/<projet>/__init__.py` : code du projet, exporte `NODES`
    avec des identifiants préfixés `sandbox_` ;
  - `nex_agent_sandbox/web/<projet>/index.js` : panneau web optionnel ;
  - `nex_agent_sandbox/__init__.py` : agrégateur racine qui importe les
    sous-dossiers projets et fusionne `NODES`, `WEB_MODULES`, `EDITOR_INPUTS`,
    `ROUTES` ;
  - marqueur racine `.nex_agent_sandbox.json`.
- L'agrégateur ignore `web`, `tests`, les caches et les dossiers cachés. Un
  projet qui échoue à l'import est signalé au démarrage sans bloquer les autres.
- L'explorateur de l'atelier Code présente la liste des sous-projets sandbox et
  le contenu de chaque projet (le dossier `web/` du projet est affiché comme un
  dossier virtuel pointant vers `nex_agent_sandbox/web/<projet>/`).
- `custom_packs/` est la source de développement du fork, absente en production :
  ne jamais écrire dedans.

## Cycle de travail recommandé

1. Lire `read_guide("policies")`, puis `read_guide("node-api")` et
   `read_guide("web-panel")` avant d'écrire du code.
2. Écrire le projet dans `nex_agent_sandbox/<projet>/` (et son panneau dans
   `nex_agent_sandbox/web/<projet>/`) après approbation HITL.
3. Valider avec `validate_sandbox_node` (sous-processus borné, sans charger le
   code dans SpaghUI).
4. Demander à l'utilisateur d'activer le pack `nex_agent_sandbox` s'il ne
   l'est pas, puis de redémarrer SpaghUI pour tester le nœud.
