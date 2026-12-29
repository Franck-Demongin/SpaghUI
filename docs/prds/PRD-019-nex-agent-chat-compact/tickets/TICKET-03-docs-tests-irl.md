# TICKET-03 — Docs, tests, runtime et IRL

- PRD : `PRD-019-nex-agent-chat-compact`
- Statut : terminé
- Dépend de : T02
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : PRD-019 validé le 2026-12-29 ; ticket validé et exécuté en mode autonome.

## Objectif

Documenter, tester, recopier le runtime et valider IRL l'affichage compact
Thinking/tool calls.

## Périmètre

- README `nex_agent` : CoT en accordéon (Prompt/Code, état ouvert, hauteur
  bornée), tool_call éphémère Code (fade, remplacement, retrait fin de tour),
  réponses/cartes d'outils masquées mais conservées en session/audit, HITL
  intact, limites v1.
- `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md`.
- Gates : `.venv/bin/python -m unittest discover -s custom_packs/tests`,
  `.venv/bin/python -m unittest discover -s spaghui_app/tests`, `node --check`
  des JS modifiés, `check_install.py --mode cuda --require-cuda` (ou cpu).
  Audit Playwright headless si disponible (Prompt/Code, CoT replié/déplié,
  ligne éphémère, absence de cartes/réponses).
- Recopie runtime `custom_packs/nex` → `data/custom_nodes/nex/`.
- Recette IRL : Prompt (Thinking replié/déplié, état conservé), Code
  (enchaînement d'appels sans empilement, fade/remplacement du nom, approbation
  HITL, Thinking accordéon, réponses d'outils absentes, rechargement session
  sans cartes d'outils).

## Critères d'acceptation

- [x] PRD-019 et ce ticket validés par l'utilisateur (2026-12-29).
- [x] Documentation à jour ; gates au vert ; runtime recopié.
- [x] Recette IRL visuelle confirmée par l'utilisateur le 2026-12-29
      (Prompt/Code : Thinking replié/déplié, état conservé, ligne
      `tool_call` éphémère/fade/erreur, absence de cartes et réponses d'outils,
      HITL intact, rechargement session).
- [x] PRD/tickets/STATUS/CHANGELOG mis à jour ; commit
      `[PRD-019/TICKET-03]`.

## Notes / décisions

- Gates : `custom_packs/tests` 211/211 OK (dont 3 tests Node/Python Thinking
  et 5 tests ligne éphémère), `spaghui_app/tests` 179/179 OK, `node --check`
  OK, `check_install.py --mode cuda --require-cuda` OK (RTX 5080, CUDA 13.2,
  tesseract absent non bloquant).
- Runtime recopié dans `data/custom_nodes/nex/` (`__pycache__` purgé).
- Audit Playwright headless non exécuté dans ce run ; validation visuelle IRL
  confirmée par l'utilisateur le 2026-12-29.
- Polish post-validation : cartes réponse assistant à largeur fixe (86 %) et
  padding Thinking augmenté (commit `aaf84b9`).
