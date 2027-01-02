# TICKET-01 — Adaptateurs : exposer les métadonnées Ollama/PolyStrata/OpenCode

- PRD : PRD-046-nex-agent-model-metadata-menu
- Statut : à faire
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter avant que PRD-046 soit `validé`.

## Objectif (atomique)

Enrichir `ModelDescriptor` et les adaptateurs Ollama, PolyStrata et
OpenCode/`opencode-go` pour exposer les métadonnées structurées réellement
fournies par leurs API (`size_bytes`, `parameters`, `quantization`,
`context_window`, `label`/`name`), sans régression d'inventaire ni de
capacités.

## Périmètre

- `custom_packs/nex/nex_agent/providers/adapters.py` : `ModelDescriptor`
  (champs optionnels additifs + `as_dict()`), `OllamaNativeAdapter.list_models`
  (+ repli `/api/show` borné), `PolystrataAdapter.list_models` (`context_tokens`
  + profil `source_config`), `OpencodeAdapter` (`_opencode_console_key`
  fallback `opencode`, `_opencode_entry` `limit.context`, parseur fallback
  `/v1/models` avec caps/name/contexte), cohérence `probe_context`.
- Tests pack des providers/capacités/contexte/routes/cache concernés.

Hors périmètre : UI du menu (T02), PRD-047, nouveaux endpoints, parsing
heuristique de noms de fichiers, changement de priorité config/éligibilité,
schéma de session.

## Plan d'attaque

- Contexte / faits observés : `/api/tags` Ollama contient `size`,
  `details.parameter_size`, `details.quantization_level`,
  `details.context_length` ; `/api/show` contient `model_info.*.context_length`,
  `details`, `parameters`. `strata models list --output json` contient
  `context_tokens`, `source_config` ; le profil JSON contient
  `display_name`, `model_name`, `args` (`--model`, `--max-context`). La console
  OpenCode renvoie `opencode.models` avec `limit.context` ; `/go/openai/v1/models`
  renvoie aussi `limit.context`, `capabilities`, `modalities`, `name`.
- Étapes :
  1. Ajouter les champs optionnels au dataclass et à `as_dict()` (ne rien
     retirer ; tester l'additivité et les valeurs absentes).
  2. Ollama : mapper les champs `/api/tags` ; si contexte/params/quant manquent,
     un appel `/api/show` par modèle manquant avec timeout court (erreur
     ignorée) ; `base.context_window` config prioritaire.
  3. PolyStrata : parser `context_tokens` et le profil `source_config` une
     seule fois par entrée (lecture best-effort) pour `label` et repli
     `--max-context` ; ne pas lire les fichiers GGUF ni deviner params/quant.
  4. OpenCode : résoudre `opencode-go` puis `opencode` ; parser
     `limit.context` et caps/name dans `_opencode_entry` et le chemin
     fallback `/v1/models` ; vérifier `probe_context` (`limit.context` déjà
     géré par `parse_models_entry_context`).
  5. Ajouter/mettre à jour les fixtures et tests ciblés.
- Vérification prévue (commandes exactes) :
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_providers.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_provider_capabilities.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_context_capacity.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_routes.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_inventory_cache.py'`
  `.venv/bin/python scripts/check_status.py`

## Critères d'acceptation

- [ ] PRD parent validé par l'utilisateur (date) avant exécution.
- [ ] `ModelDescriptor.as_dict()` expose les nouveaux champs optionnels sans
      casser les clés existantes ; `capabilities.context_window` reste
      prioritaire sur la sonde.
- [ ] Ollama remonte `size_bytes`, `parameters`, `quantization`, contexte
      sondé ; PolyStrata remonte contexte + libellé ; OpenCode/`opencode-go`
      remonte `label`/`name` + contexte (`limit.context`) via console ou
      fallback `/v1/models`.
- [ ] Les tests fixtures couvrent chaque source, les champs absents et les
      erreurs de sonde ; non-régression filtres/thinking/vision/config.
- [ ] Gate ciblée du ticket au vert : commandes exactes ci-dessus.
- [ ] Tests ajoutés/mis à jour ; traces mises à jour (`STATUS.md`, PRD,
      `CHANGELOG.md` si notable).
- [ ] Commit atomique référencé `[PRD-046/TICKET-01]`.

## Notes / décisions

- À compléter à l'exécution.
