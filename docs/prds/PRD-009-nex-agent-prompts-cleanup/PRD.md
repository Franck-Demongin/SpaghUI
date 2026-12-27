# PRD-009 — `nexAgent` : prompts externalisés, hiérarchie des instructions et finalisation du prompt

- Référence : PRD-009
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : brouillon
- Date d'ouverture : 2026-12-27
- Validé par l'utilisateur le : —
- Branche : aucune PR — implémentation locale directe sur `main` (précédent
  pack `nex`)
- Point de reprise global : `STATUS.md` (racine du dépôt)

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-009/TICKET-NN]`.
>
> **Gate PRD (C-003)** : ce PRD est à l'état `brouillon` — proposition.
> Aucune branche, aucun code et aucun commit de ticket avant validation
> explicite de l'utilisateur.

## 1. Contexte et objectif

Le `nexAgent` (PRD-007/008 terminés) dispose d'un chat multi-providers, de
profils `text` / `ideogram46_json`, d'entrées `source_prompt` + `instructions`
et d'une action **Valider** unique dans la zone de composition qui prend le
**dernier** message assistant, le valide puis ferme l'éditeur.

L'utilisateur demande d'intercaler un PRD pour :

1. **Externaliser tous les prompts** utilisés par le nœud (prompts de profils,
   prompts d'étapes, de réparation, de nettoyage, gabarits de composition)
   dans un dossier `/prompts` du nœud, avec un dossier utilisateur optionnel
   dans `data/nex_agent/prompts/` — **aucun prompt codé en dur** dans le code.
2. Définir et documenter la **hiérarchie des instructions** (profil/format,
   instructions utilisateur, prompt d'étape enhancement/formatage, contexte
   `source_prompt`, historique) et la résolution des conflits.
3. Définir le **nettoyage/finalisation du prompt final** avant écriture dans
   le nœud : algorithme déterministe, appel LLM (le modèle déjà chargé) ou
   combinaison des deux.
4. Remplacer le bouton global **Valider** de la zone de message par des
   actions **par réponse** : dans le pied de chaque message de l'assistant,
   alignées à droite, **Copier** puis **Valider/Utiliser**. L'utilisateur peut
   choisir n'importe quelle réponse (pas seulement la dernière) pour produire
   le prompt final, continuer la conversation sans « perdre » un bon prompt
   (ex. un « merci » générique après un excellent prompt), et copier le
   contenu brut dans le presse-papiers.

Faits observés (code actuel) :

- `custom_packs/nex/nex_agent/prompts.py` : prompts **codés en dur**
  (`TEXT_SYSTEM`, `IDEOGRAM_SYSTEM`, `PROFILES`, gabarits
  `Additional instructions:` / `Prompt to improve:` dans
  `compose_system_prompt`, gabarit `repair_prompt_text`).
- `runtime.start_turn` / `repair_prompt` utilisent `compose_system_prompt` ;
  `routes` transmettent `source_prompt` / `instructions` ; le reformatage
  consomme un appel LLM (même provider/modèle/thinking que la session, non
  persisté dans l'historique).
- UI (`web/nex_agent/index.js`) : bouton unique **Valider** dans `.nxa-compose`
  qui prend `lastAssistantText(state)` (dernier message assistant ou tour live),
  appelle `/api/nex_agent/validate`, écrit `prompt` et ferme la modale ; pas de
  bouton Copier ; les messages assistant sont persistés avec `content`,
  `reasoning` optionnel et `stats` optionnel.
- `custom_packs/nex/nex_agent/` ne contient aucun dossier `prompts/` ;
  `data/nex_agent/` contient `settings.toml` et `sessions/` (runtime ignoré
  par git) — aucun dossier de prompts utilisateur aujourd'hui.
- Contraintes PRD-007/008 maintenues : custom node uniquement, pas de
  modification du cœur, pas d'injection MCP, sortie unique `prompt`,
  `process()` déterministe, validation stricte Pydantic-style, secrets hors
  workflows.

## 2. Périmètre

### Inclus

1. **Dossier `/prompts` du nœud + overrides utilisateur** :
   - prompts par défaut versionnés dans `custom_packs/nex/nex_agent/prompts/`
     (copiés dans le runtime avec le pack) : un manifeste décrivant profils et
     fichiers, les prompts système par profil (`text`, `ideogram46_json`), les
     prompts d'étapes (réparation/reformatage, nettoyage/finalisation,
     éventuels gabarits de composition hiérarchique) ;
   - dossier utilisateur optionnel `data/nex_agent/prompts/` (même arborescence
     relative) : un fichier utilisateur **surcharge** le fichier par défaut
     correspondant ; les défauts du nœud restent la base versionnée ;
   - chargement sans redémarrage (lecture au moment de l'usage ou cache par
     mtime), validation (UTF-8, taille bornée, pas de traversée de chemin),
     manifeste validé ; comportement explicite en cas de fichier manquant ou
     invalide (à trancher §5) ;
   - **aucun prompt LLM codé en dur** dans le Python : les chaînes de profil,
     d'étape, de réparation et de nettoyage viennent des fichiers ; le code ne
     garde que la logique de chargement/composition/validation.
2. **Hiérarchie et composition des instructions** :
   - couches ordonnées et documentées (proposition §5) : contrat de
     sortie/format du profil (prioritaire, imposé par le validateur) >
     `instructions` utilisateur du nœud (contenu/style) > prompt de tâche/étape
     (amélioration/formatage/nettoyage) > `source_prompt` comme **données
     contextualisées** (jamais des instructions à obéir) ; l'historique de
     conversation reste du contexte ;
   - gabarits de composition externalisés avec placeholders bornés (ex.
     `{{instructions}}`, `{{source_prompt}}`, `{{previous}}`, `{{errors}}`) ;
   - modes/étapes futurs (enhancement, formatage, nettoyage) branchés sur des
     prompts de tâche externalisés, complémentaires des `instructions`.
3. **Finalisation/nettoyage du prompt final** (déclenché par l'action
   Utiliser/Valider d'une réponse) :
   - **algorithme déterministe** (toujours, sans réseau) : trim, retrait des
     fences Markdown/guillemets englobants, retrait des préfixes méta usuels
     (« Here is… », « Prompt: »…), normalisation des fins de ligne/espaces
     excessifs en préservant la mise en forme utile, extraction/validation
     JSON pour les profils structurés ; erreurs Pydantic-style ; aucun contenu
     inventé ;
   - **étape LLM optionnelle** (à trancher §5) : appel borné au provider/modèle
     déjà chargé (pas de nouveau modèle) avec un prompt de nettoyage
     externalisé, puis **re-validation déterministe** ; jamais de sortie non
     validée écrite dans `prompt` ;
   - résultat : `prompt` final écrit dans le nœud, fermeture de l'éditeur ;
     en cas d'échec, erreurs affichées et éditeur ouvert, rien d'écrit.
4. **Actions par message assistant** (UI) :
   - dans le pied de chaque bulle assistant (messages persistés et réponse
     live terminée), **alignées à droite** : bouton **Copier** (icône, copie
     le contenu brut de cette réponse — sans reasoning ni stats — dans le
     presse-papiers) puis bouton **Valider/Utiliser** ;
   - **Utiliser** prend le contenu de **cette réponse précise** (pas
     forcément la dernière), applique la finalisation/nettoyage selon le profil
     et les entrées courantes, écrit `prompt` et ferme l'éditeur ; le bouton
     global **Valider** de la zone de composition est retiré ;
   - pendant le stream, pas de boutons actifs sur la bulle live (ou désactivés) ;
     pendant une validation, actions désactivées ; les messages d'un
     historique rechargé retrouvent leurs boutons ;
   - continuer la conversation après un bon prompt reste possible sans le
     perdre (on peut valider une réponse antérieure).
5. **Documentation et tests** : README nœud/pack (structure des prompts,
   overrides utilisateur, placeholders, hiérarchie, nettoyage, boutons par
   réponse), tests Python sans GPU/réseau (loader, overrides, manifeste,
   composition hiérarchique, nettoyage déterministe, LLM mocké, routes) et
   JS/headless (boutons par message, Copier, Utiliser une réponse antérieure,
   flux Valider global retiré).

### Exclus (hors périmètre)

- Modification du cœur ; nouveaux providers ; vision ; outils agentiques
  (ETUDE-001 R2–R9) ; refonte complète de la modale ; édition de prompts
  depuis l'UI (les fichiers restent édités à la main) ; nouveaux profils de
  sortie (FIBO VGL reste backlog) ; historique/limites de sessions inchangés.
- Toute écriture automatique dans `prompt` sans action explicite de
  l'utilisateur.

## 3. Contraintes techniques

- Pack `custom_packs/nex/nex_agent/` + web + tests + docs ; runtime copié dans
  `data/custom_nodes/nex/` ; aucune modification du cœur.
- Les prompts par défaut vivent dans le pack (copiés au runtime) ; les
  overrides utilisateur dans `data/nex_agent/prompts/` (ignoré par git ; chemin
  surchargeable éventuellement via `NEX_AGENT_PROMPTS` à trancher §5).
- Chemins confinés aux racines autorisées, pas de `..`, fichiers UTF-8 bornés
  (ex. 256 Kio), manifeste validé fail-fast.
- Aucun secret dans les prompts/fichiers ; aucun appel réseau dans le
  nettoyage déterministe ; appel LLM de nettoyage borné (même provider/modèle,
  timeout/max tokens, une tentative, non persisté dans l'historique de chat),
  désactivable.
- Compatibilité : workflows/sessions existants (`prompt`, `source_prompt`,
  `instructions`, messages avec/sans `stats`) inchangés ; sortie unique
  `prompt` et `process()` déterministes inchangés.
- Tests : `unittest` pack + cœur, JS `node --input-type=module --check`, smoke
  headless ; pas de GPU requis pour les tests.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Édition/CRUD des prompts depuis la modale | backlog | Les fichiers restent édités à la main ; un éditeur UI pourra suivre. |
| Profils de sortie supplémentaires (FIBO VGL) | backlog (ETUDE-001) | Bénéficieront du dossier `prompts/` et de la hiérarchie. |
| Nettoyage LLM systématique sans option | à trancher §5 | Coût/latence/risque de réécriture ; le déterministe reste la base. |
| Historique/version des prompts utilisateur | backlog | Fichiers locaux simples d'abord. |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Cadre | tranché (utilisateur) | PRD intercalé pour externaliser les prompts, hiérarchiser les instructions et définir le nettoyage final. | 2026-12-27 |
| 2 | Externalisation | tranché (utilisateur) | Aucun prompt codé en dur ; dossier `/prompts` du nœud + dossier utilisateur optionnel dans `data/nex_agent/prompts/`. | 2026-12-27 |
| 3 | Nettoyage final | à trancher | Déterministe seul, LLM (modèle déjà chargé) seul, ou hybride déterministe + LLM optionnel ? Proposition : déterministe toujours + étape LLM optionnelle bornée, re-validée. | 2026-12-27 |
| 4 | Actions par réponse | tranché (utilisateur) | Pied de chaque réponse assistant aligné à droite : **Copier** puis **Valider/Utiliser** ; suppression du bouton Valider global ; choix de n'importe quelle réponse. | 2026-12-27 |
| 5 | Hiérarchie | proposition | Ordre : contrat de format/profile > `instructions` utilisateur > prompt d'étape > `source_prompt` (données). Les conflits de format sont tranchés par le validateur. | 2026-12-27 |
| 6 | Overrides utilisateur | proposition | `data/nex_agent/prompts/` même arborescence que `prompts/` ; un fichier utilisateur remplace le défaut ; surcharge invalide → erreur explicite (pas de repli silencieux) ; rechargement par mtime/à chaque usage. | 2026-12-27 |
| 7 | Format prompts | proposition | Manifeste TOML/JSON (profils → fichiers + validateur) ; fichiers texte/Markdown ; placeholders `{{instructions}}`, `{{source_prompt}}`, `{{previous}}`, `{{errors}}` ; validation fail-fast. | 2026-12-27 |
| 8 | Déclencheur LLM nettoyage | proposition | Option par nœud/profil (désactivée par défaut ? à confirmer) ou bouton de validation ; le LLM reçoit la réponse choisie + prompt de nettoyage, la sortie est re-validée ; en échec, rien n'est écrit. | 2026-12-27 |
| 9 | Copier | proposition | Copie le **contenu brut** de la réponse (sans reasoning/stats), même si la réponse n'est pas valide pour le profil. | 2026-12-27 |
| 10 | Branche | proposition | Implémentation locale directe sur `main`, commits `[PRD-009/TICKET-NN]`. | 2026-12-27 |

Points à confirmer à la validation : #3, #5–#9 (défauts proposés sauf objection).

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Prompt store externalisé + overrides](tickets/TICKET-01-prompt-store.md) | — | à faire |
| T02 | [Hiérarchie et composition des instructions](tickets/TICKET-02-hierarchie-instructions.md) | T01 | à faire |
| T03 | [Finalisation/nettoyage du prompt](tickets/TICKET-03-nettoyage-final.md) | T01, T02 | à faire |
| T04 | [Actions Copier/Utiliser par réponse](tickets/TICKET-04-ui-actions-reponses.md) | T03 | à faire |
| T05 | [Intégration runtime, docs et validation IRL](tickets/TICKET-05-integration-irl.md) | T01–T04 | à faire |

### Vérification finale du PRD

- [ ] PRD validé par l'utilisateur avant l'exécution des tickets (date : …).
- [ ] Tous les tickets validés (gate au vert, commit référencé).
- [ ] Critères observables : prompts 100 % externalisés + overrides
      utilisateur effectifs ; hiérarchie appliquée et testée ; nettoyage
      final déterministe (et LLM si activé) validé ; Copier/Utiliser par
      réponse fonctionnels sur réponses antérieures et sessions rechargées ;
      bouton Valider global retiré ; tests pack/cœur/JS verts ; compatibilité
      workflows/sessions existants.
- [ ] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, READMEs, PRD).
- [ ] Validation IRL utilisateur.

## 7. Validation et clôture

Non implémenté — PRD en `brouillon`.
