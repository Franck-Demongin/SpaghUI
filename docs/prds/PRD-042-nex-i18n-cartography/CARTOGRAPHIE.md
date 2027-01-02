# Cartographie des chaînes `nex` et préparation i18n (PRD-042)

> Analyse de cadrage du 2027-01-02 (aucun code modifié). Objectif : préparer
> une traduction English-first et une future extraction gettext (`.po`) sans
> implémenter de runtime multilingue.

## 1. Méthode et chiffres clés

Relevé heuristique sur `custom_packs/nex` : littéraux de chaînes contenant des
diacritiques français ou plusieurs mots-outils FR (les commentaires et
docstrings sont à re-vérifier au T01).

| Zone | Fichiers concernés | Occurrences FR (approx.) | Remarque |
|---|---|---|---|
| UI web JS (`web/`) | 11 fichiers | ~118 | Prompt, Code, loader, erreurs/statuts partagés |
| Python runtime/providers (`nex_agent/`) | 23 fichiers | ~116 | surtout messages d'erreur/validation providers et web tools |
| Prompts système (`prompts/**/*.md`) | — | 0 | déjà en anglais |

Répartition web (top) : `ateliers/code.js` 31, `ateliers/prompt.js` 28,
`shared/modal-controls.js` 13, `shared/format.js` 12,
`shared/provider-config.js` 12, `nex_loader/index.js` 10,
`ateliers/chat.js` 4, `shared/render-source.js` 3.

Répartition Python (top) : `providers/adapters.py` 32, `providers/config.py`
22, `providers/resources.py` 18, `web_tools/config.py` 13,
`turn_runner.py` 5, puis messages isolés (`__init__.py`, `images.py`,
`runtime.py`, `session_ops.py`, `web_tools/status.py`, etc.).

## 2. Catégories de chaînes

1. **Libellés et actions UI** : boutons (`Envoyer`, `Arrêter`, `Copier`,
   `Utiliser`, `Nouvelle session`, `Supprimer`), placeholders
   (`Ask nexAgent…`), titres d'onglets/états, tooltips et `aria-label`.
2. **Statuts et retours d'action** : `Envoi de la décision…`, `Arrêté.`,
   `Prompt validé.`, `Session Code supprimée.`, messages de spinner
   (`Préparation du prompt…`), toasts/notifications.
3. **Confirmations / modales** : renommage/suppression de session, messages
   d'avertissement vision, `maximum 4 images`, etc.
4. **Erreurs API user-facing** (Python) : validation de config providers
   (`provider inconnu : …`, `chaîne non vide attendue`), erreurs d'inventaire
   ou de cycle de vie (`serveur local …`, `déchargement …`), erreurs web tools.
5. **Chaînes internes / techniques à ne pas traduire** : logs de debug,
   noms de classes CSS, clés de capacités (`attachments.images`, `web.search`),
   noms de providers/modèles, codes de statut, messages de protocole
   (`NEX_AGENT_TOOL_LIMIT`, `NEX_AGENT_RELEASE_BUSY`), prompt système et
   manifestes.

Note : `format.js` porte volontairement les deux jeux de libellés actuels
(`FR_PROMPT_TURN_LABELS`, `FR_CODE_TURN_LABELS`, `EN_TURN_LABELS`,
`FR_STATS_LABELS`, `EN_STATS_LABELS`) ; c'est le point d'ancrage naturel d'un
futur catalogue de libellés UI.

## 3. Proposition de clés et de format `.po`

> **Décision utilisateur (2027-01-02)** : `msgid` = **texte anglais complet**
> (option A retenue) ; aucun fichier de traduction généré pour l'instant, les
> bases servent de référence pour une extraction gettext ultérieure.

- **Langue source = anglais** : les `msgid` gettext seront les phrases EN
  (ou des clés stables si l'équipe préfère des identifiants courts). Deux
  options :
  - **A (recommandée)** : `msgid` = texte anglais complet, domaines gettext
    séparés (`nex-ui`, `nex-backend`) ; extraction simple par marqueur/registre.
  - **B** : clés symboliques (`nex.chat.send`, `nex.errors.provider_unknown`)
    mappées vers EN dans un catalogue source, puis `.po` par langue.
- **Namespaces proposés** : `ui.*` (labels/actions), `status.*`
  (statuts/spinners), `dialog.*` (confirmations/modales), `error.*` (erreurs
  API/validation), `a11y.*` (aria/title), `placeholders.*`.
- **Préparation immédiate sans runtime multilingue** : centraliser les
  libellés dans des catalogues source EN (ou conserver les modules de libellés
  existants comme façade), avec une fonction d'accès unique (`t(key)` simple
  ou constantes), sans chargement de locale ni sélecteur. L'extraction `.po`
  pourra être faite plus tard par un script stdlib (scan des clés/registres).
- **Erreurs backend** : conserver un message EN lisible + optionnellement un
  `code` machine additif (`{"error": "...", "code": "..."}`) pour les tests et
  l'UI ; ne pas casser les contrats HTTP existants (ajout seulement).

