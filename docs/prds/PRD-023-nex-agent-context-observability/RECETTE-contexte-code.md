# RECETTE — gestion du contexte avec les outils de l'atelier Code (IRL)

> Recette complémentaire à PRD-023 (étape 0, observabilité lecture seule),
> préparée le 2026-12-30 pour couvrir l'atelier **Code** et ses outils avant le
> cadrage de PRD-024 (compaction). Aucun changement de comportement attendu :
> on **observe** l'évolution du contexte par rapport au maximum autorisé.

## Prérequis

- SpaghUI redémarré avec le runtime courant (`data/custom_nodes/nex/` à jour).
- Un provider/modèle disponible et sa capacité connue :
  - Basalt `qwen4-stq4` : capacité attendue ~262144 (`source=probe`) ;
  - Ollama local ex. `gemma4:e4b` : architecture large mais `provider_context`
    = `num_ctx` du Modelfile (souvent 32768) ;
  - Ollama cloud : `architecture_context` ex. 262144, pas de `num_ctx` ;
  - provider sans capacité exposée : repli 32768 `source=default`
    (`· max par défaut` dans la ligne de stats).
- Onglet **Code** de nexAgent, une session Code (ou nouvelle session).
- Sandbox : projets existants sous `data/custom_nodes/nex_agent_sandbox/`
  (ex. `simple_text`, `switcher`, `image_resize`, `file_path`) ; ne pas casser
  les projets existants (créer un projet de test dédié si besoin).
- HITL : mode strict ou auto-session selon le scénario d'écriture.

## Scénarios

### S1 — Capacité et tour simple (contrôle de base)
1. Ouvrir l'atelier Code, choisir provider/modèle, envoyer « Bonjour, décris
   brièvement ton rôle dans cet atelier. »
2. Vérifier la ligne de stats de la réponse : `contexte : X / Y (%)` avec `Y`
   = capacité attendue du provider (ou `max par défaut` si `default`), et
   `E/S … tokens` / `tok/s` comme avant.
3. Vérifier qu'aucun appel d'outil n'a eu lieu (`tool_events` vide) et que la
   réponse est affichée en Markdown normal.
4. Recharger la session (sélecteur de sessions) : la même ligne de stats
   persiste à l'identique.

