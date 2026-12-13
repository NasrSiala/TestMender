# Journal d'ingénierie des prompts

Chaque entrée dit ce qui a changé, pourquoi, et l'effet observé. Les exemples few-shot décrivent une carte de bibliothèque inventée : ils ne viennent d'aucun cas C01–C32.

## zs/v1 — 2026-12-06

- **Changement :** appel unique, consignes de périmètre et d'API interdites, sans exemple.
- **Raison :** ligne de base minimale (F-11).
- **Effet :** non mesuré sur qwen2.5-coder : Ollama n'a pas été exécuté sur cette machine. Le schéma `Proposal` est revalidé en Python.

## fs/v1 — 2026-12-06

- **Changement :** deux exemples hors benchmark (renommage de méthode, opérateur arithmétique faux).
- **Raison :** un 7B suit mieux un format qu'il a vu une fois.
- **Effet :** live `R-20261213-181258-090664` sur `qwen2.5-coder:3b` : TRC 1/32, TFR-M 0, TFR-W 0 ; JSON 32/32. Les tests vérifient que le gabarit se rend sur un contexte public.

## cot/v1 — 2026-12-06

- **Changement :** la justification doit suivre quatre étapes avant les modifications.
- **Raison :** séparer le diagnostic de l'édition (US-12).
- **Effet :** non mesuré en live.

## fs/v2 — 2026-12-06

- **Parent :** fs/v1.
- **Changement :** citer l'assertion en échec mot pour mot avant de nommer le fichier modifié.
- **Raison :** les échecs attendus de M3 sont surtout des `search` ambigus. Cette variante vise à les réduire.
- **Effet :** non mesuré en live. Hypothèse : moins de `PATCH_FAILED`. La variante reste disponible (`--variants fs/v2`) ; elle n'entre pas dans les 4 bras de `configs/full.yaml`, qui suit le System Design (zs, fs, fs sans message, cot).

## ma/v1 — 2026-12-06

- **Rôles :** diagnostiqueur (`Diagnosis`), réparateur (`RepairDraftResponse`), critique (`CriticReview`).
- **Changement :** boucle bornée, 2 révisions, 1 retour au diagnostiqueur, 7 appels d'agents. La critique ne voit que le contexte public et le brouillon.
- **Raison :** F-18 / ADR-13. Les tests scriptés couvrent ACCEPT, REVISE jusqu'au budget, et un seul REJECT_VERDICT.
- **Effet :** non mesuré en live (A-01.1 toujours ouverte : pas de taux INVALID_OUTPUT réel).

## Ablation du message de commit

`include_commit_message: [true, false]` ne s'applique qu'aux variantes `fs/*`, pour obtenir les 4 configurations LLM du System Design sans croiser l'ablation avec `zs` et `cot`.
