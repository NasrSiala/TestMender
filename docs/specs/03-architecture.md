# Architecture — TestMender

| Champ | Valeur |
|---|---|
| Propriétaire | Binôme [TBD: Q-06] |
| Statut | Validé |
| Version | v1.0.0 |
| Dernière mise à jour | 2026-10-26 |
| Version de la suite | v1.0.0 |
| Documents liés | [PRD](01-prd.md) · [TRD](02-trd.md) · [Schéma](04-backend-schema.md) · [System Design](05-system-design.md) · [App Flow](06-app-flow.md) · [Design Brief](07-design-brief.md) · [Plan](08-implementation-plan.md) |

## 1. Objet

Découper TestMender en composants aux responsabilités nettes, fixer qui possède quelles données, quelles dépendances sont permises, et consigner les décisions (ADR).

## 2. Moteurs d'architecture (classés)

1. **Validité de l'évaluation** : la vérité terrain ne doit jamais atteindre le LLM (AC-03.2) ; l'oracle doit être indépendant de la stratégie évaluée.
2. **Reproductibilité** (NFR-03, NFR-02) : rejeu déterministe, résultats recalculables.
3. **Isolation** (NFR-05) : le code généré ne touche que des copies jetables.
4. **Comparabilité** (F-11 à F-15) : stratégies, variantes et modèles interchangeables derrière la même interface.
5. **Simplicité** : un binôme, cinq semaines ; pas de service, pas de base de données.

## 3. Contexte du système

```mermaid
flowchart LR
  U[Étudiant / Enseignant] -->|CLI tmender| TM[TestMender]
  TM -->|POST /api/chat| OL[Ollama local]
  TM -->|mvnw test, PIT| MV[Maven + JDK 21]
  TM -->|git init/apply/diff| GIT[Git]
  TM -->|lit| BM[(benchmark/ + sut/shopcart)]
  TM -->|écrit| RS[(results/)]
```

## 4. Style

Monolithe modulaire Python, organisé en **pipeline d'étapes** avec stratégies interchangeables (motif Strategy pour la réparation, Decorator pour le cache LLM). Un seul processus principal ; un pool de processus pour les exécutions Maven (ADR-10).

## 5. Composants

| ID | Module Python | Responsabilité | Entités possédées | Interfaces fournies | Dépend de |
|---|---|---|---|---|---|
| SVC-cli | `testmender.cli` | Commandes Typer, chargement et fusion de la config, codes de sortie | — | — | SVC-pipeline, SVC-benchmark, SVC-metrics, SVC-report, SVC-doctor |
| SVC-doctor | `testmender.doctor` | Vérifie JDK, Git, Python, Ollama, modèle, disque ; pré-charge `~/.m2` | — | IF-12 | SVC-runner, SVC-llm |
| SVC-benchmark | `testmender.benchmark` (`public`, `groundtruth`, `materialize`, `authoring`) | Charge et valide les cas, matérialise un dépôt Git temporaire par étape, outils de création de cas, annotations | E-case, E-truth, E-annotation | IF-01, IF-02 | SVC-runner (validation) |
| SVC-runner | `testmender.runner` | Lance Maven/PIT avec délai, tue l'arbre de processus, analyse Surefire et compilateur | — (retourne des E-test_execution embarquées) | IF-03 | Maven (IF-11) |
| SVC-context | `testmender.context` | Construit le contexte de réparation sous budget de tokens à partir de la vue publique | — | IF-04 | SVC-benchmark.`public` uniquement |
| SVC-llm | `testmender.llm` | Gabarits de prompts, appel Ollama, cache, rejeu, validation JSON + relances, journal des prompts | E-prompt_template, E-llm_call, E-cache_entry | IF-06 | Ollama (IF-10) |
| SVC-repair | `testmender.repair` | Stratégies (`LlmStrategy`, `NaiveBaselineStrategy`), application des modifications, contrôle de périmètre, API interdites | — (produit E-proposal embarquée) | IF-05, IF-07 | SVC-llm, SVC-context |
| SVC-oracle | `testmender.oracle` | Exécute suite visible, oracles, sentinelles, heuristiques, PIT ; décide l'issue | — (produit E-validation embarquée) | IF-08 | SVC-runner, SVC-benchmark.`groundtruth` |
| SVC-pipeline | `testmender.pipeline` | Orchestration (case × stratégie × modèle × variante × répétition), parallélisme, reprise, écriture des résultats | E-run, E-attempt | IF-09 | SVC-benchmark, SVC-runner, SVC-context, SVC-repair, SVC-oracle, `store` |
| SVC-metrics | `testmender.metrics` | Agrège les tentatives : classification, taux, IC de Wilson, κ, coûts | E-metric_set | IF-13 | `store` (lecture), SVC-benchmark.`groundtruth` (étiquettes) |
| SVC-report | `testmender.report` | HTML autonome, CSV, export Markdown du journal | — | — | SVC-metrics, `store` |
| (lib) `store` | `testmender.store` | Lecture/écriture JSON/JSONL atomique, chemins de `results/` | — (bibliothèque sans propriété) | — | — |

