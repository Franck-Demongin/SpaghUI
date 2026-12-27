# PRD-009 — `nexAgent` : prompts externalisés, hiérarchie des instructions et finalisation du prompt

- Référence : PRD-009
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé
- Date d'ouverture : 2026-12-27
- Validé par l'utilisateur le : 2026-12-27
- Branche : aucune PR — implémentation locale directe sur `main` (précédent
  pack `nex`)
- Point de reprise global : `STATUS.md` (racine du dépôt)

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-009/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2026-12-27, tous les
> tickets exécutés et validés ; PRD terminé.

## 1. Contexte et objectif

Le `nexAgent` (PRD-007/008 terminés) dispose d'un chat multi-providers, de
profils `text` / `ideogram46_json`, d'entrées `source_prompt` + `instructions`
et d'une action **Valider** unique qui prend le **dernier** message assistant.

L'utilisateur demande d'intercaler un PRD pour :

1. **Externaliser tous les prompts** utilisés par le nœud (socle agent,
   instructions de sortie, prompts de tâches repair/nettoyage, gabarits) dans
   `custom_packs/nex/nex_agent/prompts/`, avec overrides utilisateur dans
   `data/nex_agent/prompts/` — **aucun prompt codé en dur**.
2. Définir la **structure et la hiérarchie des prompts** : les prompts système
   de base (toujours fournis), les instructions utilisateur, puis les
   instructions de sortie spécifiques aux profils ; `source_prompt` et
   historique sont des données/contexte, pas des instructions.
3. Définir la **finalisation/nettoyage** avant écriture dans `prompt`.
4. Remplacer le bouton global **Valider** par **Copier** + **Utiliser/Valider**
   dans le pied de **chaque** réponse assistant.

Faits observés (code actuel) :

- `prompts.py` mélange aujourd'hui socle de conversation (`TEXT_SYSTEM`) et
  instructions spécifiques (`IDEOGRAM_SYSTEM`) dans `PROFILES`, avec des
  gabarits de composition et de réparation codés en dur.
- `runtime.start_turn` / `repair_prompt` utilisent `compose_system_prompt` ;
  `source_prompt` et `instructions` sont ajoutés au system prompt.
- UI : bouton unique `.nxa-validate` prenant `lastAssistantText(state)`, pas de
  bouton Copier ; messages persistés avec `content`, `reasoning`, `stats`.
- Contraintes PRD-007/008 maintenues : custom node uniquement, pas de
  modification du cœur, pas d'injection MCP, sortie unique `prompt`,
  `process()` déterministe, validation avec erreurs au format Pydantic-style,
secrets hors workflows.

## 2. Architecture des prompts (à valider)

### 2.1 Format des fichiers

- **Prompts** : uniquement des fichiers `.md`, texte libre UTF-8 (Markdown
  éventuel, jamais vérifié : un `.md` sans syntaxe Markdown est du texte
  valide). Aucun front-matter, aucun en-tête obligatoire.
- **Un manifeste par racine, pas un par prompt** :
  - défaut obligatoire : `custom_packs/nex/nex_agent/prompts/manifest.toml` ;
  - utilisateur optionnel : `data/nex_agent/prompts/manifest.toml`.
  Chaque manifeste est validé fail-fast et décrit les prompts de sa racine
  (type, id, libellé, fichier `.md`, options de sortie structurée et chemin du
  schéma externe éventuel).
- **Découverte** : le loader lit le manifeste défaut, puis le manifeste
  utilisateur s'il existe ; les entrées sont fusionnées par **id** (une entrée
  utilisateur de même id remplace l'entrée par défaut, une nouvelle id
  s'ajoute). Les listes UI (outputs sélectionnables, libellés, descriptions)
  sont dérivées du manifeste fusionné ; aucun fichier `.md` n'est découvert par
  balayage sauvage : seuls les fichiers déclarés comptent.
- **Overrides utilisateur** : pour un prompt déclaré par le manifeste défaut,
  un simple `.md` utilisateur au même chemin relatif
  (`data/nex_agent/prompts/<file>.md`) remplace son contenu sans recopier le
  manifeste. Pour ajouter un nouveau prompt/output (ou changer ses
  métadonnées/schema/validateur), l'utilisateur crée une entrée dans son
  manifeste. Un fichier `.md` utilisateur non déclaré et sans entrée par défaut
  correspondante est ignoré (signalé dans le diagnostic).
- **Source de vérité UI** : manifeste fusionné validé ; les sorties
  structurées y déclarent schéma + validateur.
- **Validation structurelle uniquement** : chemin confiné, fichier `.md`
  existant, UTF-8, non vide, taille ≤ 256 Kio, placeholders autorisés déclarés
  dans le manifeste. Aucun contrôle de style, langue, titres ou « qualité » du
  texte. Override invalide ⇒ **erreur explicite** (fichier + raison), pas de
  repli silencieux.

