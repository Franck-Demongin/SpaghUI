# TICKET-01 — Pack Python Hello Image Info + JSON

- PRD : PRD-002-hello-image-info
- Statut : à faire
- Dépend de : —
- Dernière maj : 2026-12-23

> **Prérequis (C-003)** : ne pas exécuter ce ticket (statut `en cours`, code,
> commit) avant que le PRD-002 soit passé à `validé` par accord explicite de
> l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

Le pack `custom_packs/hello_image_info/__init__.py` expose un nœud
`hello_image_info` qui prend une image PIL (et une métadonnée texte optionnelle)
et retourne un JSON texte décrivant dimensions, mode, canaux, alpha, stats par
canal, ICC, `image.info` sanitisé et métadonnées parsées, avec test unitaire.

## Périmètre

- `custom_packs/hello_image_info/__init__.py` : `NODE` (`Node(...)`), `process`,
  sanitisation JSON, `uses_node_context=True`.
- `custom_packs/tests/test_hello_image_info.py` : tests unitaires stdlib
  (image PIL générée, metadata valide/absente/invalide, alpha).
- `custom_packs/hello_image_info/README.md` (ou partie T02) : contrat du nœud.

Hors périmètre : UI web (T02), copie runtime/activation, code cœur, route HTTP.

## Plan d'attaque

- Définir `process(params, image, metadata=None, *, node_context=None)` :
  validation `isinstance(image, Image.Image)` ; calcul des champs JSON ;
  sanitisation récursive des valeurs (`bytes` → `{"bytes", "sha256"}`,
  tuples/listes, types simples, autres → `str` tronqué) ; parsing JSON de
  `metadata` (objet/liste accepté ; erreur capturée dans `metadata_error`) ;
  sauvegarde `node_context.save({"image_info": info})` si contexte présent ;
  retour `json.dumps(info, ensure_ascii=False, indent=2)`.
- `NODE = Node("Hello Image Info", "ℹ", "Test", process,
  ports=(("image","Image"), ("metadata","Metadata (optional)")),
  port_types={"image":"image","metadata":"text"},
  optional_ports=frozenset({"metadata"}),
  outputs=(("out","Info JSON"),), output_types={"out":"text"},
  uses_node_context=True, description=...)`.
- Vérification prévue : tests unitaires qui échouent si champs manquants/mauvais
  types/JSON invalide non géré ; import du pack et `NODE.describe()`.

## Critères d'acceptation

- [ ] PRD parent validé par l'utilisateur (date) avant exécution.
- [ ] Nœud exporté et `NODE.describe()` valide (ports/types/fields/outputs).
- [ ] JSON complet et sérialisable, métadonnées invalides gérées sans crash.
- [ ] Test unitaire dédié au vert ; `unittest` cœur 43/43 inchangé.
- [ ] Aucune modification hors `custom_packs/` (et docs de suivi) ; commit
      atomique sur `main`.

## Notes / décisions

À remplir à l'exécution.
