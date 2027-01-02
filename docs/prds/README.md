# docs/prds/ — initiatives produit / tech / docs

PRD et tickets des initiatives **produit**, **tech** ou **docs**. Les initiatives
de nature `process` (méthode, outillage, harness, skills, brain) vivent dans
[`../process/`](../process/README.md).

- **Numérotation globale partagée** avec `docs/process/` : un seul compteur
  `PRD-NNN` (prochain libre = max des deux arbres + 1 ; jamais réutilisé).
  Le dossier porte la nature, pas un préfixe (cf. `CONVENTIONS.md` C-004/C-008).
- **Template** : [`../templates/PRD.md`](../templates/PRD.md) et
  [`../templates/TICKET.md`](../templates/TICKET.md).
- Lancées depuis le vivier `BACKLOG.md` ; procédure de lancement en tête du
  `BACKLOG.md`. **Lancement sur accord explicite de l'utilisateur (C-003)** ; un
  PRD naît `brouillon` (tickets `à faire`) et aucun ticket n'est exécuté avant
  son passage à `validé`.

## Tests et gates d'un PRD

- **Par ticket** : set de tests ciblé couvrant le périmètre modifié (commandes
  exactes listées dans le ticket), `node --check` sur les JS touchés,
  `test_nex_design_tokens.py` si du CSS change, `scripts/check_status.py`.
- **Batterie complète** : au ticket de finalisation du PRD (`custom_packs/tests`,
  `spaghui_app/tests`, `node --check` global, `check_install.py`, lint brain,
  `check_status.py`) et dès qu'un ticket modifie un contrat partagé (module
  `shared/`, gabarit/CSS commun, API/runtime) → inclure les tests des
  consommateurs concernés.
- **Fidélité du test** : les harnais headless reproduisent l'environnement réel
  (CSS hôte `spaghui_app/web/style.css` inclus) ; chaque bug corrigé garde une
  assertion de non-régression.

## Initiatives

