# PRD-017 — `nexAgent` : socle d'ateliers et outillage (v1)

- Référence : PRD-017
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : en cours — implémentation livrée, validation IRL en attente
- Date d'ouverture : 2026-12-29
- Validé par l'utilisateur le : 2026-12-29 (mode autonome activé)
- Branche : aucune PR — implémentation locale directe sur `main` (précédent pack
  `nex`)
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-017/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2026-12-29 ; tickets
> exécutés en mode autonome (consigne explicite), arrêt au dernier ticket et
> remise de la main pour validation IRL.

## 1. Contexte et objectif

`nexAgent` (`custom_packs/nex/nex_agent/`) est aujourd'hui un agent de chat
mono-rôle : amélioration de prompts, profils de sortie `text` /
`ideogram46_json` / `fibo2_vgl`, sessions, images/vision, fournisseurs
multi-kinds et garde-fous VRAM. Le transport providers sait déjà parser et
historiser les `tool_calls`, mais le runtime n'expose ni registre d'outils ni
boucle d'exécution.

Objectif : poser le socle de l'outillage agentique dans le **nœud unique
`nex_agent`**, avec des **ateliers en onglets complets** dans la même modale,
et livrer une première tranche verticale :
- **Atelier Prompt** : l'existant, conservé à l'identique (pas de changement de
  comportement en v1) ;
- **Atelier Code v1** : développement de custom nodes dans un sandbox, avec
  lecture/écriture de fichiers, HITL et validation compile/import.

Chaque atelier est une **entité indépendante** pour son état (sessions,
historique, tour/streaming, composer et bouton Envoyer/Arrêter, outils,
politique HITL, blacklist, audit, UI). Le socle ne mutualise que des briques de
code réutilisables (providers, moteur de boucle, outils fichiers, primitives
HITL, stockage, composants UI). En v1, provider/modèle/thinking restent communs
au-dessus des onglets ; des overrides par atelier pourront venir plus tard.

## 2. Périmètre

### Inclus

1. **Socle ateliers + sessions/tours isolés** (T01) :
   - identité d'atelier (`prompt`, `code`) portée par la session et par les
     endpoints/runtime ;
   - stockage des sessions par atelier (migration des anciennes sessions
     `nex_agent` dans l'espace `prompt`) ;
   - tours, streaming/polling, arrêt et événements scopés par atelier/session ;
   - contrat d'atelier côté serveur : métadonnées, prompt système, registre
     d'outils, politique d'approbation, schéma de session ;
   - audit des appels d'outils et approbations dans la session.
2. **Outillage commun** (T02) :
   - registre d'outils avec schémas JSON function-calling ;
   - boucle multi-tours bornée (~8 tours) : exécution des `tool_calls`, messages
     `tool`, erreurs renvoyées au modèle, arrêt/annulation respectés ;
   - tools fichiers v1 : `list_directory`, `read_text_file`, `search_files`,
     `write_text_file`, `edit_text_file` (bornes taille/binaires, écriture
     atomique, édition par motif unique) ;
   - HITL à 3 options pour les fichiers appartenant à l'agent : accepter
     ponctuellement / accepter et auto-valider pour la session (flag stocké,
     réinitialisé à chaque nouvelle session) / refuser ;
   - modification hors fichier possédé : Accepter ponctuellement / Refuser
     uniquement ;
   - en v1 **toute création/édition de fichier demande confirmation** ; le
     mécanisme `owned_paths` / `auto_approve_owned` est posé pour la v2 ;
   - blacklist de lecture par chemin canonique, motifs par défaut (secrets,
     clés, `.git`, `.venv`, caches, poids/binaires, sessions) + extension via
     `data/nex_agent/tools.toml` ; listing/recherche ignorent les entrées
     bloquées, lecture directe refusée explicitement ;
   - pas de shell, suppression, déplacement ni écriture dans `custom_packs/`.
3. **UI à onglets** (T03) :
   - shell de modale `nex_agent` avec barre d'onglets (Prompt, Code) ;
   - en-tête commun provider/modèle/thinking/sessions ;
   - état indépendant par onglet : sessions, messages, tour en cours, composer,
     bouton Envoyer/Arrêter (bouton de tour de chat, pas de run workflow),
     pièces jointes, approbations ;
   - onglet **Prompt** conservé à l'identique (profils de sortie, finalisation,
     Copier/Utiliser, images/vision, sessions `prompt` migrées) ;
   - affichage des appels/résultats d'outils et de la modale d'approbation.
4. **Atelier Code v1** (T04) :
   - onglet Code : workspace sandbox
     `data/custom_nodes/nex_agent_sandbox/` **sans `__init__.py` racine**
     (brouillons dans des sous-dossiers, ignoré par `CustomNodesManager`) ;
   - allowlist Code : outils fichiers + lecture du code cœur/exemples bornée
     par la blacklist ; écriture/édition dans le sandbox et ailleurs seulement
     après HITL ;
   - prompt système Code : API custom node SpaghUI (`Node`, `NODES`,
     `WEB_MODULES`, `Routes`, conventions de pack), workflow sandbox ;
   - viewer fichier/diff dans l'onglet Code ;
   - outil/commande de validation d'un brouillon en sous-processus (compile,
     import borné avec timeout, contrôle `NODE`/`NODES`/`Routes`, `node --check`
     JS) ; aucune activation ni redémarrage en v1 ;
   - panneau et chat propres à l'atelier Code, sans mélange avec Prompt.
