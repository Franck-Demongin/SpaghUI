# TICKET-01 — Capacité HITL et switch backend de session

- PRD : `PRD-022-nex-agent-hitl-badge-switch`
- Statut : à faire
- Dépend de : —
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-022 soit
> passé à `validé` et que ce ticket soit validé par l'utilisateur.

## Objectif

Déclarer la capacité HITL par atelier et exposer un switch backend mécanique
entre les deux états de session (`strict` / `auto-session`), persistant et
immédiat pour les tours actifs.

## Périmètre

- `ateliers/base.py` : attribut de classe `hitl: bool = False` et exposition
  dans `Atelier.payload()` ; `CodeAtelier.hitl = True`
  (`ateliers/code.py`), `PromptAtelier` reste `False` ; tests payload.
- Runtime :
  - méthode `set_auto_approve_owned(session_id, enabled, atelier)` (ou nom
    équivalent) : valide atelier HITL + session, applique
    `auto_approve_owned = bool(enabled)`, met à jour les records des tours
    actifs de cette session, ajoute l'audit `approval_mode` (`mode:
    "strict"|"auto_session"`), sauvegarde la session, retourne la session ;
  - conserver `SessionStore` compatible (pas de nouveau format requis) ;
  - suivi des records actifs par tour (ex. `self._turn_records`) avec nettoyage
    dans le `finally` de `_run_turn` pour éviter les fuites ; le worker lit le
    flag à jour dans `_request_approval`.
- Route scopée `POST /api/nex_agent/<atelier>/session/hitl` :
  - body `{"session_id": "...", "auto_approve_owned": true|false}` ;
  - refuse un atelier sans capacité HITL, une session absente/autre atelier ;
  - renvoie la session mise à jour (ou payload équivalent).
- Tests Python : payload `hitl` Code/Prompt ; switch strict→auto et auto→strict
  persisté et relu ; refus Prompt/session invalide ; tour actif voit le
  changement et le commit ne l'écrase pas ; audit `approval_mode` ; non-régression
  HITL existant (option `session`, auto sandbox only).

Hors périmètre : UI, badge, modification des options d'approbation, nouvelle
granularité du flag.

## Plan d'attaque

- Faits : `auto_approve_owned` est stocké par `sessions.py`, lu dans
  `_request_approval` ; `start_turn` charge un record en mémoire par tour ;
  `Atelier.payload()` alimente `/api/nex_agent/providers`.
- Étapes :
  1. Ajouter `hitl` au contrat/payload et aux ateliers.
  2. Ajouter le suivi des records actifs + `set_auto_approve_owned`.
  3. Enregistrer la route scopée + validation des erreurs.
  4. Écrire les tests runtime/routes/session.

## Critères d'acceptation

- [ ] PRD-022 et ce ticket validés par l'utilisateur (date).
- [ ] Capacité HITL exposée : Code=true, Prompt=false.
- [ ] Switch strict ↔ auto-session fonctionne via la route, persiste, audite et
      s'applique au tour actif sans être écrasé au commit.
- [ ] Tests/gates au vert ; commit `[PRD-022/TICKET-01]`.