| Réf | Titre | Nature | État | Dernière maj |
|---|---|---|---|---|
| PRD-001 | Finitions UI minimales (labels de champs, hygiène des contrôles) | feat | terminé | 2026-12-23 |
| PRD-002 | PoC custom node « Hello Image Info » | feat | abandonné (PoC supprimé 2026-12-26) | 2026-12-26 |
| PRD-003 | Pack custom node `nex` et nœud `nexLoader` (source image MCP) | feat | terminé (validé IRL 2026-12-26) | 2026-12-26 |
| PRD-004 | Nœud `nex_ksampler` : KSampler Krea 2 FP8 scaled | feat | terminé, validé IRL (2026-12-27) | 2026-12-27 |
| PRD-005 | Optimisation du KSampler Krea 2 FP8 scaled (`nex_ksampler`) | feat | suspendu (remplacé par PRD-006, exploration négative) | 2026-12-26 |
| PRD-006 | Matmul FP8 natif pour Krea 2 FP8 scaled (`nex_ksampler`) | feat | terminé (validé IRL 2026-12-26) | 2026-12-26 |
| PRD-007 | `nexAgent` minimal : PoC de système agentique en custom node | feat | terminé, validé IRL (2026-12-27) | 2026-12-27 |
| PRD-008 | `nexAgent` : entrées prompt/instructions, polish UI et statistiques | feat | terminé, validé IRL (2026-12-27) | 2026-12-27 |
| PRD-009 | `nexAgent` : prompts externalisés, hiérarchie des instructions et finalisation | feat | terminé | 2026-12-27 |
| PRD-010 | `nexAgent` : ingestion d'images (sélecteur éditeur + capacité vision) | feat | terminé | 2026-12-27 |
| PRD-011 | `nexAgent` : bouton « Ajouter le rendu » (dernier résultat image du workflow) | feat | terminé | 2026-12-27 |
| PRD-012 | `nexAgent` : provider Basalt géré (déchargement à la demande, cycle de vie du serveur) | feat | terminé (validé IRL 2026-12-28) | 2026-12-28 |
| PRD-013 | `nexLoader` : sélecteur de fichier natif navigateur/OS à la place de Tkinter | feat | terminé (validé IRL 2026-12-28) | 2026-12-28 |
| PRD-014 | `nexLoader` : charger le dernier rendu du workflow (module partagé avec `nexAgent`) | feat | terminé (validé IRL 2026-12-28) | 2026-12-28 |
| PRD-015 | `nexLoader` : galerie d'images du workflow (modale entrées + previews) | feat | terminé (validé IRL 2026-12-28) | 2026-12-28 |
| PRD-016 | Favicon SVG de l'éditeur (monogramme SU) | feat | terminé (validé visuellement 2026-12-29) | 2026-12-29 |
| PRD-017 | `nexAgent` : socle d'ateliers et outillage (v1) | feat | en cours — implémentation livrée, validation IRL en attente | 2026-12-29 |
| PRD-018 | `nexAgent` : rendu Markdown incrémental des réponses | feat | en cours — implémentation livrée, validation IRL en attente | 2026-12-29 |
| PRD-019 | `nexAgent` : affichage compact du Thinking et des tool calls | feat | terminé (validé IRL 2026-12-29) | 2026-12-29 |
| PRD-020 | `nexAgent` : auto-scroll intelligent et badge dernier message | feat | terminé (validé IRL 2026-12-29) | 2026-12-29 |
| PRD-021 | `nexAgent` : segments ordonnés thinking / réponses par étape | feat | terminé (validé IRL 2026-12-29) | 2026-12-29 |
| PRD-022 | `nexAgent` : badge HITL permanent et switch de session | feat | en cours — implémentation livrée, validation IRL en attente | 2026-12-29 |
| PRD-023 | `nexAgent` : observabilité du contexte (étape 0, lecture seule) | feat | terminé (validé IRL 2026-12-30) | 2026-12-30 |
| PRD-024 | `nexAgent` : compaction du contexte façon PI | feat | terminé (validé IRL 2026-12-30) | 2026-12-30 |
| PRD-025 | `nexAgent` : récupération des ressources référencées après compaction | feat | terminé (validé IRL 2026-12-30, révision pilotage modèle) | 2026-12-30 |
| PRD-026 | `nexAgent` : propriété des sessions par atelier et configuration unique | feat | en cours — T04 livré, validation finale en attente | 2026-12-30 |
| PRD-027 | `nexAgent` : socle providers, inventaire et capacités par modèle | feat | terminé (validé IRL 2026-12-31) | 2026-12-31 |
| PRD-028 | `nexAgent` : cycle de vie serveur, ressources et UI providers | feat | en cours — T01→T06 livrés, validation finale IRL en attente | 2026-12-31 |
| PRD-029 | `nexAgent` : socle d'ateliers partagé et atelier Chat v1 | feat | terminé (validé IRL 2027-01-01) | 2027-01-01 |
| PRD-030 | `nexAgent` : outils web du Chat (Ollama/Tavily) | feat | terminé (validé IRL 2027-01-01) | 2027-01-01 |
| PRD-031 | `nexAgent` Chat : finaliser la section Sessions et l'historique | feat | terminé (validé IRL 2027-01-01, amendements UI appliqués) | 2027-01-01 |
| PRD-032 | `nexAgent` UI : badge provider/modèle et menu deux colonnes | feat | terminé (validé IRL 2027-01-01) | 2027-01-01 |
| PRD-033 | `nexAgent` Chat : recherche et pagination des sessions | feat | terminé (validé IRL 2027-01-01) | 2027-01-01 |
| PRD-034 | `nexAgent` Chat : navigation verticale de message en message | feat | terminé (validé IRL 2027-01-02, amendements appliqués) | 2027-01-01 |
| PRD-035 | `nexAgent` Chat : actions des messages (copie et édition utilisateur) | feat | terminé (validé IRL 2027-01-02) | 2027-01-02 |
| PRD-036 | `nex` : pack d'icônes SVG centralisé dans les assets web | feat | terminé (validé IRL 2027-01-02) | 2027-01-02 |
| PRD-037 | `nex` : refactorisation de la structure web du pack | tech | terminé (validé IRL 2027-01-02) | 2027-01-02 |
| PRD-038 | `nexAgent` Chat : affichage des pièces jointes dans les messages | feat | terminé (validé IRL 2027-01-02) | 2027-01-02 |
| PRD-039 | `nex` : design tokens CSS, fondation de thèmes et extraction des styles | tech | terminé (validé définitif 2027-01-02) | 2027-01-02 |
| PRD-040 | `nexAgent` UI : dégraissage de `index.js` et mutualisation des ateliers | tech | terminé (validé définitif 2027-01-02) | 2027-01-02 |
| PRD-041 | `nexAgent` runtime : décomposition de `AgentRuntime` et purge du code mort | tech | terminé (validé définitif 2027-01-02) | 2027-01-02 |
| PRD-042 | `nex` : cartographie des chaînes, alignement English-first et préparation i18n | tech | validé (msgid EN) — exécution non lancée, priorités | 2027-01-02 |
| PRD-043 | `nexAgent` Chat : dégagement du rail par décalage de la carte utilisateur | feat | terminé (validé 2027-01-02) | 2027-01-02 |
| PRD-044 | `nexAgent` Chat : composeur de pièces jointes unifié (bouton `+`, sélecteur mixte, carte badges) | feat | terminé (validé définitif 2027-01-02) | 2027-01-02 |
| PRD-045 | `nexAgent` Chat : édition des messages utilisateur avec composeur unifié et pièces jointes éditables | feat | terminé (validé définitif 2027-01-02) | 2027-01-02 |
| PRD-046 | `nexAgent` : métadonnées des modèles dans le sélecteur providers/models | feat | terminé (validé définitif 2027-01-02) | 2027-01-02 |
| PRD-047 | `nexAgent` : barre de recherche mutualisée, recherche de modèles et header du menu | feat | terminé (validé définitif 2027-01-02) | 2027-01-02 |
| PRD-048 | `nexAgent` Chat : recherche des sessions dans le header de la sidebar | feat | terminé (validé définitif 2027-01-02) | 2027-01-02 |
| PRD-049 | `nexAgent` Chat : recherche des sessions limitée au titre | feat | terminé (validé définitif 2027-01-02) | 2027-01-02 |
| PRD-050 | `nexAgent` : composant Toast et hiérarchie des messages d'information | feat | terminé (validé définitif 2027-01-02) | 2027-01-02 |

<!-- Une ligne par PRD au lancement, état tenu à jour (brouillon / validé /
     en cours / terminé / mergé). Le détail des tickets reste dans le dossier. -->
