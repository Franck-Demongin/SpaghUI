# TICKET-02 — Découverte Basalt et résolution modèle → config

- PRD : `PRD-027-nex-agent-provider-inventory`
- Statut : à faire
- Dépend de : T01
- Dernière maj : 2026-12-31

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-027 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Découvrir les modèles Basalt depuis les fichiers de config (`spec.config` et
`<directory>/configs/`) et résoudre le lancement managé vers la config qui
déclare le modèle demandé.

## Périmètre

- `providers/resources.py` : parseur de configs Basalt JSON (mono/multi-modèles)
  extrayant `alias`, fichier modèle, `max-context`, `vision` et options utiles ;
  ignorer `*.totals.json` et fichiers non-config ; résolution
  `basalt_config_for_model(spec, model)` ; `basalt_launch_command()` utilise la
  config résolue, `spec.config` en défaut/fallback, erreur explicite si modèle
  absent des configs parsables (sauf `command` personnalisé ou mode sans config
  parsable : comportement historique conservé).
- `providers/adapters.py` (`BasaltAdapter.list_models/_offline_models`) :
  inventaire union `/v1/models` + configs découvertes, déduplication par
  identifiant, provenance (chemin config/fichier modèle), alias vs nom de
  fichier ; serveur injoignable = inventaire dégradé marqué (T01), jamais un
  succès silencieux ; modèles déclarés `spec.models` conservés.
- Aucun nouveau champ obligatoire dans `settings.toml` ; `config` existant reste
  accepté ; découverte par défaut `<directory>/configs`.
- Tests : configs qwen/muse réelles en fixtures, multi-modèles, alias,
  `*.totals.json` ignoré, JSON invalide/absent, config sans `models`, serveur
  en ligne/hors ligne, résolution de lancement par alias/fichier, `command`
  prioritaire.
- Documentation : README `nex_agent` (découverte/alias/résolution), note de
  compatibilité PRD-012.

Hors périmètre : capacités par modèle v0.12 (T03), machine d'état/bascule à
chaud (PRD-028), UI provenance (PRD-028).

## Plan d'attaque

- Contexte / faits observés : ETUDE-005 F-01/F-02/F-12 ; `adapters.py:463-470,
  541-559` ; `resources.py:249-278` ; `~/Dev/Basalt/configs/muse-stq30.json`
  (alias `muse-stq30`) et `muse-stq30.totals.json` (piège à ignorer).
- Étapes : parseur + tests fixtures → résolveur modèle/config → branchement
  inventaire Basalt (union/dédup/provenance/dégradé) → branchement lancement →
  docs/tests.
- Vérification prévue : tests unitaires sans GPU ; test qui échoue si
  `muse-stq30.json` est ignoré ou si `totals` est pris pour une config ; test
  lancement qui vérifie `--config` choisi selon le modèle ; recette IRL Basalt
  v0.12 bornée en T06.

## Critères d'acceptation

- [ ] PRD-027 validé par l'utilisateur (date) avant exécution.
- [ ] `muse-stq30` (et les modèles des configs découvertes) apparaît dans
      l'inventaire Basalt sans éditer `settings.toml`.
- [ ] Les fichiers `*.totals.json`/non-config sont ignorés proprement.
- [ ] Le lancement managé choisit la config correspondant au modèle ; `config`
      reste le fallback et `command` prioritaire ; erreur explicite si aucun
      modèle ne correspond.
- [ ] Inventaire dégradé hors ligne marqué (source/état/warning) ; aucun
      fallback silencieux ; comportement v0.11 sans config parsable préservé.
- [ ] Tests ajoutés/mis à jour ; gates projet au vert.
- [ ] Documentation mise à jour ; traces `STATUS.md`/PRD/`CHANGELOG.md`.
- [ ] Commit atomique référencé `[PRD-027/TICKET-02]`.

## Notes / décisions

- Format/config exacts à supporter (version 2 Basalt, multi-modèles) à figer
  dans les fixtures de test à partir des JSON locaux observés.
- Conserver la sélection hors ligne (pas de régression) mais avec marquage
  dégradé ; ne pas promettre qu'un modèle d'une autre config est servi par un
  serveur déjà lancé (traité en PRD-028).
