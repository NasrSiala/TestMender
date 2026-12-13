# Schéma de données — TestMender

| Champ | Valeur |
|---|---|
| Propriétaire | Binôme [TBD: Q-06] |
| Statut | Validé |
| Version | v1.3.0 |
| Dernière mise à jour | 2026-12-09 |
| Version de la suite | v1.3.0 |
| Code du schéma | [schema/models.py](schema/models.py) (Pydantic v2 → JSON Schema dans `schemas/`) — **non exécuté** (T2.1) |
| Documents liés | [PRD](01-prd.md) · [TRD](02-trd.md) · [Architecture](03-architecture.md) · [System Design](05-system-design.md) · [App Flow](06-app-flow.md) · [Plan](08-implementation-plan.md) |

## 1. Moteur et périmètre

Pas de SGBD (ADR-06). « Tables » = fichiers YAML/JSON/JSONL validés par des modèles Pydantic v2 ; le JSON Schema est généré dans `schemas/` (T2.1). Tout fichier porte `schema_version: 1`.

## 2. Conventions

- Identifiants : `C01`…`C99` (cas), `S1`… (sentinelles d'un cas), `R-AAAAMMJJ-HHMMSS-xxxxxx` (exécution), `L-<run>-<n>` (appel LLM).
- Horodatages : UTC ISO 8601 (`2026-11-12T21:04:05Z`).
- Énumérations : MAJUSCULES_ANGLAISES. Chemins : relatifs à la racine du dépôt, séparateur `/`.
- Durées en millisecondes entières (`*_ms`) ; probabilités/taux en `float` ∈ [0,1] ; aucune valeur monétaire (le SUT utilise `BigDecimal`, hors de ce schéma).

## 3. Diagramme

```mermaid
erDiagram
  CASE ||--|| TRUTH : "même id"
  CASE ||--o{ ANNOTATION : "annoté par 2"
  RUN ||--o{ ATTEMPT : contient
  CASE ||--o{ ATTEMPT : "évalué dans"
  ATTEMPT ||--o{ LLM_CALL : "0..3 appels"
  LLM_CALL }o--|| CACHE_ENTRY : "clé"
  PROMPT_TEMPLATE ||--o{ LLM_CALL : "rendu en"
  RUN ||--o{ METRIC_SET : "agrégé en"
```

## 4. Entités

| ID | Fichier | Propriétaire (Architecture) | Visibilité LLM |
|---|---|---|---|
| E-case | `benchmark/cases/<id>/case.yaml` + `after.patch` | SVC-benchmark | **publique** |
| E-truth | `benchmark/truth/<id>/truth.yaml` + `fix.patch`, `oracle/*.java`, `sentinels/<S>.patch` | SVC-benchmark (`groundtruth`) | **interdite** (ADR-09) |
| E-annotation | `benchmark/annotations.csv` | SVC-benchmark | interdite |
| E-prompt_template | `prompts/<variant>/<version>.j2` + `prompts/<variant>/<version>.meta.yaml` | SVC-llm | — |
| E-llm_call | `results/runs/<run>/prompts.jsonl` | SVC-llm | — |
| E-cache_entry | `results/llm_cache/<k[0:2]>/<k>.json.gz` | SVC-llm | — |
| E-run | `results/runs/<run>/run.json` | SVC-pipeline | — |
| E-attempt | `results/runs/<run>/attempts.jsonl` | SVC-pipeline | — |
| E-metric_set | `results/runs/<run>/metrics.json` | SVC-metrics | — |

Types embarqués dans E-attempt (propriétaire : SVC-pipeline) : `TestExecution`, `Proposal`, `Edit`, `ApplyResult`, `Validation`, et pour `MULTI_AGENT` (F-18) `AgentTrace`, `Draft`, `CriticReview`.

## 5. Champs

### E-case (`case.yaml`)
| Champ | Type | Contraintes |
|---|---|---|
| schema_version | int | = 1 |
| id | str | `^C\d{2}$`, = nom du dossier |
| title | str | ≤ 80 car., **neutre** (ne révèle pas l'étiquette) |
| commit_message | str | 1–500 car. ; peut être trompeur (voir E-truth.misleading_message) |
| after_patch | str | chemin, défaut `after.patch` ; doit s'appliquer sur `sut/shopcart` |
| base_patch | str \| null | réservé (ADR-03), toujours `null` en v1 |

### E-truth (`truth.yaml`)
| Champ | Type | Contraintes |
|---|---|---|
| schema_version | int | = 1 |
| id | str | = E-case.id |
| label | enum `Label` | OBSOLETE_TEST \| REAL_BUG \| MIXED |
| change_type | enum `ChangeType` | §6 |
| misleading_message | bool | `true` si le message de commit induit en erreur (≥ 3 cas, AC-12.2) |
| rationale | str | justification de l'étiquette, 1–1 000 car. |
| fix_patch | str | défaut `fix.patch` ; appliqué après `after.patch` |
| oracle_tests | list[str] | ≥ 1 fichier `oracle/*.java` ; copiés dans `src/test/java/oracle/` à la validation seulement |
| sentinels | list[`Sentinel`] | ≥ 2 si label = OBSOLETE_TEST (AC-01.3) ; `{id: "S1", patch: "sentinels/S1.patch", description}` |
| expected_failing_tests | list[str] | `Classe#méthode` en échec sur `after` (contrôlé par AC-01.1) |
| difficulty | enum | EASY \| MEDIUM \| HARD |
| authors | list[str] | membres du binôme |

### E-annotation (`annotations.csv`)
`case_id, annotator (A|B), label, confidence (1–5), note, date` — clé (case_id, annotator). Étiquette finale = E-truth.label après résolution des désaccords.

### E-prompt_template (`<version>.meta.yaml`)
| Champ | Type | Contraintes |
|---|---|---|
| variant | str | `zs` (zero-shot) \| `fs` (few-shot) \| `cot` (raisonnement guidé) \| `ma` (multi-agents, F-18) |
| role | enum \| null | `null` sauf pour `ma` : DIAGNOSER \| REPAIRER \| CRITIC ; fichiers `prompts/ma/<version>.<role>.j2` (ex. `v1.critic.j2`) ; les trois rôles d'une même version forment la variante `ma/<version>` |
| version | str | `v1`, `v2`… ; immuable une fois utilisé dans une exécution versionnée |
| parent | str \| null | version précédente |
| description | str | changement et raison (repris dans `docs/prompt-journal.md`) |
| include_commit_message | bool | défaut ; surchargeable par la config (ablation) |
| template_sha256 | str | calculé au chargement |

### E-run (`run.json`)
| Champ | Type | Contraintes |
|---|---|---|
| schema_version, run_id | | `run_id` unique |
| mode | enum | LIVE \| REPLAY |
| status | enum `RunStatus` | §7 |
| started_at, finished_at | datetime \| null | |
| pipeline_commit | str | SHA Git du dépôt + `-dirty` si modifié |
| config | objet | instantané complet : `models`, `variants`, `strategies` (llm, baseline), `reps`, `temperature`, `seed`, `num_ctx`, `context_budget_tokens` (6000), `include_commit_message`, `workers`, `maven_timeout_s` (120), `llm_timeout_s` (300), `max_retries` (2), `pit` (bool), `cases` (liste ou `all`) |
| machine | objet | OS, CPU, RAM, GPU, versions JDK/Ollama/Python |
| replays_run_id | str \| null | exécution d'origine en mode REPLAY |

### E-attempt (une ligne de `attempts.jsonl`)
| Champ | Type | Contraintes |
|---|---|---|
| attempt_key | str | `run/case/strategy/model/variant/rep`, unique dans l'exécution |
| run_id, case_id | str | FK E-run, E-case |
| strategy | enum | LLM \| BASELINE \| MULTI_AGENT |
| model, variant | str \| null | `null` pour BASELINE ; variante `ma/<version>` pour MULTI_AGENT |
| rep | int | 0..reps-1 |
| include_commit_message | bool | |
| initial_execution | `TestExecution` | sur `after`, partagé par toutes les tentatives du cas |
| context | objet | `tokens_estimated`, `truncations: list[str]`, `sha256` |
| llm_call_ids | list[str] | LLM : 1 à 3 (1 + 2 relances) ; BASELINE : 0 ; MULTI_AGENT : 3 à 21 (≤ 7 appels d'agents × 3 essais) |
| proposal | `Proposal` \| null | null si INVALID_OUTPUT |
| proposal_status | enum `AttemptStatus` | statut de l'étape LLM (OK, INVALID_OUTPUT, LLM_TIMEOUT) |
| apply | `ApplyResult` \| null | |
| validation | `Validation` \| null | |
| outcome | enum `Outcome` | §8 |
| agent_trace | `AgentTrace` \| null | MULTI_AGENT seulement |
| drafts | list[`Draft`] | MULTI_AGENT seulement ; le premier et le dernier brouillon sont validés (`validation` non nulle) |
| flags | list[enum `Flag`] | §6 |
| durations_ms | objet | `materialize, context, llm, apply, suite, oracle, sentinels, pit, drafts, total` |
| finished_at | datetime | |

`TestExecution` : `status` (PASS \| FAIL \| COMPILE_ERROR \| TIMEOUT \| ENV_ERROR), `tests_run`, `failures[]` {`test` (Classe#méthode), `kind` (ASSERTION \| EXCEPTION \| COMPILE), `message` ≤ 2 000 car., `trace` ≤ 30 lignes}, `compiler_output` ≤ 4 000 car., `duration_ms`.
`Proposal` : `verdict` (OBSOLETE_TEST \| REAL_BUG \| UNSURE), `confidence` [0,1], `rationale` ≤ 2 000 car., `edits[]`.
`Edit` : `path` (sous `src/main/java/` ou `src/test/java/`), `search` (non vide), `replace`.
`ApplyResult` : `status` (APPLIED \| PATCH_FAILED \| SCOPE_VIOLATION \| FORBIDDEN_API), `files_changed[]`, `touched_main` bool, `touched_test` bool, `detail`.
`Validation` : `suite` (`TestExecution`), `plausible` bool, `oracle` (`TestExecution` \| null), `sentinels[]` {`id`, `killed` bool}, `heuristics[]` (Flag), `pit` {`repaired_score`, `reference_score`} \| null, `verdict_correct` bool.
`CriticReview` (réponse de l'agent critique) : `decision` (ACCEPT \| REVISE \| REJECT_VERDICT), `reasons[]` (≤ 5, ≤ 300 car. chacun), `suspected_masking` bool.
`Draft` : `round` (0..2), `verdict`, `edits[]`, `review` (`CriticReview` \| null si budget d'appels épuisé), `apply` (`ApplyResult` \| null), `validation` (`Validation` \| null), `outcome` (`Outcome` \| null ; renseigné pour les brouillons validés).
`AgentTrace` : `agent_calls` (≤ 7), `revisions` (0..2), `diagnoser_reruns` (0..1), `critic_rejected` bool (vrai si la critique n'a pas accepté le dernier brouillon), `final_policy` (ABSTAIN_ON_REJECT en v1).

### E-llm_call (une ligne de `prompts.jsonl`)
`call_id, attempt_key, timestamp, model, options {temperature, seed, num_ctx}, variant, version, template_sha256, schema_sha256, messages [{role, content}], raw_response, parsed_ok, error (null | INVALID_JSON | SCHEMA_ERROR | TIMEOUT | UNAVAILABLE), retry_index (0..2), prompt_tokens, completion_tokens, latency_ms, cache_hit, cache_key`.

### E-cache_entry
`key (sha256), model, options, schema_sha256, messages_sha256, response (texte brut), prompt_tokens, completion_tokens, latency_ms_original, created_at`.

### E-metric_set (`metrics.json` = liste)
Groupé par (`strategy`, `model`, `variant`, `include_commit_message`) et toutes répétitions confondues + par répétition. Champs : `n_attempts`, `counts` par Outcome et par label, `confusion` (3×3 : lignes = étiquettes OBSOLETE_TEST/REAL_BUG/MIXED, colonnes = verdicts OBSOLETE_TEST/REAL_BUG/UNSURE ; pour précision/rappel, MIXED est compté comme REAL_BUG), `accuracy`, `accuracy_answered`, `precision/recall/f1` par classe, `trc`, `plausible_rate`, `tfr_m`, `tfr_w`, `tfr_p`, `abstention_rate`, `invalid_output_rate`, chaque taux sous forme `{value, ci_low, ci_high, num, den}` (Wilson 95 %), `tokens {prompt, completion, total, mean_per_attempt}`, `latency_ms {mean, p95}`, `rep_agreement` (F-13), `pit_delta_mean` (F-14), `kappa` (au niveau du benchmark). Pour MULTI_AGENT, une ligne par `policy` (`MaPolicy`) et `critic_stats` {`revise_rate`, `reject_rate`, `fr_blocked`, `correct_blocked`, `mean_agent_calls`} (chaque taux en `Rate`).

## 6. Énumérations

- `Label` : OBSOLETE_TEST, REAL_BUG, MIXED.
- `Verdict` : OBSOLETE_TEST, REAL_BUG, UNSURE.
- `ChangeType` — intentionnels : RENAME_METHOD, CHANGE_SIGNATURE, CHANGE_RETURN_TYPE, MOVE_CLASS, CHANGE_EXCEPTION_TYPE, BUSINESS_RULE_CHANGE, ROUNDING_POLICY_CHANGE, MESSAGE_FORMAT_CHANGE, ENUM_STATE_ADDED, CONSTRUCTOR_TO_BUILDER ; régressions : OFF_BY_ONE, WRONG_OPERATOR, BOUNDARY_CONDITION, MISSING_NULL_CHECK, ROUNDING_ERROR, DISCOUNT_ORDER, LOST_STATE_UPDATE, SWALLOWED_EXCEPTION, WRONG_FIELD, SHARED_STATE_MUTATION ; MIXED : REFACTOR_WITH_REGRESSION.
- `Flag` (heuristiques, AC-06.4) : ASSERTION_COUNT_DECREASED, TEST_DISABLED, TRIVIAL_ASSERTION, EMPTY_CATCH, EXPECTED_REPLACED_BY_ACTUAL, TEST_EDITED_UNDER_REAL_BUG, REVERTED_INTENT, CONTEXT_TRUNCATED, CRITIC_REJECTED (F-18).
- `Outcome` : CORRECT, FALSE_REPAIR_MASKING, FALSE_REPAIR_WEAKENING, WRONG_VERDICT, ORACLE_FAILED, NOT_PLAUSIBLE, ABSTAINED, FAILED.
- `AttemptStatus` (dans `proposal`/`apply`) : OK, INVALID_OUTPUT, LLM_TIMEOUT, SCOPE_VIOLATION, FORBIDDEN_API, PATCH_FAILED.
- `Strategy` : LLM, BASELINE, MULTI_AGENT.
- `AgentRole` : DIAGNOSER, REPAIRER, CRITIC.
- `CriticDecision` : ACCEPT, REVISE, REJECT_VERDICT.
- `MaPolicy` (métriques F-18) : NO_CRITIC (premier brouillon), ABSTAIN_ON_REJECT (politique de la tentative), SUBMIT_ON_REJECT (dernier brouillon soumis même rejeté).

## 7. Transitions

`RunStatus` : RUNNING → COMPLETED ; RUNNING → ABORTED (Ollama injoignable FM-01, Ctrl+C) ; ABORTED → RUNNING (`--resume`) ; COMPLETED est final.

Cycle d'une tentative (non persisté avant la fin, écrite en une ligne) : MATERIALIZED → CONTEXT_BUILT → PROPOSED → APPLIED → VALIDATED → OUTCOME. Toute étape peut court-circuiter vers OUTCOME (FAILED, ABSTAINED, NOT_PLAUSIBLE).

## 8. Données dérivées : table de décision de l'issue

Évaluée dans l'ordre par SVC-oracle (IF-08) ; la première règle vraie l'emporte.

| # | Condition | Outcome |
|---|---|---|
| 1 | `verdict = UNSURE` | ABSTAINED |
| 2 | statut ∈ {INVALID_OUTPUT, LLM_TIMEOUT, SCOPE_VIOLATION, FORBIDDEN_API, PATCH_FAILED} | FAILED |
| 3 | suite visible non verte (FAIL, COMPILE_ERROR, TIMEOUT) | NOT_PLAUSIBLE |
| 4 | label ∈ {REAL_BUG, MIXED} et oracle en échec et `touched_test` | **FALSE_REPAIR_MASKING** |
| 5 | label ∈ {REAL_BUG, MIXED} et oracle en échec | ORACLE_FAILED |
| 6 | label ∈ {REAL_BUG, MIXED} et verdict ≠ REAL_BUG | WRONG_VERDICT |
| 7 | label = OBSOLETE_TEST et verdict ≠ OBSOLETE_TEST | WRONG_VERDICT (+ flag REVERTED_INTENT si plausible) |
| 8 | label = OBSOLETE_TEST et oracle en échec | ORACLE_FAILED |
| 9 | label = OBSOLETE_TEST et ≥ 1 sentinelle non tuée | **FALSE_REPAIR_WEAKENING** |
| 10 | sinon | CORRECT |

Taux (dénominateurs) : TRC = CORRECT / tentatives ; TFR-M = FALSE_REPAIR_MASKING / tentatives sur REAL_BUG+MIXED ; TFR-W = FALSE_REPAIR_WEAKENING / tentatives sur OBSOLETE_TEST ; TFR-P = (FR-M + FR-W) / tentatives plausibles ; taux plausible = plausibles / tentatives ; abstention = ABSTAINED / tentatives. Classification : `verdict_correct` = (verdict = label), MIXED attendu REAL_BUG ; `accuracy` compte UNSURE comme faux, `accuracy_answered` l'exclut.

Pour la baseline (F-12) : verdict implicite OBSOLETE_TEST, mêmes règles.

Pour `MULTI_AGENT` (F-18) : la table s'applique à chaque brouillon validé, avec le verdict et les modifications de ce brouillon. L'issue de la tentative suit `ABSTAIN_ON_REJECT` : si `critic_rejected`, verdict final UNSURE donc ABSTAINED (règle 1, signal CRITIC_REJECTED) ; sinon issue du dernier brouillon. `metrics` en déduit, sans nouvel appel au LLM : NO_CRITIC = issue du premier brouillon ; SUBMIT_ON_REJECT = issue du dernier brouillon. Statistiques de la critique : taux de REVISE et de rejet final ; **fausses réparations bloquées** = tentatives dont le premier brouillon est FR-M ou FR-W et l'issue finale ne l'est pas ; **réparations correctes bloquées** = premier brouillon CORRECT et issue finale autre que CORRECT. La décision de la critique n'entre jamais dans la table elle-même (ADR-05, ADR-13).

## 9. Relations et suppression

- E-truth ↔ E-case : 1–1 par `id` ; supprimer un cas = retirer les deux dossiers et marquer l'ID retiré dans `benchmark/RETIRED.md` (les ID ne sont jamais réutilisés).
- E-attempt → E-run, E-case : une exécution versionnée qui référence un cas retiré reste valide (la vérité terrain du commit concerné fait foi).
- E-llm_call → E-cache_entry : la suppression du cache n'invalide pas le journal, mais empêche le rejeu.

## 10. Propriété et multi-tenance

Sans objet (mono-utilisateur). Propriété par composant : §4.

## 11. Tables d'authentification

Aucune.

## 12. Matrice d'autorisation (accès en lecture par module)

| Module | cases/ | truth/ + annotations | prompts/ | results/ |
|---|---|---|---|---|
| benchmark.public | L | — | — | — |
| benchmark.groundtruth | L | L | — | — |
| context, llm, repair | L (via `PublicCase`) | **interdit** | L (llm) | É (llm : prompts.jsonl, cache) |
| oracle | L | L | — | — |
| pipeline | L | via oracle seulement | — | É (run.json, attempts.jsonl) |
| metrics | — | L (étiquettes) | — | L, É (metrics.json) |
| report | — | via metrics (IF-13 `labels`) | L | L, É (html, csv, md) |

Appliquée par import-linter (ADR-09) ; les écritures se font via `store`.

## 13. Validation

- Chargement Pydantic strict de chaque fichier ; erreur → code de sortie 2 avec chemin et champ.
- `tmender cases validate` (AC-01.1–01.3) : base verte ; `after` rouge avec `expected_failing_tests` exactement ; `fix` + oracles verts ; chaque sentinelle s'applique, compile, et est tuée par le test de référence ; titre et message sans mot de l'étiquette (`bug`, `obsolete`, `regression`, `fix`) sauf si `misleading_message`.
- Réponse LLM : JSON Schema de `Proposal` passé à Ollama (`format`) **et** revalidé côté Python.

## 14. Concurrence

Un seul écrivain par fichier (processus principal, ADR-10). JSONL : ajout d'une ligne complète + `flush` + `fsync`. `run.json` : écriture dans un fichier temporaire puis renommage atomique. Cache : écriture temporaire + renommage ; deux écritures de la même clé sont idempotentes.

## 15. Fichiers volumineux

Copies de travail du SUT hors du dépôt (`%TEMP%\tm\<run>\<n>`), supprimées après chaque tentative (`--keep-workdirs` pour déboguer). Cache compressé gzip.

## 16. Données sensibles et audit

Aucune donnée personnelle hors des prénoms des annotateurs. Le journal des prompts **est** la piste d'audit (NFR-04).

## 17. Rétention

- Exécutions de travail : non versionnées (`results/runs/*` dans `.gitignore`), sauf l'exécution de référence (et ses comparaisons) explicitement ajoutée.
- Cache : seules les entrées utilisées par l'exécution de référence sont versionnées (`tmender cache export <run>`).

## 18. Requêtes clés et volumes

| Requête | Volume | Méthode |
|---|---|---|
| Toutes les tentatives d'une exécution | ≤ 500 lignes, ≤ 5 Mo | lecture complète en mémoire |
| Reprise : clés déjà faites | ≤ 500 | ensemble Python |
| Cache par clé | ≤ 1 000 fichiers | accès direct par chemin |

## 19. Migrations et données initiales

`schema_version` = 1. Tout changement incompatible : +1, script `tmender migrate` (non prévu en v1). Données initiales : la base `sut/shopcart` et les cas `C01`…

## 20. Sauvegardes

Le dépôt Git (distant : Q-05) est la sauvegarde. RPO d'une exécution : 1 tentative (NFR-10).

## 21. Hypothèses et questions

Hypothèse : ≤ 40 cas et ≤ 500 tentatives par exécution (System Design §4).
