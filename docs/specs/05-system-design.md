# System Design — TestMender

| Champ | Valeur |
|---|---|
| Propriétaire | Binôme [TBD: Q-06] |
| Statut | Validé |
| Version | v1.3.0 |
| Dernière mise à jour | 2026-12-09 |
| Version de la suite | v1.3.0 |
| Documents liés | [PRD](01-prd.md) · [TRD](02-trd.md) · [Architecture](03-architecture.md) · [Schéma](04-backend-schema.md) · [App Flow](06-app-flow.md) · [Plan](08-implementation-plan.md) |

## 1. Cibles et preuves

| NFR | Cible | Preuve ici | Test (Plan) |
|---|---|---|---|
| NFR-01 | Tentative live p95 ≤ 180 s (hors PIT) | DF-01 : moyenne ≈ 69 s, p95 ≈ 150 s | T5.4 |
| NFR-02 | Rapport ≤ 1 min ; ré-validation `reference` ≤ 15 min | DF-04 ≈ 10 s ; DF-02 ≈ 11 min avec 4 workers | T5.5, T6.3 |
| NFR-03 | Rejeu déterministe | DF-02 : aucune source d'aléa hors cache ; agrégations triées | T5.6 |
| NFR-04 | 100 % des appels journalisés | DF-01 étape 5 : journalisation avant/après chaque appel, y compris cache | T3.6 |
| NFR-05 | Isolation + délai 120 s | FM-08, FM-09 ; copies jetables | T5.3 |
| NFR-08 | Prompt ≤ 6 000 tokens | §6, FM-06 | T3.4 |
| NFR-10 | RPO 1 tentative | §7, FM-12 | T5.3 |
| NFR-11 | Tentative `MULTI_AGENT` p95 ≤ 360 s, ≤ 7 appels d'agents | DF-06 : moyenne ≈ 77 s, p95 ≈ 301 s ; budget d'appels borné par la config | T4.11 |

## 2. Modèle de charge

| Paramètre | Valeur | Source |
|---|---|---|
| Cas | 32 (cible PRD ≥ 30) | G-1 |
| Config `reference` | 1 modèle × `fs/v1` × 1 répétition × message de commit inclus + baseline | `configs/reference.yaml` |
| Config `full` | 3 variantes (`zs`, `fs`, `cot`) + ablation du message sur `fs` = 4 configs LLM × 3 répétitions + baseline | `configs/full.yaml` |
| Config `models` (P2) | 2e modèle × meilleure variante × 3 répétitions | F-15 |
| Config `agents` (P2) | `MULTI_AGENT` `ma/v1` × même modèle × 3 répétitions × message de commit inclus ; comparée à la meilleure variante LLM de `full` (mêmes cas, mêmes répétitions) via `report --compare` | F-18 |
| Appels d'agents / tentative `MULTI_AGENT` | ≈ 4,3 en moyenne (3 minimum, 7 maximum) + 15 % de relances JSON ≈ 5 appels | hypothèse : 60 % des premiers brouillons acceptés, 10 % de retours au diagnostiqueur |
| Tokens / appel d'agent | diagnostiqueur : prompt ≈ 3 500, réponse ≈ 200 ; réparateur : ≈ 3 800 / 600 ; critique : ≈ 4 200 (contexte + modifications) / 250 | estimation |
| Appels LLM / tentative | 1,2 en moyenne (hypothèse : 15 % de relances) | à mesurer en T3.11 |
| Tokens / appel | prompt ≈ 3 500 (≤ 6 000), réponse ≈ 600 | estimation |

Tentatives : `reference` = 32 LLM + 32 baseline = **64** ; `full` = 32 × 4 × 3 = 384 LLM + 32 baseline = **416** ; `models` = 96 ; `agents` = 32 × 3 = **96**.

## 3. Hypothèses de performance (machine de référence)

| Opération | Moyenne | p95 | Base de l'estimation |
|---|---|---|---|
| Appel LLM 3B Q4 (RTX 2050, 4 Go, 100 % GPU) | 20 s | 45 s | hypothèse D-09 : évaluation du prompt ~1 000 tok/s (~4 s) + génération ~40 tok/s × 600 tokens (~15 s) ; à mesurer en T7.2 |
| `mvnw -o -q test` (suite complète, ~60 tests) | 8 s | 12 s | démarrage JVM + compilation incrémentale |
| `mvnw -o -q test -Dtest=<Classe>` | 6 s | 9 s | |
| Matérialisation (copie + `git init` + `git apply`) | 2 s | 3 s | |
| PIT sur une classe de test | 60 s | 90 s | hors NFR-01 |

