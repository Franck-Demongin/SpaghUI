# Prompt — audit de conformité et de santé

```text
Tu réalises un audit en lecture seule du cadre de travail de <PROJET>.
Référence : <KIT>/PROCESS.md (§0 invariants, §7 hygiène, §10 anti-patterns,
§11 checklist de conformité).

1. Vérifie la checklist §11 point par point (STATUS mince et à jour, AGENTS
   sans duplication, CONVENTIONS datées/motivées, BACKLOG anonyme et propre,
   PRD/tickets/études complets, CHANGELOG, glossaire, hook installé, secrets et
   poids absents de git, reprise à froid possible).
2. Exécute les outils de vérification disponibles (index.py --check, lint.py,
   tests des outils, gates du projet) et rapporte les sorties.
3. Vérifie la cohérence :
   - chaque lien/chemin cité dans AGENTS/CONVENTIONS/SKILL/docs existe ;
   - chaque PRD lancé a son dossier et ses tickets à jour ; aucun ticket en
     cours oublié ni branche fusionnée restante ;
   - **gate PRD** : chaque PRD `validé`/`en cours` porte une date de validation
     explicite de l'utilisateur ; aucun ticket n'a été exécuté avant ; aucun PRD
     `brouillon` n'a de ticket `en cours`/`validé` ;
   - les décisions sont dans PRD/études, pas dans brain/ ; les règles dans
     CONVENTIONS.md ; le vocabulaire dans GLOSSARY.md ;
   - la taille de STATUS.md et du BACKLOG.md reste raisonnable.
4. Classe les constats en :
   - BLOQUANT (viole un invariant ou casse la reprise à froid) ;
   - À CORRIGER (dérive documentaire, règle non appliquée, hygiène) ;
   - SUGGESTION (amélioration de confort).
5. Propose un plan de correction minimal (fichiers exacts, modifications
   concrètes). N'applique aucune modification sans accord explicite.
```