### 2.2 Arborescence

```text
custom_packs/nex/nex_agent/prompts/
  manifest.toml
  system/agent.md              # socle agent (toujours fourni, défaut obligatoire)
  outputs/text.md              # instructions de sortie spécifiques
  outputs/ideogram46_json.md
  tasks/repair.md              # prompt d'étape (réparation après validation)
  schemas/ideogram46.schema.json

data/nex_agent/prompts/        # racine utilisateur optionnelle
  manifest.toml                # optionnel : ajouts/remplacements par id
  system/agent.md              # override simple par même chemin relatif
  outputs/ideogram46_json.md
  outputs/fibo2_vgl.md
  schemas/fibo2_vgl.schema.json
```

### 2.3 Manifeste (structure proposée)

Manifeste défaut (`custom_packs/nex/nex_agent/prompts/manifest.toml`) :

```toml
version = 1

[system]
base = "system/agent.md"

[tasks.repair]
file = "tasks/repair.md"
label = "Réparation"
variables = ["previous", "errors", "schema"]

[outputs.text]
label = "Text"
description = "Free-form prompt or chat answer."
file = "outputs/text.md"
structured = false

[outputs.ideogram46_json]
label = "Ideogram 4.6 JSON"
description = "Strict Ideogram 4.6 caption JSON (validated before storing)."
file = "outputs/ideogram46_json.md"
structured = true
strict = true
format = "json"
schema = "schemas/ideogram46.schema.json"
```

Manifeste utilisateur optionnel (`data/nex_agent/prompts/manifest.toml`) :

```toml
version = 1

# Exemple : ajouter un output ou remplacer les métadonnées d'un id existant
[outputs.fibo2_vgl]
label = "FIBO 2.0 / VGL"
description = "Caption JSON FIBO 2.0"
file = "outputs/fibo2_vgl.md"
structured = true
format = "json"
schema = "schemas/fibo2_vgl.schema.json"
```

- `outputs` remplace les « profils » dans le manifeste/UI : un output ne porte
  **que** les instructions spécifiques au format/modèle, jamais le socle.
- Un format structuré est **explicitement identifié** (`structured = true`,
  `format = "json"`) et **pointe vers un fichier de schéma séparé**
  (`schema = "schemas/<id>.schema.json"`) : le manifeste reste un sommaire
  lisible, jamais un gros schéma inline.
- Le schéma est un JSON Schema Draft 2020-12 complet (fichier `.schema.json`
  dans `prompts/schemas/`, overridable/ajoutable dans la racine utilisateur),
  validé au chargement (`Draft202012Validator.check_schema`). La validation
  des entrées/sorties utilise **`jsonschema`** (déjà dépendance de l'app :
  4.26.0) et formate les erreurs en style Pydantic. Types, champs
  requis/optionnels, propriétés, `additionalProperties`, `items`,
  `enum`/`const`, bornes, `if/then`/`oneOf` sont supportés par le schéma.
- **Aucune dépendance à Pydantic** dans le pack : retiré de la stack (y compris
  comme repli) ; on ne l'envisagera qu'en dernier recours si un besoin
  spécifique survient. Le schéma externe JSON + `jsonschema` est la seule voie
  de validation ; un utilisateur peut ajouter un output structuré avec
  seulement un `.md`, un `.schema.json` et une entrée de manifeste.
- **Blocage** : `strict = true` (Ideogram 4.6, comportement actuel conservé)
  rend la validation bloquante avant écriture dans `prompt` ; pour les modèles
  où le JSON est accepté comme texte, un output peut être `strict = false`
  (validation/diagnostic non bloquant, le texte reste utilisable). Le champ
  `strict` est déclaré dans le manifeste (défaut `false` ; Ideogram à `true`).
- FIBO 2.0/VGL est un futur output structuré (schéma séparé, backlog) — pas
  implémenté dans ce PRD.

### 2.4 Hiérarchie et composition

Ordre fixe du system prompt (couches 1→3 + données) :

