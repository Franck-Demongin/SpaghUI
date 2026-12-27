# TICKET-04 — Profils de prompts et injection dans un nœud

- PRD : PRD-007-nex-agent-poc
- Statut : validé
- Dépend de : TICKET-03
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation explicite
> du PRD-007 par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

L'agent applique deux profils de prompts (`text` libre, `ideogram46_json`
validé) et peut écrire le prompt obtenu dans le champ d'un nœud de l'onglet
actif via le bridge éditeur, avec repli copie.

## Périmètre

- `custom_packs/nex/agent/prompts.py` : définition des profils (`text`,
  `ideogram46_json`), instruction de génération, validation de sortie avant
  usage (JSON strict Ideogram 4.6 : parsing d'objet(s) JSON, schéma
  `high_level_description` / `compositional_deconstruction` / `elements`,
  édition si applicable — calqué sur
  `spaghui_app/diffusion/ideogram46/magic_prompt.py`, sans importer le cœur).
- Route/action `Apply to node` : découverte de l'onglet actif et des champs
  texte éditables via le bridge éditeur (`action` `inspect_tab`), puis
  écriture via `edit_tab` (révision + `undo_edit` conservé) ; repli copie
  presse-papiers / affichage si bridge indisponible (MCP Live désactivé,
  aucun éditeur, erreur) ; jamais de suppression/écrasement hors champ choisi.
- UI : sélecteur de profil dans la modale (T03), bouton « Apply to node » avec
  choix du nœud/champ et aperçu/validation.
- Tests sans réseau/GPU : `custom_packs/tests/test_nex_agent_prompts.py`
  (validation des profils et sorties ; client bridge mocké : succès, révision
  obsolète, MCP désactivé → repli).

Hors périmètre : profil FIBO VGL, outils MCP complets (run/inspect/status),
édition hors champs texte, écriture de workflows sauvegardés.

## Plan d'attaque

- Contexte / faits observés :
  - `spaghui_app/mcp_editor.py` : `PREFIX = "/api/mcp/editor/"`, actions
    `list_tabs`, `inspect_tab`, `edit_tab`, `undo_edit` ; `command` exige une
    requête locale sans `Origin` + en-tête `X-SpaghUI-Editor: 1` (comme
    `mcp_server.py`) ; l'éditeur doit être ouvert et « MCP Live » actif.
  - `spaghui_app/web/mcp-live.js` : `inspect_tab` expose les nœuds/champs
    modifiables ; `edit_tab` prend des opérations + `revision` et alimente
    l'undo.
  - `magic_prompt.py` (`parse_object`, `brief_text`, `clean_caption`,
    `json_objects`) et `brain/notes/fibo2-prompt-vgl.md` pour les formats.
  - Les routes pack ne connaissent pas leur port par défaut : vérifier
    comment obtenir l'adresse locale du serveur (constante/launcher ou
    paramètre de requête validé) avant d'implémenter le client bridge.
- Étapes :
  1. Définir les profils (id, cible, system/instruction, validateur) et les
     exposer dans la modale ; la réponse assistant peut être affichée en
     texte et/ou JSON formaté.
  2. Valider strictement avant toute injection (Ideogram 4.6 : objet JSON
     complet, champs requis, types ; message d'erreur explicite sinon).
  3. Implémenter un petit client bridge côté pack (urllib localhost, timeout
     court, sans exposer de secret) : lister onglets/nœuds, résoudre
     nœud/champ, envoyer l'opération `edit_tab` avec la révision courante ;
     en cas d'échec, ne pas modifier le document et proposer la copie.
  4. UI : bouton d'injection avec sélection du nœud/champ compatible et
     confirmation/aperçu ; message de succès indiquant l'undo disponible.
  5. Tests : validateurs des deux profils (cas valides/invalides, JSON
     tronqué, champs manquants) ; client bridge mocké (succès, 409 révision,
     MCP désactivé) ; route d'injection.
- Vérification prévue : tests pack ciblés + suite complète ; vérification
  IRL de l'injection avec undo en T05 (ou dès que le runtime est à jour).

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur (2026-12-27) avant exécution.
- [x] Profils `text` et `ideogram46_json` disponibles et validés côté pack.
- [x] « Apply to node » écrit dans le champ choisi via `edit_tab` (undo
      disponible) ou bascule en copie sans modifier le graphe.
- [x] Aucune écriture en cas de JSON invalide ou de révision obsolète.
- [x] Tests sans réseau/GPU ajoutés et verts ; gates pack + cœur au vert.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit atomique
      `[PRD-007/TICKET-04]`.

## Notes / décisions

- `custom_packs/nex/agent/prompts.py` : profils `text` et `ideogram46_json`
  (`system_prompt_for` utilisé par les tours), validation stricte du JSON
  Ideogram 4.6 (parsing d'objets complets, schéma
  `high_level_description`/`compositional_deconstruction`/`elements`,
  normalisation compacte, rejet des formes invalides) sans importer le cœur.
- `custom_packs/nex/agent/bridge.py` : client local du bridge éditeur
  (`POST /api/mcp/editor/command` sans `Origin`, en-tête
  `X-SpaghUI-Editor: 1`, port lu dans `data/server.json`, repli 8189) ;
  `editable_targets` liste les champs texte éditables de l'onglet actif
  (hors `nex_agent` et champs internes) ; `apply_prompt` écrit via `edit_tab`
  (`op: set`, révision courante, `cluster_path`) ; erreurs 403/409 mappées en
  messages explicites.
- Routes `GET /api/nex_agent/targets` et `POST /api/nex_agent/apply`
  (validation du profil avant tout appel bridge, aucune écriture si invalide).
- UI modale : sélection du champ cible, boutons « Apply to node »,
  « Copy prompt » (repli), « Refresh targets ».
- Tests : `custom_packs/tests/test_nex_agent_prompts.py` (16 tests) ; pack
  84/84 ; JS validé `node --input-type=module --check`.
- Validation IRL de l'injection + undo prévue en T05 (nécessite MCP Live et
  un éditeur ouvert).