5. **Documentation, runtime et validation IRL** (T05) :
   - README `nex_agent`, prompt d'atelier Code, exemples de sandbox ;
   - `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md` ;
   - recopie runtime `data/custom_nodes/nex/` ;
   - gates (`custom_packs/tests`, cœur `spaghui_app/tests`, `node --check`,
     `check_install.py`, lint brain) et validation IRL.

### Exclus (hors périmètre v1)

- **Atelier Workflow** (création/modification/pilotage, bridge MCP, runs) :
  chantier ultérieur, après étude R5.
- Outils web (recherche/fetch), bibliothèque de prompts, outils shell,
  suppression/déplacement de fichiers.
- Promotion d'un brouillon sandbox vers un custom node définitif, activation
  automatique ou redémarrage de SpaghUI.
- Auto-validation effective des fichiers possédés en v2 (seuls le stockage et
  les hooks de session sont posés ; en v1 toute mutation est confirmée).
- Provider/modèle/thinking par atelier (communs en v1), température/seed.
- Modification du cœur SpaghUI (`spagh ui_app/`, `nodes/`, `app.py`), nouvelle
  dépendance, build JS.

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/` (code `nex_agent`, web `web/nex_agent`,
  prompts, tests `custom_packs/tests/`, docs du pack).
- JS vanilla ES modules (imports relatifs déjà supportés dans le pack), aucune
  dépendance nouvelle ; HTML/CSS de la modale dans le style sombre existant.
- Providers/transport inchangés (déjà tool-capable : `tools`, `tool_calls`,
  `tool_call_id`) ; ne pas casser PRD-007 à PRD-016.
- Sécurité : allowlist et politique d'approbation appliquées côté serveur ;
  chemins normalisés/résolus ; aucune exécution de code généré dans le processus
  SpaghUI en v1 (validation en sous-processus uniquement).
- Tests sans GPU/réseau : provider mocké pour la boucle tool-calling, tests des
  tools/blacklist/HITL/sessions/migration, tests statiques UI + `node --check`.
- Gates : `.venv/bin/python -m unittest discover -s custom_packs/tests`,
  `.venv/bin/python -m unittest discover -s spaghui_app/tests`,
  `node --check` des JS modifiés (cœur et `web/nex_agent/`),
  `check_install.py --mode cuda --require-cuda` (ou `--mode cpu`),
  `.agents/skills/documentaliste/scripts/index.py` + `lint.py` si `brain/`
  modifié.
- Hook pré-commit brain actif ; ne pas reformater massivement.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Atelier Workflow (inspection/édition/pilotage, MCP Live) | reporté | dépend de R5/ETUDE-001 et d'un PRD dédié |
| Outils web (fetch/recherche) | reporté | nécessite un fournisseur de recherche ou un simple fetch URL |
| Bibliothèque de prompts de l'atelier Prompt | reporté | fonctionnalité produit à cadrer séparément |
| Promotion/validation/restart des nodes depuis le sandbox | reporté v2 | nécessite sous-processus, accord explicite et gestion des jobs |
| Auto-validation v2 des fichiers possédés | reporté v2 | mécanisme de session posé en v1, activation plus tard |
| Outils shell / suppression / déplacement | reporté v2 | hors première tranche |
| Prompt : outils de lecture dans l'onglet Prompt | reporté | le socle le permettra sans refonte |
| Provider/modèle par atelier, température/seed | reporté | communs en v1, architecture extensible |

## 5. Décisions et points ouverts

| # | Sujet | Statut (tranché/ouvert) | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Porte d'entrée | tranché (utilisateur) | Nœud unique `nex_agent` socle ; ateliers présentés comme onglets complets dans la même modale. | 2026-12-29 |
| 2 | Indépendance des ateliers | tranché (utilisateur) | Chaque atelier est une entité indépendante : sessions, historique, tour/streaming, composer + bouton Envoyer/Arrêter, outils/allowlist, HITL, blacklist, audit et UI propres ; le code des briques reste partagé. | 2026-12-29 |
| 3 | Paramètres provider/modèle | tranché (utilisateur) | Communs en v1 (en-tête au-dessus des onglets) ; overrides par atelier possibles plus tard. | 2026-12-29 |
| 4 | HITL écriture | tranché (utilisateur) | v1 : HITL pour toute création/édition. Fichier possédé : Accepter ponctuellement / Accepter et auto-valider pour la session (stocké, reset nouvelle session) / Refuser. Hors fichier possédé : Accepter ponctuellement / Refuser. Mécanisme `owned_paths` posé pour la v2. | 2026-12-29 |
| 5 | Blacklist lecture | tranché (utilisateur) | Blacklist par défaut (secrets/clés, `.git`, `.venv`, caches, poids/binaires, sessions) étendue facilement via `data/nex_agent/tools.toml` ; chemins canoniques ; listing/recherche filtrent, lecture directe refusée. | 2026-12-29 |
| 6 | Sandbox Code | tranché (utilisateur, évolution post-IRL) | Tous les nodes sandbox dans un pack commun `data/custom_nodes/nex_agent_sandbox/` (activé une fois dans le Manager) : sous-dossiers projets `nex_agent_sandbox/<projet>/__init__.py` avec `NODES` préfixés `sandbox_`, panneaux dans `nex_agent_sandbox/web/<projet>/index.js`, agrégateur racine dynamique + marqueur ; packs réels hors sandbox. | 2026-12-29 |
| 7 | Outils v1 | tranché (cadrage) | `list_directory`, `read_text_file`, `search_files`, `write_text_file`, `edit_text_file` ; pas de shell/suppression/déplacement ; boucle max 8 tours Prompt / 64 tours Code ; sorties et lectures bornées. | 2026-12-29 |
| 8 | Atelier Prompt v1 | tranché (cadrage) | Conservé à l'identique (profils, finalisation, images, sessions migrées) ; pas de nouveaux outils Prompt en v1. | 2026-12-29 |
| 9 | Contrat du nœud | tranché (cadrage) | Le champ et la sortie `prompt` restent le contrat de l'atelier Prompt ; les ateliers Code/Workflow sont des espaces de travail d'édition et ne modifient pas la sortie `prompt` ni le comportement déterministe de `process()`. | 2026-12-29 |
| 10 | Validation Code | tranché (cadrage) | Validation en sous-processus uniquement (compile/import borné/timeout, contrôle schéma, `node --check`) ; aucun chargement dans le processus SpaghUI, aucune activation/restart en v1. | 2026-12-29 |
| 11 | Explorateur Code | tranché (utilisateur) | Sidebar = liste des projets sandbox + explorateur à plat (retour `←`, chemin + profondeur, contenu immédiat) ; aperçu fichier hors sidebar dans la zone principale. | 2026-12-29 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Socle ateliers, sessions et tours isolés](tickets/TICKET-01-socle-ateliers-sessions.md) | — | validé |
| T02 | [Registre d'outils, boucle tool-calling, HITL et blacklist](tickets/TICKET-02-outils-hilt-blacklist.md) | T01 | validé |
| T03 | [UI à onglets et préservation de l'atelier Prompt](tickets/TICKET-03-ui-onglets-prompt.md) | T01, T02 | validé |
| T04 | [Atelier Code v1 et sandbox](tickets/TICKET-04-atelier-code-v1.md) | T02, T03 | validé |
| T05 | [Documentation, runtime et validation IRL](tickets/TICKET-05-docs-runtime-irl.md) | T04 | validé (gates ; IRL en attente) |
| T06 | [Sandbox par projet chargeable et explorateur à plat](tickets/TICKET-06-sandbox-projets-explorateur.md) | T04 | validé |
| T07 | [Guide architectural read_guide et constitution Code](tickets/TICKET-07-guide-read-guide.md) | T04 | validé |
| T08 | [Erreurs outils/validation actionnables](tickets/TICKET-08-erreurs-actionnables.md) | T07 | validé |
| T09 | [Mémoire conversationnelle et budget d'outils](tickets/TICKET-09-memoire-budget-outils.md) | T02 | validé |
| T10 | [Mode d'emploi des standards de code SpaghUI](tickets/TICKET-10-standards-code.md) | T07 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2026-12-29).
- [x] Tickets T01–T05 exécutés (gates au vert, commits référencés).
- [x] Critères de réussite observés hors IRL : onglets Prompt/Code, sessions et
      tours isolés par atelier, outils fichiers + boucle tool-calling, HITL
      3/2 options, blacklist effective, sandbox Code ignoré par le manager,
      validation compile/import/JS en sous-processus.
- [x] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`,
      `docs/prds/README.md`, README pack, exemples).
- [x] Runtime recopié dans `data/custom_nodes/nex/`.
- [ ] Validation IRL utilisateur (redémarrage SpaghUI, onglets, HITL/blacklist,
      brouillon sandbox, non-régression Prompt) avant clôture.

## 7. Validation et clôture

- **Livré** : ateliers Prompt/Code dans le nœud unique `nex_agent`, sessions et
  tours isolés par atelier, outils fichiers + boucle tool-calling + HITL +
  blacklist + audit, atelier Code avec sandbox et validation en sous-processus,
  UI à onglets/routes scopées, docs/exemples. Commits `d32460b`, `3a55183`,
  `d27568d`, `0e877f8`, `[PRD-017/TICKET-05]`.
- **Tests** : `custom_packs/tests` 195/195 OK ; `spaghui_app/tests` 179/179 OK ;
  `node --check` OK ; `check_install.py --mode cuda --require-cuda` OK.
- **Réserves** : validation IRL utilisateur en attente (non exécutée en mode
  autonome) ; pas de promotion sandbox/activation/restart, pas d'atelier
  Workflow (v2/PRD ultérieurs).