À **mesurer** en T3.11 ; si la moyenne réelle dépasse l'hypothèse de plus de 50 %, reprendre §5 et l'ADR-02.

## 4. Estimations de capacité

**Temps d'une tentative live** (DF-01) = matérialisation 2 + contexte 0,5 + LLM 1,2 × 20 = 24 + application 0,5 + suite 8 + oracle 6 + sentinelles (OBSOLETE_TEST : 2,5 × 6 = 15 ; moyenne pondérée ≈ 9) + écriture 0,1 ≈ **50 s** de travail, dont 26 s côté LLM. L'exécution initiale sur `after` (8 s) est faite **une fois par cas** et partagée.
Avec une moyenne plus prudente (sentinelles à 15 s, 3 s de pauses) : **≈ 69 s**. p95 : LLM 2 × 45 = 90 s (une relance) + Maven 12 + 9 + 3 × 9 = 48 s + 5 s ≈ **150 s ≤ 180 s** (NFR-01).

**Expérience `full` en live** : l'étape LLM est sérialisée (1 GPU) et la validation se fait en parallèle (ADR-10), donc durée ≈ max(LLM, Maven / workers) = max(384 × 24 s ≈ 2,6 h ; 416 × 35 s / 4 ≈ 1 h) ≈ **2,6 h + amorçage** → ≈ **3 h**, de nuit.

**Rejeu `reference`** (DF-02) : LLM ≈ 0 ; Maven ≈ 64 × 40 s / 4 workers ≈ **11 min** (marge de 4 min sur NFR-02). Avec 2 workers (RAM 8 Go, Q-09) : ≈ 21 min → NFR-02 non tenue ; repli : `--cases` réduit ou JUnit Console Launcher (ADR-07).

**Mémoire** : 4 JVM Maven × ~600 Mo + Python ~300 Mo + Ollama ~1 Go de RAM (modèle 3B en VRAM ≈ 2,5 Go avec le cache de contexte, sur 4 Go) ≈ **3,7 Go** → OK avec 16 Go.

**Stockage** : `prompts.jsonl` ≈ 1,2 appel × 20 Ko × 416 ≈ 10 Mo par expérience `full` ; `attempts.jsonl` ≈ 416 × 10 Ko ≈ 4 Mo ; cache gzip ≈ 2 Mo pour `reference`. Copies de travail ≈ 6 Mo chacune, au plus `workers + 2` présentes en même temps. Versionné : ≈ 20 Mo au total → acceptable dans Git.

**Tentative `MULTI_AGENT`** (DF-06) : LLM ≈ diagnostiqueur 3 s + réparateur 7 s × 1,6 + critique 4 s × 1,6 + relances ≈ **23 s** ; Maven : premier brouillon ≈ 35 s + dernier brouillon s'il diffère (≈ 45 % des cas) ≈ 16 s ≈ **51 s** ; + 3 s ≈ **77 s**. p95 (pire chemin : 7 appels au p95 + 1 relance, 2 validations au p95) : LLM 8 × 25 = 200 s ; Maven 2 × 48 = 96 s ; + 5 s ≈ **301 s ≤ 360 s** (NFR-11). Ce calcul additionne des p95 et surestime donc le p95 réel.

**Expérience `agents` en live** : max(96 × 23 s ≈ 37 min ; 96 × 51 s / 4 ≈ 20 min) ≈ **40 min + amorçage ≈ 1 h**. Multiplicateur de coût par rapport à l'appel unique : ≈ **2,4× le temps d'appel LLM**, ≈ **4× les tokens** de prompt (≈ 18 000 contre ≈ 4 200 par tentative). Rejeu `agents` ≈ 20 min (hors NFR-02, qui ne vise que `reference`).

**Stockage `agents`** : `prompts.jsonl` ≈ 5 × 20 Ko × 96 ≈ 10 Mo ; cache gzip ≈ +3 Mo ; total versionné ≈ 33 Mo.

**Premier goulot** : en live, la **génération du GPU** ; en rejeu, le **démarrage des JVM Maven**.

## 5. Flux de données