## 4. Inventaire détaillé par fichier (extraits)

### Web JS

| Fichier | Exemples de chaînes FR |
|---|---|
| `web/nex_agent/ateliers/code.js` | `Arrêter la génération`, `Envoyer (Ctrl+Entrée)`, `Envoi de la décision…`, `Aucun modèle éligible sélectionné.`, `Session Code supprimée.`, `Échec du tour.`, `Écrire un message d'abord.`, `HITL : auto-session active — revenir au mode strict`, `Accepter ponctuellement`, `Refuser` |
| `web/nex_agent/ateliers/prompt.js` | `connecté au graphe`, `Cette preview est déjà jointe.`, `Copier la réponse brute du LLM`, `Réponse copiée.`, `Aucune réponse assistant à valider.`, `Validation échouée.`, `Prompt validé après reformatage.`, `Ce modèle ne prend pas en charge les images (vision).`, `Maximum 4 images par message.` |
| `web/nex_agent/shared/modal-controls.js` | `Préparation du prompt…`, `Arrêter la génération`, `Envoyer (Ctrl+Entrée)`, `Arrêter` |
| `web/nex_agent/shared/format.js` | libellés FR stats/statuts (`durée`, `E/S`, `estimé`, `Réflexion…`, `Génération…`, `Arrêt…`, `Confirmation requise.`) |
| `web/nex_agent/shared/provider-config.js` | libellés providers/modèles FR (`prêt`, `chargement`, `déchargé`, `échec`, `non vérifié (config)`, `dégradé`, `Modèle … indisponible pour …`, `en échec`) |
| `web/nex_agent/ateliers/chat.js` | quelques libellés FR résiduels (à détailler au T01) |
| `web/nex_loader/index.js` | `Choisir une image depuis le navigateur`, `Voir la galerie d'images`, `Galerie d'images`, `Cette preview est déjà chargée.` |
| `web/nex_agent/index.js` | messages nœud/mini-carte (`Aucun prompt validé — « Open APP » pour chatter puis Valider.`, `Le workflow a besoin d'un prompt validé : chattez puis cliquez Valider.`) |

### Python (messages user-facing / erreurs)

| Fichier | Exemples |
|---|---|
| `nex_agent/providers/adapters.py` | `Le serveur local s'est arrêté pendant le démarrage`, `Le serveur local n'est pas prêt après …`, `modèle demandé …`, `modèle Basalt … en échec` |
| `nex_agent/providers/config.py` | `provider inconnu : …`, `chaîne non vide attendue`, `clé requise manquante « kind »`, `command/directory réservés à lifecycle = "managed"` |
| `nex_agent/providers/resources.py` | `inventaire des modèles polystrata illisible`, `bascule du modèle … impossible`, `déchargement du modèle polystrata …`, `serveur polystrata injoignable …` |
| `nex_agent/web_tools/config.py` | `provider … ne supporte pas la capacité web …`, `clé API absente : variable d'environnement … non définie` |
| `nex_agent/turn_runner.py` | `Modèle sans vision : les images historiques sont remplacées par un placeholder …`, `Un modèle local différent est déjà actif …` |
| `nex_agent/prompts.py` / `prompts/` | déjà EN pour les prompts ; vérifier les messages d'erreur de validation au T01 |
| `nex_agent/__init__.py`, `ateliers/*.py` | labels/descriptions de nœuds et d'ateliers déjà EN, à confirmer |

## 5. Risques et points d'attention

- **Tests statiques/headless** : de nombreuses assertions vérifient des chaînes
  FR exactes (labels, titres, erreurs). Toute traduction doit migrer ces
  assertions (sans perdre la couverture) ; les tests headless simulent aussi
  des textes dans les fixtures.
- **Messages d'erreur backend** : utilisés par des tests et parfois parsés par
  l'UI ; prévoir une migration ordonnée (garder les codes de statut, traduire
  les textes en EN, mettre à jour les assertions).
- **Chaînes dynamiques** : quelques messages interpolés (`{...}`,
  `${...}`) nécessitent des gabarits paramétrés ; conserver les valeurs/args.
- **Périmètre** : ne pas toucher l'hôte SpaghUI ni les prompts système ; les
  READMEs de développement restent en français.
- **Aucune urgence technique** : la traduction est indépendante des
  fonctionnalités ; elle doit rester un PRD séparé pour ne pas polluer les
  diffs de refactoring.

## 6. Suite proposée

1. Valider ce PRD-042 et le choix de format (`msgid` EN vs clés symboliques).
2. T01 : figer l'inventaire complet (script de relevé) et les conventions.
3. T02 : traduire FR→EN les chaînes user-facing des nœuds + migrer les tests.
4. T03 : structurer les libellés en catalogues extractibles et poser le
   garde-fou (aucune nouvelle chaîne FR, clés uniques, extraction `.po`).
5. T04 : docs/runtime/gates/IRL.
