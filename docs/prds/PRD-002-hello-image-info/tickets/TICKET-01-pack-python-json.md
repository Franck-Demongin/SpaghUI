# TICKET-01 — Pack Python Hello Image Info + JSON

- PRD : PRD-002-hello-image-info
- Statut : validé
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

- [x] PRD parent validé par l'utilisateur le 2026-12-23 (tickets + mode autonomie).
- [x] Nœud exporté et `NODE.describe()` valide (ports/types/fields/outputs).
- [x] JSON complet et sérialisable, métadonnées invalides gérées sans crash.
- [x] Test unitaire dédié au vert (5 tests) ; `unittest` cœur 43/43 inchangé.
- [x] Aucune modification hors `custom_packs/` (et docs de suivi) ; commit
      atomique sur `main`.

## Notes / décisions

- Implémenté dans `custom_packs/hello_image_info/__init__.py` + tests
  `custom_packs/tests/test_hello_image_info.py` (5 tests). `preserve_mode` et
  `preserve_color_model` activés pour conserver le mode/canaux réels de l'image.
  `node_context.save({"image_info": info})` pour l'UI.
- Test : `.venv/bin/python -m unittest discover -s custom_packs/tests` → 5 OK.
  `unittest` cœur 43/43 OK. Un premier jet du test attendait une liste au lieu
  d'un tuple pour `description["outputs"]` : corrigé avant commit.