### DF-01 — Tentative live (J-03 ; US-02 à US-07)
1. `pipeline` lit `PublicCase` (IF-01) et matérialise `after` (IF-02) — 2 s.
2. `runner` : exécution initiale sur `after` (IF-03), mise en cache par cas — 8 s une fois par cas.
3. `context` : diff `before..after` limité à `src/main`, source du ou des tests en échec, échec, signatures ; estimation des tokens ; troncature si > 6 000 (FM-06) — 0,5 s.
4. `repair.LlmStrategy` rend le gabarit (`variant/version`) — < 0,1 s.
5. `llm.CachedClient` → `OllamaClient` (IF-10) : journalise la requête, appelle, journalise la réponse (E-llm_call) ; valide avec Pydantic ; si invalide, relance avec l'erreur (≤ 2) — 24 s en moyenne, 90 s au p95.
6. File bornée → worker : copie fraîche de `after`, application des modifications (IF-07) avec contrôle de périmètre et des API interdites — 0,5 s.
7. `oracle` (IF-08) : suite visible — 8 s ; si plausible : oracles copiés dans `src/test/java/oracle/` — 6 s ; si OBSOLETE_TEST : test réparé exécuté contre chaque sentinelle — 6 s × n ; heuristiques ; PIT si activé.
8. Table de décision → `Outcome` ; le worker renvoie la tentative ; le processus principal ajoute une ligne à `attempts.jsonl` (fsync) — 0,1 s.

**Budget** : 2 + 0,5 + 24 + 0,5 + 8 + 6 + 15 + 0,1 ≈ 56 s (+ part de l'étape 2 et attente de file) ≈ 69 s en moyenne ; p95 ≈ 150 s ≤ 180 s.

### DF-02 — Tentative en rejeu (J-01)
Identique à DF-01 avec `ReplayClient` à l'étape 5 (lecture d'un fichier gzip, < 50 ms ; `CacheMiss` → FM-11). Les seules sources d'aléa sont le LLM (neutralisé) et l'ordre de complétion des workers (neutralisé : `metrics` trie par `attempt_key`) → NFR-03.

### DF-03 — Validation du benchmark (J-02 ; US-01)
Par cas : base (8 s, une fois au total) ; `after` (8 s) ; `after+fix+oracles` (8 s) ; par sentinelle : `after+sentinelle` + test de référence (6 s). ≈ 40 s par cas ; 32 cas / 4 workers ≈ **5,5 min**.

### DF-04 — Métriques et rapport (J-01, J-03, J-05)
Lecture de `attempts.jsonl` et `truth/` → `MetricSet` (Wilson, κ) → Jinja2 → `report.html`, CSV, `prompt-journal.md`. ≤ 500 tentatives en mémoire : **≈ 10 s**.

### DF-05 — Tentative baseline (F-12)
Pas de LLM : sur un échec `ASSERTION` au format JUnit `expected: <X> but was: <Y>`, remplacer le littéral X par Y dans la ligne d'assertion en échec (verdict implicite OBSOLETE_TEST). Si l'échec est une erreur de compilation ou une exception → `PATCH_FAILED` → FAILED. Puis étapes 6 à 8 de DF-01.

