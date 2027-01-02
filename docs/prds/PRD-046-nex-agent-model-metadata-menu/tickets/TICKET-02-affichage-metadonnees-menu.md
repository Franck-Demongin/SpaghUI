# TICKET-02 — Menu : composer et afficher toutes les métadonnées disponibles

- PRD : PRD-046-nex-agent-model-metadata-menu
- Statut : validé
- Dépend de : TICKET-01
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : PRD-046 validé le 2027-01-02 (mode super autonome).

## Objectif (atomique)

Afficher dans chaque ligne de modèle du menu providers/models l'ensemble des
métadonnées disponibles (`ctx`, paramètres, quantification, taille) dans un
ordre déterministe, sans champ ni séparateur orphelin.

## Périmètre

- `custom_packs/nex/web/nex_agent/selection-bar.js` (`modelMetaText`,
  helpers de formatage, conservation des alias de champs historiques).
- `custom_packs/tests/nex_agent_selection_bar_check.mjs` et tests statiques
  `test_nex_agent_ui_selection_bar.py`.

Hors périmètre : backend (T01), recherche/header (PRD-047), refonte du menu
ou des badges.

## Plan d'attaque

- Contexte / faits observés : `formatSize()` retourne un seul champ
  (bytes > parameters > quant) ; `modelMetaText()` ne compose donc jamais
  contexte + params + quant + taille.
- Étapes :
  1. Extraire des helpers de formatage indépendants (`formatBytes`,
     `formatParameters`, `formatQuantization`) et composer les parties dans
     l'ordre validé (`ctx`, `parameters`, `quantization`, taille), en gardant
     les noms de champs legacy.
  2. Conserver `modelText`/erreurs/états et la logique d'accessibilité.
  3. Mettre à jour le check headless : modèle complet (ordre et séparateurs),
     modèle avec contexte seul (PolyStrata/OpenCode), modèle vide (pas de
     `.nxa-model-meta`), non-régression colonnes/clics/capacités/pending.
- Vérification prévue (commandes exactes) :
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_selection_bar.py'`
  `node --check custom_packs/nex/web/nex_agent/selection-bar.js`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_design_tokens.py'` (si CSS touché)
  `.venv/bin/python scripts/check_status.py`

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur le 2027-01-02.
- [x] Un modèle Ollama complet affiche contexte, paramètres, quantification et
      taille ; un modèle sans ces champs n'affiche aucun séparateur ni ligne
      vide ; les payloads partiels restent lisibles.
- [x] Tests headless et statiques mis à jour, non-régression menu vérifiée.
- [x] Gate ciblée du ticket au vert : commandes exactes ci-dessus.
- [x] Commit atomique référencé `[PRD-046/TICKET-02]`.

## Notes / décisions

- Exécuté le 2027-01-02 : `selection-bar.js` remplace `formatSize()` par
  `formatBytes`/`formatParameters`/`formatQuantization` et compose
  `ctx · parameters · quantization · taille` puis erreur/état ; champs absents
  omis sans séparateur ; alias legacy conservés. Check headless étendu
  (Gemma complet `ctx 131k · 39.8B · Q4_K_M · 22.5 GB`, modèle partiel
  `ctx 33k · 35B · unloaded`, modèle en échec `boom`) ; tests sélection et
  design tokens OK ; `check_status.py` OK. Ajustement IRL 2027-01-02 : l'état
  par défaut `unknown` est masqué dans la ligne de métadonnées (seuls
  `failed`/`loading`/`unloaded`/`unverified` restent affichés) ; assertion
  headless ajoutée (`ctx 66k` sans `unknown`).
