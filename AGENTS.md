# AGENTS.md — TestMender

Ces règles s'appliquent à tout agent (IA ou humain) qui travaille dans ce dépôt.

## À lire d'abord
1. `PROGRESS.md` (où en est-on)
2. La tâche visée dans `docs/specs/08-implementation-plan.md` et chaque ID qu'elle cite (US-, AC-, NFR-, SVC-, IF-, ADR-, E-, DF-, FM-, S-, C-)
3. `docs/specs/review.md` (questions ouvertes, décisions)

Ordre de priorité en cas de conflit : PRD > TRD > Architecture > Schéma > System Design > App Flow > Design Brief > Plan. Consigner tout conflit (I-xx) avant d'écrire du code.

## Règles
- Ne travailler que sur une tâche du plan ; rien hors périmètre (PRD §7).
- **Ne jamais exposer `benchmark/truth/`** au LLM : ni dans `context`, ni dans `llm`, ni dans `repair`, ni dans un prompt d'assistant de développement. `lint-imports` et `tests/test_no_leak.py` doivent rester verts.
- Respecter les règles de dépendance de `docs/specs/03-architecture.md` §6.
- Les échecs attendus (test rouge, JSON invalide) sont des statuts, pas des exceptions.
- Aucun secret, aucune API cloud, aucun appel réseau hors `localhost:11434` (sauf `doctor --prefetch`).
- Le modèle tourne entièrement sur le GPU (ADR-15) : ne pas mettre `require_gpu: false` dans une configuration de mesure, ne pas retirer `num_gpu` ni le contrôle `/api/ps`.
- Git : branche `t<id>-<slug>`, commits `T<id>: …`, pas de réécriture de `main`, ne pas committer `results/runs/*` sauf l'exécution de référence.
- Journaliser les prompts utilisés pendant le développement assisté par IA dans `docs/dev-prompt-log.md`.

## S'arrêter et demander si
- une tâche contredit un document ;
- une dépendance interdite semble nécessaire ;
- un choix de pile n'est couvert par aucun ADR ;
- une définition de métrique ou la table de décision des issues (Schéma §8) devrait changer ;
- un test de non-fuite échoue.

## Vérification (avant chaque commit)
```bash
ruff check . && ruff format --check . && lint-imports && pytest -q -m "not slow"
```
SUT : `cd sut/shopcart && ./mvnw -q -o test` (Windows : `mvnw.cmd`).

## Jalons et AAR
À chaque point de contrôle de jalon, **écrire l'AAR dans `docs/specs/aar.md` avant de demander l'approbation**, en vérifiant d'abord les actions ouvertes de l'AAR précédent. Les portes M2 et M6 exigent l'approbation de l'utilisateur.

## Changements
Tout changement de périmètre, de pile, de structure ou de données suit le processus de synchronisation de la suite : document propriétaire d'abord, puis les documents en aval, puis `docs/specs/CHANGELOG.md`.