### DF-06 — Tentative multi-agents (F-18, ADR-13)
1. Étapes 1 à 3 de DF-01 (contexte public identique à celui de l'appel unique).
2. **Diagnostiqueur** (`ma/v1.diag`) : contexte → `Diagnosis` (verdict, confiance, justification). Verdict UNSURE → arrêt, tentative ABSTAINED sans critique.
3. **Réparateur** (`ma/v1.repair`) : contexte + diagnostic (+ motifs de la critique aux tours suivants) → brouillon (modifications conformes au verdict).
4. **Critique** (`ma/v1.critic`) : contexte + diagnostic + brouillon → `CriticReview`. ACCEPT → fin. REVISE → retour à 3 (au plus 2 révisions). REJECT_VERDICT → retour à 2 avec les motifs (une fois), puis 3.
5. Budget épuisé (7 appels d'agents ou 2 révisions) sans ACCEPT → `critic_rejected` : verdict final UNSURE, signal CRITIC_REJECTED (FM-17).
6. Le fil LLM pousse dans la file le premier brouillon et le dernier brouillon (s'il diffère). Chaque brouillon est validé sur une copie fraîche par les étapes 6 et 7 de DF-01, puis la table de décision du Schéma §8 donne son issue.
7. Le processus principal assemble la tentative (issue finale selon ABSTAIN_ON_REJECT, `drafts`, `agent_trace`) et l'écrit (étape 8 de DF-01).


**Budget** : LLM ≈ 23 s, Maven ≈ 51 s, reste ≈ 3 s, soit ≈ 77 s en moyenne ; p95 ≈ 301 s ≤ 360 s (NFR-11).

## 6. Cache

| Cache | Clé | Invalidation | But |
|---|---|---|---|
| Réponses LLM (ADR-08) | `sha256(JSON canonique {model, options{temperature, seed + rep, num_ctx}, schema_sha256, messages})` | jamais (adressé par contenu) ; tout changement de prompt donne une nouvelle clé | Rejeu, NFR-03 |
| Exécution initiale par cas | `(run_id, case_id)` en mémoire | fin de l'exécution | Évite 1 run Maven par tentative |
| Dépôt Maven | `~/.m2` | manuel | Hors ligne (FM-10) |

Les répétitions à température > 0 utilisent `seed = seed_base + rep`, donc des clés distinctes.

## 7. Stockage et cohérence

Écrivain unique (processus principal). JSONL en ajout avec `fsync` par ligne → au plus une tentative perdue (NFR-10). Reprise : relire `attempts.jsonl`, ignorer une dernière ligne tronquée, sauter les `attempt_key` déjà présentes. `run.json` est mis à jour par renommage atomique.

## 8. Traitement asynchrone

Producteur/consommateur (ADR-10) : un fil LLM (concurrence 1) → `queue.Queue(maxsize = 2 × workers)` → `ProcessPoolExecutor(workers)` pour les étapes 6–7. **Idempotence** : `attempt_key` déterministe ; une tentative ré-exécutée remplace l'ancienne seulement avec `--redo`. Ctrl+C : vider la file, attendre les workers ≤ 10 s, marquer ABORTED.

## 9. Limitation de débit et contre-pression

La file bornée bloque le fil LLM quand les workers sont saturés. Ollama traite un seul appel à la fois (`OLLAMA_NUM_PARALLEL=1` recommandé) ; pas d'autre limite.

## 10. Plan de montée en charge

| Si… | Alors |
|---|---|
| 64 cas au lieu de 32 | durées × 2 ; `full` ≈ 6 h (2 nuits ou réduire les répétitions) |
| Rejeu trop lent | `mvnd` ou JUnit Console Launcher (ADR-07) ; workers = nb de cœurs − 2 |
| GPU plus puissant | modèle 14B (ADR-02 à revoir) |

## 11. Modes de défaillance

| ID | Composant / dépendance | Défaillance | Détection | Atténuation | Ce que voit l'utilisateur (App Flow) |
|---|---|---|---|---|---|
| FM-01 | Ollama | Serveur arrêté / injoignable | `ConnectError` ; `doctor` | 3 essais (2, 4, 8 s) puis exécution ABORTED, reprise possible | État ST-03 « Ollama injoignable » (S-06), code 3 |
| FM-02 | Ollama | Modèle non téléchargé | `doctor` ; HTTP 404 | Aucune ; message d'action | État ST-02 « Modèle absent » (S-01, S-06), code 3 |
| FM-03 | LLM | JSON invalide / non conforme | Pydantic | 2 relances avec l'erreur ; puis INVALID_OUTPUT → FAILED | Compteur « sorties invalides » (S-06) ; S-12 |
| FM-04 | LLM | Réponse trop lente | délai httpx 300 s | 1 relance ; puis LLM_TIMEOUT → FAILED | Compteur dans S-06 ; S-12 |
| FM-05 | Ollama / GPU | Plantage, manque de VRAM | erreur HTTP 500 / connexion | comme FM-01 | ST-03 + conseil « modèle plus petit » |
| FM-06 | context | Contexte > 6 000 tokens | estimation | Troncature ordonnée : signatures → trace (10 lignes) → hunks éloignés des symboles en échec ; flag CONTEXT_TRUNCATED | Badge « tronqué » (S-12) |
| FM-07 | repair | `search` introuvable ou multiple | application | PATCH_FAILED → FAILED | S-12 avec le bloc fautif |
| FM-08 | runner / code généré | Boucle infinie, blocage | délai 120 s | Arrêt de l'arbre (`taskkill /T /F` sous Windows, `killpg` sinon) → TIMEOUT → NOT_PLAUSIBLE | S-12 « Délai dépassé » |
| FM-09 | repair / code généré | API dangereuse | analyse des modifications | FORBIDDEN_API, pas d'exécution | S-12 avec l'API repérée |
| FM-10 | Maven | Dépendance manquante hors ligne | « Could not resolve » | `doctor --prefetch` ; ENV_ERROR → arrêt, code 3 | ST-04 (S-01, S-06) |
| FM-11 | llm (rejeu) | Entrée de cache absente | `CacheMiss` | Arrêt immédiat, liste des clés manquantes | ST-05 (S-06), code 2 |
| FM-12 | pipeline | Arrêt brutal / coupure de courant | ligne JSONL tronquée | Reprise `--resume` ; RPO 1 tentative | ST-06 « Exécution interrompue » (S-06) |
| FM-13 | disque | Plein | `doctor` (≥ 2 Go) ; `OSError` | Nettoyage par tentative ; arrêt propre | ST-04 |
| FM-14 | Windows | Chemin trop long / fichier verrouillé | `OSError` | Répertoires courts `%TEMP%\tm` ; suppression retentée 3 fois ; à défaut, avertissement | Avertissement dans S-06 |
| FM-15 | context | Fuite de la vérité terrain dans le prompt | import-linter + `test_no_leak` | Bloque la tâche | Aucun (détecté avant exécution) |
| FM-16 | LLM | Non-déterminisme à température 0 | divergence live vs live | Cache + rejeu ; non garanti en live, documenté | Note dans S-11 |
| FM-17 | repair (`MULTI_AGENT`) | La boucle ne converge pas : la critique n'accepte aucun brouillon avant la fin du budget | compteurs `agent_calls`, `revisions` | Arrêt borné ; verdict UNSURE + CRITIC_REJECTED ; le dernier brouillon reste validé (politique SUBMIT_ON_REJECT) | Badge « Rejeté par la critique » dans S-12 ; compteur dans ST-07 |
| FM-19 | LLM | Modèle pas entièrement sur le GPU (VRAM prise par une autre application, modèle trop gros) | `GET /api/ps` : `size_vram < size` après le premier appel ; `doctor` | `GpuRequired`, exécution ABORTED, aucune tentative sur CPU ; `--resume` après correction (ADR-15, NFR-12) |

## 12. Reprise après sinistre

Dépôt Git distant (Q-05) = sauvegarde du code, du benchmark, de l'exécution de référence et du cache. RPO d'une exécution : 1 tentative. RTO : temps d'un `--resume`.

## 13. Observabilité

Progression (S-06) : cas, tentative, ETA, compteurs par issue. `pipeline.log` ; `durations_ms` par étape dans chaque tentative → le rapport affiche la répartition du temps (vérifie §4).

## 14. Tests de charge et de résilience

| Test | Vérifie | Tâche |
|---|---|---|
| Chronométrage live sur 32 cas | NFR-01, hypothèses §3 | T5.4 |
| Chronométrage de la config `agents` | NFR-11, DF-06 | T4.11 |
| `FakeLlmClient` scripté par rôle : critique qui refuse toujours, retour au diagnostiqueur | FM-17, bornes de DF-06 | T4.10 |
| Chronométrage du rejeu `reference` en clone propre | NFR-02 | T5.5, T6.3 |
| Double rejeu, `diff` de `metrics.json` | NFR-03 | T5.6 |
| Ollama arrêté pendant l'exécution puis `--resume` | FM-01, FM-12, NFR-10 | T5.3 |
| `FakeLlmClient` renvoyant du JSON invalide | FM-03 | T5.3 |
| Sentinelle à boucle infinie | FM-08, NFR-05 | T5.3 |
| Modification contenant `Runtime.exec` | FM-09 | T5.3 |
| Rejeu avec cache incomplet | FM-11 | T5.3 |
| `git status` de `sut/` et `benchmark/` vide après exécution | NFR-05 | T5.3 |

## 15. Coût à l'échelle

0 € d'API. Énergie : GPU ~120 W × 3 h ≈ 0,4 kWh pour `full`. Le rapport calcule un **équivalent cloud indicatif** = tokens × prix par million paramétrable (aucun prix codé en dur).

## 16. Compromis

- Validation complète (oracles + sentinelles) à chaque tentative plutôt qu'uniquement pour les plausibles ? → **Uniquement si plausible** (gain ≈ 30 % de temps ; non plausible = issue déjà déterminée).
- Exécution initiale partagée entre tentatives : suppose que `after` est déterministe (pas de tests instables : hors périmètre).
- Valider seulement le premier et le dernier brouillon `MULTI_AGENT`, pas les brouillons intermédiaires : mesure l'effet net de la critique pour ≈ 51 s de Maven au lieu de ≈ 80 s ; l'effet tour par tour n'est pas mesuré.
- Critique statique plutôt qu'avec exécution des tests visibles (ADR-13) : moins chère, mais la critique ne sait pas si le brouillon compile.

## 17. Hypothèses

Débits §3 non mesurés ; RAM ≥ 16 Go (Q-09).

## 18. Risques

Débits réels inférieurs de moitié → `full` ≈ 6 h ; atténuation : 2 répétitions au lieu de 3 (coupe P1 F-13 partiellement, à décider en AAR M3).

## 19. Questions ouvertes

Q-09 (RAM).
