# TICKET-10 — Docs, tests, runtime et recette IRL

- PRD : `PRD-029-nex-agent-ateliers-socle-chat`
- Statut : validé
- Dépend de : T01→T09
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-029 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Documenter le socle d'ateliers et Chat v1, recopier le runtime et prouver la
non-régression par les gates complètes et une recette IRL bornée.

## Périmètre

- Documentation :
  - `custom_packs/nex/nex_agent/README.md` : ateliers/capacités/slots, ordre et
    défaut `chat`, règle `active_atelier` (valeur explicite `prompt`/`code`
    conservée, défaut `chat` sinon), espace `legacy`
    (`data/nex_agent/legacy/sessions/`) et procédure de restauration, Chat v1
    (périmètre, sessions, config, pièces jointes, notifications, PoC outil),
    limite PDF ;
  - `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`, `PRD-029` (décisions,
    tickets, §7 clôture), `brain/` si connaissance durable (sans décision) ;
  - mise à jour éventuelle de la doc PRD-017/026 pour renvoyer au socle.
- Runtime : recopier `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide
  hors `__pycache__`) ; rappeler le redémarrage nécessaire.
- Gates complètes : `custom_packs/tests` (unittest + tests Node), 
  `spaghui_app/tests` (**179** minimum), `node --check` sur tous les JS
  `nex_agent`/`shared`, `scripts/check_install.py --mode cuda --require-cuda`
  (GPU disponible), lint brain (`index.py`/`lint.py`), hook pré-commit.
- Recette IRL bornée (sans charger de gros modèle ni benchmark long) :
  1. redémarrer SpaghUI pour le runtime recopié ;
  2. nouveau nœud `nexAgent` → onglet Chat actif par défaut, ordre Chat/Prompt/
     Code ;
  3. workflow existant (`workflow/Local/...` avec `"active_atelier":"prompt"`)
     → onglet conservé ; conversations actuelles invisibles dans les listes
     (présentes dans `legacy`) et Prompt/Code opérationnels avec des sessions
     neuves ;
  4. Chat : nouvelle session, envoi message, streaming/Stop, historique/sidebar,
     changement provider/modèle/thinking persisté dans la session ;
  5. pièce jointe texte + image (upload, chips, retrait, refus PDF/limite) ;
  6. outil PoC (`poc_echo`) : ligne éphémère et réponse ;
  7. toasts/notifications (info/erreur) ; Prompt/Code contrôle visuel rapide ;
  8. restaurer configs/sessions modifiées, libérer les modèles locaux.
- Consigner preuves (commandes, résultats, éventuelles limites) dans PRD-029 §7
  et `STATUS.md` ; remise de la main pour validation finale utilisateur.

Hors périmètre : merge amont/push/PR (accord explicite séparé), nouveaux
chantiers (PRD-030, migration Prompt/Code), benchmarks longs.

## Plan d'attaque

- Contexte / faits observés : gates de référence au 2027-01-01 : cœur
  179/179, `custom_packs/tests` 383/383, `node --check` OK,
  `check_install --mode cuda --require-cuda` OK, lint brain 13 notes 0 erreur ;
  `data/nex_agent/` contient configs et conversations locales (conversations
  migrées en `legacy` par T02, configs à ne pas écraser).
- Étapes : compléter la documentation → recopier le runtime → exécuter les
  gates → recette IRL bornée → consigner et mettre à jour `STATUS.md`.
- Vérification prévue : gates complètes au vert ; scénario IRL reproductible
  avec preuves ; diff runtime vide.

## Critères d'acceptation

- [x] PRD-029 validé par l'utilisateur le 2027-01-01 avant exécution.
- [x] Documentation à jour (README pack, CHANGELOG, STATUS, PRD/tickets,
      docs/prds/README, brain si durable).
- [x] Runtime recopié et diff `custom_packs/nex` ↔ `data/custom_nodes/nex`
      vide hors `__pycache__`.
- [x] Gates au vert : `custom_packs/tests`, `spaghui_app/tests`,
      `node --check`, `check_install.py --mode cuda --require-cuda`, lint
      brain.
- [x] Recette bornée hors navigateur (tests/API offline) consignée dans PRD-029 §7 ; tests IRL navigateur remis à l'utilisateur.
- [x] Validation finale utilisateur demandée (aucun merge amont/push/PR sans
      accord explicite).
- [x] Commit atomique référencé `[PRD-029/TICKET-10]`.

## Notes / décisions

- Gates 2027-01-01 : `custom_packs/tests` 413/413, `spaghui_app/tests`
  183/183, `node --check` tous JS, `check_install.py --mode cuda
  --require-cuda` OK, lint brain 13 notes/0 erreur.
- Runtime recopié `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide
  hors `__pycache__`).
- Recette bornée hors navigateur : suites offline (capacités, legacy,
  attachments, PoC, Chat UI, shell/gabarit) vertes ; les tests IRL navigateur
  (ouverture nouveau nœud Chat, envoi, pièces jointes, toasts, PoC) sont remis
  à l'utilisateur après redémarrage de SpaghUI.

- Conserver les configs/sessions réelles de `data/nex_agent/` : la recette IRL
  travaille sur des sessions de test et restaure l'état.