Le SUT ShopCart (`sut/shopcart`) est un **système externe** du point de vue du pipeline.

## 6. Frontières et règles de dépendance

1. `cli` est la seule entrée ; aucun module n'importe `cli`.
2. **`context`, `llm` et `repair` n'importent jamais `benchmark.groundtruth`** (contrat import-linter, ADR-09). Ils ne voient que `PublicCase`.
3. `oracle` et `metrics` sont les seuls lecteurs de `benchmark.groundtruth`.
4. `metrics` ne dépend que des fichiers de résultats et des étiquettes, jamais de `llm` ni de `runner` (NFR-03 : recalculable).
5. `runner` ne connaît ni les cas ni les étiquettes : il exécute une commande dans un répertoire.
6. Pas de cycle ; ordre des couches : `cli` → `pipeline` → (`repair` → `llm`, `context`) / `oracle` → `runner` / `benchmark` → `store`.

```mermaid
flowchart TD
  cli --> pipeline & metrics & report & doctor & benchmark
  pipeline --> benchmark & runner & context & repair & oracle & store
  repair --> llm & context
  oracle --> runner & groundtruth[benchmark.groundtruth]
  context --> public[benchmark.public]
  metrics --> store & groundtruth
  report --> metrics & store
  doctor --> runner & llm
  benchmark --> runner
```

## 7. Interfaces