### S2 — Tour multi-outils en lecture (cœur du test contexte)
Prompt suggéré : « Avant de coder, lis le guide standards, liste les projets
du sandbox puis lis le fichier `data/custom_nodes/nex_agent_sandbox/notes.txt`
(ou l'`__init__.py` de `simple_text`). Résume ce que tu as lu sans modifier de
fichier. »
1. Pendant le tour : la ligne éphémère `tool_call: <nom>` s'affiche pour
   chaque outil (pas de cartes), la bottom bar indique la phase outil.
2. À la fin : la ligne de stats de la réponse indique le **dernier** appel
   (`contexte : X / Y (%)`) ; elle est identique dans l'historique après reload.
3. Inspecter la session `data/nex_agent/sessions/code/<id>.json` (voir commande
   ci-dessous) et vérifier sur le message assistant :
   - `stats.calls` contient **un enregistrement par appel provider**
     (appels d'outils + réponse finale), avec `step` croissant, `tool_events`
     du tour listant les outils exécutés (`read_guide`, `list_directory`,
     `read_text_file`…) ;
   - chaque appel : `provider_prompt_tokens` (ou `null`), `completion_tokens`,
     `estimated_prompt_tokens` > 0, `prompt_tokens_source`
     (`provider` ou `estimated`) ;
   - le contexte global **croît** : `estimated_prompt_tokens` du dernier appel >
     celui du premier (ajout des résultats d'outils et de l'historique) ;
   - `stats.context` = `{window, architecture_context, provider_context,
     source}` cohérent avec le provider/modèle.
4. Si le provider n'émet pas d'usage (`provider_prompt_tokens: null`), la ligne
   UI affiche `≈ … (estimé)` et `prompt_tokens_source` vaut `estimated`.

### S3 — Outil volumineux (saut de contexte)
1. Demander de lire `read_guide("standards")` et un fichier sandbox plus long
   (ou plusieurs fichiers à la suite) puis de répondre.
2. Vérifier que les appels correspondants ont un `estimated_prompt_tokens`
   nettement supérieur au tour S2 (les résultats d'outils comptent dans le
   prompt) et que la ligne de stats reste cohérente avec la capacité.
3. Noter les valeurs pour la future compaction (PRD-024) : taille des résultats
   d'outils vs tokens estimés.

### S4 — Écriture HITL, édition et validation
1. Demander la création d'un petit projet sandbox de test (ex.
   `sandbox_contexte_test` avec un nœud minimal) : approuver les HITL
   (`write_text_file`), demander une modification (`edit_text_file`), puis
   demander de lancer `validate_sandbox_node`.
2. Vérifier que chaque appel d'outil ajoute un appel dans `stats.calls` (le
   nombre d'appels provider augmente à chaque étape), que `tool_events` du tour
   contient les noms/statuts et que la ligne de stats finale reste sur le
   dernier appel.
3. Tester aussi un **refus** HITL : refuser une écriture → l'appel/outil est
   tracé (`rejected`) et le tour se poursuit ; le contexte de l'appel suivant
   est enregistré. Supprimer le projet de test ensuite (hors SpaghUI) ou le
   laisser comme brouillon si utile.

### S5 — Multi-tours et reprise de session
1. Enchaîner un 2e message dans la même session Code (ex. « Explique-moi ce
   que tu viens de faire »).
2. Vérifier que chaque réponse assistant garde **sa propre** ligne de stats /
   son `stats.calls`, que le nouvel appel démarre avec l'historique rejoué
   (user/assistant) et les outils, et que le contexte affiché reste comparé à
   la même capacité.
3. Fermer/rouvrir la modale ou changer de session puis revenir : statistiques
   et contexte identiques (persistance JSON ; aucune migration d'ancienne
   session requise).

### S6 — Changement provider/modèle dans l'atelier Code
1. Faire un tour sur Basalt (`qwen4-stq4`, capacité ~262144), puis changer
   pour `ollama/gemma4:e4b` (ou un autre provider local) et refaire un tour
   Code, puis revenir à Basalt (et/ou Polystrata si disponible).
2. Vérifier : pas d'OOM, libération du modèle concurrent avant chargement,
   la ligne de stats du nouveau tour affiche la **nouvelle** capacité
   (`source=probe`/`config`/`default`), les anciens messages conservent leurs
   propres stats, le bouton Release reste fiable.
3. Optionnel : couper le réseau/Ollama pour vérifier le repli sans crash
   (tour en erreur propre, pas de bouton Stop figé).

### S7 — Lecture des données persistées (preuve)
Commande locale (remplacer `<id>` et `code` si atelier Prompt) :

```bash
.venv/bin/python - <<'PY'
import json, pathlib
p = pathlib.Path("data/nex_agent/sessions/code/<id>.json")
d = json.loads(p.read_text())
for m in d.get("messages", []):
    if m.get("role") == "assistant" and m.get("stats"):
        s = m["stats"]
        print("contexte:", s.get("context"))
        for c in s.get("calls", []):
            print("  step", c.get("step"), "provider", c.get("provider_prompt_tokens"),
                  "estimé", c.get("estimated_prompt_tokens"),
                  "source", c.get("prompt_tokens_source"),
                  "completion", c.get("completion_tokens"))
        print("  tools:", [t.get("name") for t in d.get("messages", []) if t.get("role") == "tool"][-5:])
PY
```

## Fiche de mesures à rapporter

| Session | Provider/modèle | Fenêtre (`window`/source) | Étape | Outil | Provider prompt | Estimé | % fenêtre | Remarque |
|---|---|---|---|---|---|---|---|---|
| | | | | | | | | |

Points à consigner : nombre d'appels réellement observés (`len(stats.calls)`),
croissance premier→dernier appel, écarts provider vs estimé, présence des
marqueurs `≈ (estimé)` / `· max par défaut`, comportement HITL/refus, reprise
de session et bascule provider.

## Critères de succès

- Un tour Code multi-outils expose **tous** les appels (pas seulement le
  dernier) et le contexte croît de façon lisible ; la capacité affichée
  correspond au provider/modèle courant.
- Stats live = stats historiques après reload ; session JSON lisible (S7).
- Aucune coupure/régulation silencieuse : rappel, la compaction n'existe pas
  encore (PRD-024) — le contexte d'un long tour peut donc croître jusqu'à la
  fenêtre ; noter les valeurs observées pour calibrer seuil 90 % et
  `keepRecentTokens` 20 %.
- Bascules provider/modèle fiables, pas de bouton Stop figé ni d'erreur
  obsolète.

## Résultats du run automatique — 2026-12-30 (API HTTP locale)

Conditions : serveur `127.0.0.1:8189` (runtime à jour), provider `ollama`,
modèle `gemma4:e4b`, session Code `s_cf048b3a671242d0`, auto-session HITL
activée pour S1→S4 puis repassée en strict pour S4b. Script borné
(`tmp/recette_code_context.py`, 240 s max/tour, `gemma4:e4b` local).

| Scénario | Appels | Outils (statut, chars résultat) | Provider prompt (1er→dernier) | Estimé (1er→dernier) | Fenêtre (`source`) |
|---|---|---|---|---|---|
| S1 simple | 1 | — | 1516 | 1617 | 131072 (`probe`, architecture) |
| S2 multi-outils lecture | 3 | read_guide ok 5804 ; list_directory ok 632 | 1669 → 3399 | 1751 → 3387 | 131072 (`probe`, cache) |
| S3 outils volumineux | 5 | read_guide ok 2737 ; list_directory ok 632 ; read_text_file ok 2160 ; read_text_file ok 3780 | 1861 → 5075 | 1914 → 4312 | 131072 (`probe`, cache) |
| S4 création + validation | 5 | write_text_file ok 133 ; validate error 398 ; edit_text_file ok 140 ; validate ok 117 | 2069 → 3020 | 2115 → 2881 | 131072 (`probe`, cache) |
| S4b refus HITL (strict) | 29 (stoppé) | 28 write/edit rejetés (`rejected`) ; modèle réessaie en boucle | — | 2402 → 6526 | 131072 (`probe`) |
| S5 multi-tours (reprise) | 1 | — | 2441 | 2427 | **65536** (`provider_context=65536`, `architecture=131072`, `probe`) |

Observations :
- `stats.calls` enregistre bien **un appel par étape** (y compris les relances
  d'outils) ; `provider_prompt_tokens` et `estimated_prompt_tokens` suivent la
  croissance du contexte (S3 : ~×2,3 sur l'estimé), l'écart provider/estimé
  grandissant avec le prompt (template/CoT côté provider).
- Capacité : avant chargement du modèle, Ollama `/api/ps` vide + pas de
  `num_ctx` Modelfile → fenêtre = architecture 131072 (`probe`). Une fois
  `gemma4:e4b` chargé, `/api/ps` expose `context_length: 65536` →
  `provider_context=65536` l'emporte (S5 ; cache 60 s expliquant la bascule
  entre tours). Comportement conforme à la priorité provider > architecture.
- S4 : le modèle a écrit, échoué à la validation, corrigé par `edit_text_file`
  puis validé `contexte_test` (`OK`).
- S4b (refus HITL) : le petit modèle réessaie `write_text_file`/`edit_text_file`
  en boucle malgré le message « Rejected by user » (28 rejets) ; tour stoppé
  proprement via `/api/nex_agent/code/stop` (`status=stopped`), fichier
  inchangé. À garder en tête pour PRD-024/PRD-025 : comportement du modèle
  après refus, budget 64 tours, croissance rapide du contexte.
- Persistance : session Code relue via `/api/nex_agent/code/session` — chaque
  message assistant conserve ses propres `stats.calls` et `stats.context`
  (les anciens gardent 131072, S5 porte 65536) ; `auto_approve_owned` est
  repassé à `false` par S4b (à réactiver dans l'UI si besoin).
- Nettoyage : `POST /api/nex_agent/release {all:true}` → `release_ollama:
  ['ollama:gemma4:e4b']`, `unloaded_servers: ['polystrata','basalt']` (serveurs
  arrêtés classés `not loaded`, plus de `busy` à tort), `busy_servers: []`,
  VRAM retombée à ~929 Mio. Session et projet sandbox `contexte_test` laissés
  pour inspection UI.

**Réserve (2026-12-30)** : `gemma4:e4b` n'est pas destiné à ce type de
 tâches agentielles ; ses échecs (boucle de refus S4b, oublis d'outils) ne
 doivent pas nécessairement conditionner des modifications des prompts ou du
 déterministe. Refaire les tests comportementaux avec des modèles adaptés
 (cloud et local : Basalt, Polystrata, Opencode/cloud) avant d'adapter les
 gates (prompts d'instructions et déterministes).