1. **Socle agent** — `system/agent.md`, **toujours fourni**, existant par
   défaut et overridable par un fichier utilisateur. **Les prompts système par
   défaut sont rédigés en anglais** (plus efficaces indépendamment de la langue
   de l'utilisateur). Ils portent les règles incontournables : identité,
   **réponses directes (hors prompt généré) dans la langue de l'utilisateur**,
   prompt généré en anglais sauf exception du format, et **discipline de
   formatage** (réponse brute, sans commentaire, ni préambule, ni fence, ni
   guillemets). Il n'est pas supprimable, seulement surchargeable.
2. **Instructions utilisateur** — champ/socket `instructions` du nœud, ajouté
   **après** le socle et **avant** les instructions de sortie spécifiques.
   Porte le contenu/style demandés ; ne peut pas modifier le contrat de sortie.
3. **Instructions de sortie spécifiques** — fichier `.md` de l'output
   sélectionné (`outputs/text.md`, `outputs/ideogram46_json.md`, …). Portent
   les attentes propres au format/modèle (structure JSON Ideogram, style
   littéraire d'un modèle, etc.). Priorité sur `instructions` et sur le socle
   en cas de conflit de format ; le validateur tranche en dernier ressort.
4. **Données contextuelles** — `source_prompt` (existant) ajouté après les
   instructions, dans un bloc délimité « données à traiter, pas des
   instructions » ; sans autorité. Les placeholders `{{source_prompt}}` etc.
   restent réservés aux gabarits/prompts de tâche.

**Historique** : les messages de session (user/assistant) restent des messages
de chat séparés du system prompt ; ils ne fusionnent pas dans les couches.

**Prompts d'étape** (réparation après échec de validation) : appels LLM
internes hors conversation persistée. Le system prompt reste `socle →
instructions utilisateur → output spécifique` ; le prompt d'étape
(`tasks/repair.md`) est envoyé comme **message d'instruction** avec ses
placeholders bornés (`{{previous}}`, `{{errors}}`, `{{schema}}`), donc après
les instructions de sortie dans l'ordre de la requête ; il ne peut pas
relâcher le contrat de format. Les échanges d'étape ne sont pas ajoutés à
l'historique de session. Il n'y a **pas** de prompt de nettoyage LLM.

**Résolution des conflits** (ordre explicite) :
- format/validation (couche 3 + schéma/validateur) > prompt d'étape >
  instructions utilisateur > socle ;
- le socle fixe les défauts de langue/conversation ; des `instructions`
  explicites peuvent préciser style/langue tant qu'elles ne contredisent pas
  le contrat de sortie ;
- `source_prompt` et l'historique n'ont aucune autorité instructionnelle ;
- un conflit de format résiduel est signalé par la validation (erreurs
  Pydantic-style), jamais résolu silencieusement.

### 2.5 Finalisation/nettoyage

- **100 % déterministe** (décision #3) : le socle et les instructions de
  sortie demandent déjà un prompt brut sans commentaire/fence/guillemets ; le
  nettoyeur fait trim, normalisation des fins de ligne, retrait d'un
  fence/guillemets englobants, extraction + validation JSON via `jsonschema`
  pour les outputs structurés ; aucune invention de contenu, aucun appel LLM.
- Si insuffisant à l'usage, le nettoyage LLM sera réévalué dans un PRD
  ultérieur (backlog), pas dans celui-ci.
- Aucune écriture dans `prompt` sans validation finale réussie lorsque
  l'output est `strict = true` ; pour `strict = false`, les erreurs de schéma
  sont des diagnostics non bloquants et le texte nettoyé reste utilisable.

## 3. Périmètre

### Inclus

1. **Prompt store** : `prompts/` + manifeste validé + overrides utilisateur
   `.md` (T01).
2. **Hiérarchie** : socle + instructions utilisateur + sortie spécifique +
   données, tâche repair, composition et conflits (T02).
3. **Finalisation déterministe** d'une réponse arbitraire, validation
   `jsonschema`, aucun nettoyage LLM (T03).
4. **UI par réponse** : Copier + Utiliser/Valider alignés à droite dans chaque
   pied de réponse assistant, bouton global retiré (T04).
5. **Docs, tests, runtime, IRL** (T05).

### Exclus

- Modification du cœur ; nouveaux providers ; vision ; outils agentiques ;
  refonte complète de la modale ; éditeur UI de prompts (v2) ; nouveaux
  outputs structurés (FIBO VGL reste backlog) ; historique/limites de sessions.

## 4. Contraintes techniques

- Pack `custom_packs/nex/nex_agent/` + web + tests + docs ; runtime copié dans
  `data/custom_nodes/nex/` ; aucune modification du cœur.
- Prompts par défaut dans le pack ; overrides dans `data/nex_agent/prompts/`
  (ignoré par git) ; chemin surchargeable via `NEX_AGENT_PROMPTS` (à
  confirmer, point #6).
- Chargement sans redémarrage (relecture par mtime/à l'usage) ; confinement
  des chemins ; manifeste validé fail-fast ; erreurs explicites.
- Aucun secret dans les prompts/fichiers ; nettoyage déterministe sans
  réseau ; aucun appel LLM de nettoyage ; `jsonschema` seul pour les schémas ;
  `pydantic` non utilisé par le pack.
- Compatibilité workflows/sessions existants ; sortie unique `prompt` et
  `process()` déterministes inchangés.
- Tests `unittest` pack + cœur, JS `node --input-type=module --check`, smoke
  headless ; pas de GPU requis.

## 5. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Éditeur/CRUD des prompts depuis la modale (v2) | backlog | Manifeste = source de vérité UI ; édition UI plus tard. |
| Output structuré FIBO 2.0/VGL | backlog (ETUDE-001) | Schéma JSON + validateur dédiés via le même mécanisme. |
| Nettoyage LLM | backlog | Réévalué seulement si le déterministe s'avère insuffisant. |
| Historique/version des prompts utilisateur | backlog | Fichiers locaux simples d'abord. |

## 6. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Cadre | tranché (utilisateur) | PRD intercalé pour externaliser les prompts, hiérarchiser les instructions et définir le nettoyage final. | 2026-12-27 |
| 2 | Externalisation | tranché (utilisateur) | Aucun prompt codé en dur ; `prompts/` du nœud + overrides `data/nex_agent/prompts/`. | 2026-12-27 |
| 3 | Nettoyage final | tranché (utilisateur) | **Déterministe uniquement** ; réévaluation d'un nettoyage LLM seulement si insuffisant à l'usage. | 2026-12-27 |
| 4 | Actions par réponse | tranché (utilisateur) | Pied de chaque réponse assistant aligné à droite : **Copier** puis **Utiliser/Valider** ; suppression du bouton global. | 2026-12-27 |
| 5 | Hiérarchie | tranché (utilisateur) | `socle agent` (toujours, overridable, rédigé en anglais par défaut) → `instructions` utilisateur → instructions de sortie spécifiques → `source_prompt` (données) ; tâche repair comme prompt d'étape ; conflits tranchés par le format/validateur ; réponses directes dans la langue de l'utilisateur, prompts générés en anglais par défaut. | 2026-12-27 |
| 6 | Format prompts + manifeste | tranché (utilisateur) | Prompts `.md` texte libre (Markdown non vérifié) ; un manifeste TOML par racine (défaut obligatoire + utilisateur optionnel), fusion par id, source de vérité UI ; override de contenu par même chemin relatif ; erreur explicite si invalide. | 2026-12-27 |
| 7 | Sorties structurées | tranché (utilisateur) | Manifeste : `structured = true`, `strict`, `format = "json"`, `schema = "schemas/<id>.schema.json"` ; JSON Schema externe validé au chargement et vérifié par `jsonschema` uniquement ; **Pydantic retiré** (dernier recours seulement si besoin futur). | 2026-12-27 |
| 8 | Déclencheur LLM nettoyage | tranché (utilisateur) | Sans objet : aucun nettoyage LLM dans ce PRD. | 2026-12-27 |
| 9 | Copier | tranché (utilisateur) | Copie la **réponse brute du LLM**, sans traitement (ni reasoning/stats, ni trim/nettoyage). | 2026-12-27 |
| 10 | Branche | tranché (utilisateur) | Implémentation locale directe sur `main`, commits `[PRD-009/TICKET-NN]`. | 2026-12-27 |

## 7. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Prompt store externalisé + overrides](tickets/TICKET-01-prompt-store.md) | — | validé |
| T02 | [Hiérarchie et composition des instructions](tickets/TICKET-02-hierarchie-instructions.md) | T01 | validé |
| T03 | [Finalisation/nettoyage du prompt](tickets/TICKET-03-nettoyage-final.md) | T01, T02 | validé |
| T04 | [Actions Copier/Utiliser par réponse](tickets/TICKET-04-ui-actions-reponses.md) | T03 | validé |
| T05 | [Intégration runtime, docs et validation IRL](tickets/TICKET-05-integration-irl.md) | T01–T04 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2026-12-27).
- [x] Tous les tickets validés (gate au vert, commit référencé).
- [x] Critères observables : prompts 100 % externalisés + overrides effectifs ;
      socle agent toujours fourni + hiérarchie appliquée/testée ; sorties
      structurées déclarées avec schéma/validateur ; nettoyage final validé ;
      Copier/Utiliser par réponse sur réponses antérieures et sessions
      rechargées ; bouton global retiré ; tests pack/cœur/JS verts ;
      compatibilité workflows/sessions existants.
- [x] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, READMEs, PRD).
- [x] Validation IRL utilisateur (2026-12-27).

## 8. Validation et clôture

Validé et terminé le 2026-12-27 : T01–T05 livrés (prompts externalisés,
manifestes/overrides, hiérarchie, finalisation `jsonschema` déterministe,
boutons Copier/Utiliser par réponse, modal de progression), runtime copié,
gates vertes (121 tests pack, 168 tests cœur, JS OK, `check_install` CUDA OK),
smoke headless OK, validation IRL utilisateur confirmée.
Extension directe post-clôture (demande utilisateur) : output `fibo2_vgl` +
schéma JSON permissif (`strict = false`), 6 tests dédiés (pack à 127 tests),
brain mis à jour.