| ID | Fournisseur → consommateur | Contrat | Erreurs |
|---|---|---|---|
| IF-01 | benchmark → pipeline, context | `load_public(case_id) -> PublicCase` (id, commit_message, after_patch) | `CaseNotFound`, `ManifestInvalid` |
| IF-02 | benchmark → pipeline, oracle | `benchmark.materialize(case_id, stage: before\|after, dest) -> Workspace` (dépôt Git temporaire, commits `before` et `after`) ; `benchmark.groundtruth.materialize_truth(case_id, stage: fix\|sentinel:<id>, dest)` et `load_truth(case_id) -> GroundTruth` (oracle, metrics, validation du benchmark seulement) | `PatchDoesNotApply` |
| IF-03 | runner → oracle, pipeline, benchmark | `run_tests(workspace, selector=None, timeout_s=120, pit=False) -> TestExecution` | jamais d'exception pour un échec de test ; `EnvironmentError` (Maven/JDK absents, FM-10) |
| IF-04 | context → repair | `build_context(public_case, workspace, execution, opts) -> RepairContext` (diff `src/main`, sources du test, échec, signatures, tokens estimés, troncatures) | — |
| IF-05 | repair → pipeline | `RepairStrategy.propose(context) -> Proposal` (verdict, confidence, rationale, edits, status, llm_call_ids) | statut `INVALID_OUTPUT`, `LLM_TIMEOUT` (pas d'exception) ; `LlmUnavailable` remonte (FM-01) |
| IF-06 | llm → repair, doctor | `LlmClient.chat(messages, schema, options) -> LlmResponse` ; implémentations `OllamaClient`, `CachedClient(inner)`, `ReplayClient`, `FakeLlmClient` | `LlmUnavailable`, `LlmTimeout`, `CacheMiss` |
| IF-07 | repair → pipeline | `apply(workspace, proposal) -> ApplyResult` (fichiers modifiés, `SCOPE_VIOLATION`, `FORBIDDEN_API`, `PATCH_FAILED`) | — |
| IF-08 | oracle → pipeline | `evaluate(truth, workspace, proposal, apply_result, opts) -> Validation` (issue selon la table de décision du [Schéma §8](04-backend-schema.md#8-données-dérivées--table-de-décision-de-lissue)) | — |
| IF-09 | pipeline → store / metrics | `attempts.jsonl` (E-attempt), `run.json` (E-run) ; schéma versionné | — |
| IF-10 | Ollama (externe) | `POST /api/chat` `{model, messages, format: <JSON Schema>, options:{temperature, seed, num_ctx}, stream:false}` | HTTP/connexion |
| IF-11 | Maven (externe) | `mvnw -o -q test [-Dtest=…]`, `target/surefire-reports/*.xml`, `mvnw -o pitest:mutationCoverage` | code de sortie, sortie standard |
| IF-12 | doctor → cli | `check(mode: live\|replay) -> list[CheckResult]` | — |
| IF-13 | metrics → report, cli | `compute(run_dir, group_by) -> list[MetricSet]` ; `kappa(annotations) -> float` ; `labels(case_ids) -> dict[str, Label]` (seul accès du rapport aux étiquettes) | — |

Versionnage : chaque fichier porte `schema_version` ; changement incompatible → version majeure de la suite.

## 8. Propriété des données

| Entité | Propriétaire | Lecteurs |
|---|---|---|
| E-case | SVC-benchmark | pipeline, context |
| E-truth | SVC-benchmark (`groundtruth`) | oracle, metrics |
| E-annotation | SVC-benchmark | metrics |
| E-prompt_template | SVC-llm | report (affichage) |
| E-llm_call | SVC-llm | report, metrics (coûts) |
| E-cache_entry | SVC-llm | — |
| E-run | SVC-pipeline | metrics, report |
| E-attempt | SVC-pipeline | metrics, report |
| E-metric_set | SVC-metrics | report, cli |

## 9. Préoccupations transverses

- **Configuration** : Pydantic `Settings` chargé par `cli`, passé explicitement (pas d'état global).
- **Journalisation** : `logging` standard vers `pipeline.log` ; le journal des prompts est une donnée (E-llm_call), pas un log.
- **Temps** : horloge injectable (tests) ; horodatages UTC ISO 8601.
- **Chemins** : `pathlib`, répertoires de travail courts (`%TEMP%\tm\…`) à cause des limites de chemin Windows (FM-14).
- **Erreurs** : les échecs « attendus » (test rouge, JSON invalide) sont des statuts, pas des exceptions ; seules les pannes d'environnement lèvent des exceptions.

## 10. Vue de déploiement

Un seul poste : processus Python principal + jusqu'à `workers` processus Maven/JVM + serveur Ollama local (GPU). Aucun conteneur requis (Docker optionnel, hors périmètre).

## 11. ADR

### ADR-01 — Orchestrateur en Python, SUT en Java
- **Statut** : Accepté (D-02). **Contexte** : le sujet impose JUnit ou pytest ; le binôme veut un SUT Java. Le pipeline manipule du JSON, du HTML et des statistiques.
- **Décision** : pipeline Python 3.10, SUT Java 21 piloté en sous-processus.
- **Alternatives** : tout en Java (une pile, mais JSON/HTML/stats verbeux) ; Kotlin script.
- **Conséquences** : deux chaînes d'outils à installer ; frontière nette entre outil et SUT ; le pipeline n'importe jamais de code Java.
- **À revoir si** : l'enseignant exige une seule pile.

### ADR-02 — Ollama local avec qwen2.5-coder:7b-instruct (Q4_K_M) et sorties structurées
- **Statut** : Accepté (D-04, choix utilisateur du modèle local). **Contexte** : GPU ≥ 8 Go, pas de budget API, besoin de JSON fiable.
- **Décision** : Ollama ≥ 0.5, `format` = JSON Schema de la réponse, `temperature 0`, `seed 42`, `num_ctx 8192` par défaut ; F-15 ajoute un second modèle (Q-08).
- **Alternatives** : llama3.1:8b (moins bon en code) ; deepseek-coder-v2:16b (ne tient pas dans 8 Go) ; API cloud (hors périmètre).
- **Conséquences** : qualité limitée par un modèle 7B ; coût nul ; latence ≈ 20 s/appel (System Design §5).
- **À revoir si** : taux INVALID_OUTPUT > 20 % ou latence p95 > 90 s par appel.

### ADR-03 — Cas = patchs sur une base commune, matérialisés en dépôts Git temporaires
- **Statut** : Accepté. **Contexte** : le benchmark doit être lisible, versionné dans un seul dépôt et reproductible.
- **Décision** : `sut/shopcart` = base ; chaque cas stocke `after.patch` (public) et `fix.patch`, `sentinels/*.patch`, `oracle/*.java` (vérité terrain). Le pipeline crée un dépôt Git temporaire : commit `before` (base), applique `after.patch`, commit `after` avec le message du cas → `git diff before after` réel.
- **Alternatives** : sous-module avec une branche par cas (deux dépôts, clone `--recursive`) ; `git bundle` (opaque à la relecture) ; branches dans le dépôt principal (historique mélangé).
- **Conséquences** : un seul clone ; les cas sont indépendants (pas de chaînage, champ `base_patch` réservé) ; outils de création nécessaires (T2.3).
- **À revoir si** : besoin de cas sur une base différente de la baseline.

### ADR-04 — Modifications en blocs « rechercher/remplacer »
- **Statut** : Accepté. **Contexte** : les petits modèles produisent souvent des diffs unifiés invalides (numéros de ligne, contexte).
- **Décision** : `edits: [{path, search, replace}]` ; `search` doit apparaître exactement une fois.
- **Alternatives** : diff unifié + `git apply` ; fichier complet réécrit (coûteux en tokens, risque de modifications parasites).
- **Conséquences** : PATCH_FAILED mesurable et rare ; heuristiques faciles (on voit l'ancien et le nouveau texte).
- **À revoir si** : PATCH_FAILED > 15 %.

### ADR-05 — Oracle de correction : tests oracle cachés + mutants sentinelles
- **Statut** : Accepté. **Contexte** : « la suite passe » ne prouve rien, c'est justement ce qu'une fausse réparation obtient.
- **Décision** : une réparation est correcte seulement si les tests oracle cachés passent et, pour OBSOLETE_TEST, si le test réparé tue tous les mutants sentinelles. Les heuristiques statiques et PIT sont des signaux complémentaires, pas des juges.
- **Alternatives** : comparaison textuelle au correctif de référence (rejette des réparations équivalentes) ; jugement humain seul (coûteux, subjectif) ; LLM-juge (circulaire).
- **Conséquences** : chaque cas coûte plus à écrire (oracles + ≥ 2 sentinelles) ; l'évaluation est automatique et défendable. Revue humaine d'un échantillon pour estimer les erreurs de l'oracle (T4.8).
- **À revoir si** : l'échantillon humain contredit l'oracle sur > 10 % des tentatives.

### ADR-06 — Stockage en fichiers JSON/JSONL/YAML + JSON Schema (Pydantic)
- **Statut** : Accepté. **Alternatives** : SQLite (requêtes, mais binaire et peu lisible dans Git). **Conséquences** : diff lisible, versionnable ; agrégations en mémoire (volumes faibles, System Design §5). **À revoir si** : > 10 000 tentatives.

### ADR-07 — Maven Wrapper + rapports Surefire XML
- **Statut** : Accepté. **Alternatives** : Gradle (plus lent à froid) ; JUnit Console Launcher (plus rapide, mais compilation à gérer soi-même). **Conséquences** : pas d'installation de Maven ; ~8 s par exécution ; analyse XML standard. **À revoir si** : NFR-02 non tenue → Console Launcher ou `mvnd`.

### ADR-08 — Cache des réponses LLM par empreinte et mode rejeu
- **Statut** : Accepté. **Décision** : clé = `sha256` du JSON canonique `{model, options, schema_hash, messages}` ; `CachedClient` enveloppe `OllamaClient` ; `ReplayClient` lit seulement et lève `CacheMiss`. Cache de l'exécution de référence versionné (gzip). **Alternatives** : versionner seulement les résultats (pas de ré-validation possible) ; enregistrement HTTP type VCR. **Conséquences** : NFR-03 tenue ; le cache rend visible tout changement de prompt (clé différente).

### ADR-09 — Isolation de la vérité terrain
- **Statut** : Accepté. **Décision** : `benchmark/cases/` (public) et `benchmark/truth/` (secret) séparés physiquement ; modules `benchmark.public` / `benchmark.groundtruth` ; contrat import-linter + test vérifiant qu'aucun prompt ne contient de contenu de `truth/`. **Alternatives** : un seul fichier par cas avec des champs filtrés (fuite facile par erreur). **Conséquences** : un peu de duplication d'ID.

### ADR-10 — Étape LLM sérialisée, validations Maven en parallèle
- **Statut** : Accepté (proposé par le System Design §8). **Décision** : un fil producteur pour les appels LLM (1 GPU), file bornée (2 × workers), pool de `workers` processus (défaut 4) pour application + validation. **Alternatives** : tout séquentiel (≈ 7 h pour l'expérience complète) ; LLM parallèle (aucun gain sur 1 GPU, risque d'OOM). **Conséquences** : écriture des résultats par le seul processus principal (pas de concurrence sur les JSONL).

### ADR-11 — Rapport HTML statique (Jinja2, CSS et SVG en ligne)
- **Statut** : Accepté. **Alternatives** : Streamlit (écarté par l'utilisateur) ; graphiques via CDN (viole NFR-06). **Conséquences** : graphiques simples dessinés en SVG à la main (barres avec IC, matrice).

### ADR-12 — Bibliothèques Python : Typer, Pydantic v2, httpx, Jinja2, PyYAML
- **Statut** : Accepté. **Alternatives** : click/argparse, dataclasses + jsonschema, client `ollama` officiel (moins de contrôle sur les délais). **Conséquences** : 5 dépendances d'exécution, épinglées dans `pyproject.toml`.

## 12. Contrôles d'aptitude (fitness checks)

| Contrôle | Commande | Quand |
|---|---|---|
| Pas de fuite de vérité terrain | `lint-imports` + `pytest tests/test_no_leak.py` | à chaque tâche |
| Pas de cycle | `lint-imports` (contrat `layers`) | à chaque tâche |
| Métriques recalculables | `tmender eval <ref> && diff metrics.json` | M5, M6 |
| Isolation | `git status --porcelain sut benchmark` vide après une exécution | M5 |

## 13. Trajectoire d'évolution

Second modèle (F-15) → isolation Docker → autres SUT/langages via une interface `Runner` par écosystème.

## 14. Dette et risques

- L'oracle dépend de la qualité des tests oracle écrits par les étudiants (atténué par la double annotation et la revue d'échantillon).
- Les heuristiques d'affaiblissement sont propres à JUnit 5.

## 15. Hypothèses et questions

Hypothèse : 4 workers tiennent en mémoire (Q-09). Q-08 : second modèle pour F-15.
