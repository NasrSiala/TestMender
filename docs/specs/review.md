# Revue de la suite — TestMender

Version de la suite : v1.3.0 · Revue du 2026-12-09 (synchronisation D-09 : retour à Ollama, modèle entièrement sur GPU)

## Préparation à l'implémentation

**Statut : porte M2 close (Q-03 → D-10, A-03.1 → D-11). Porte M6 : T6.3.**

- ✅ D-09 (2026-12-09) : retour au modèle local Ollama, exécuté entièrement sur le GPU (ADR-15, NFR-12, FM-19) ; modèles 3B imposés par la RTX 2050 (4 Go). D-07 et D-08 (API) sont abandonnées, ADR-14 retiré. Q-11 (choix du second modèle) reste ouverte et ne bloque que T7.2–T7.3.

- ✅ Les 8 documents existent et passent leurs contrôles ; 0 problème bloquant ou majeur ouvert.
- ✅ Périmètre du PRD confirmé par l'utilisateur (D-01).
- ✅ Matrice complète pour tous les récits P0/P1 (statut `ready`) ; chaque NFR a sa preuve (System Design §1) et sa tâche de test.
- ✅ `aar.md` créé ; règle d'AAR présente dans `AGENTS.md`.
- ✅ Tous les documents sont en suite v1.1.0.
- ✅ F-18 (multi-agents, P2) intégrée dans les 8 documents ; aucune question ouverte ne la bloque. Elle ne change ni M1 ni M2.
- ⚠️ Code du schéma (`schema/models.py`) **non exécuté** : son exécution est prévue en T2.1.
- ✅ **Q-03** (2026-12-13) : l'enseignant valide ShopCart comme SUT → D-10.
- ✅ **A-03.1** (2026-12-13) : l'utilisateur valide les 32 étiquettes de `benchmark/truth/*/truth.yaml` (aucun changement) → D-11. Porte M2 close.

**Première tâche : T1.1** (squelette du dépôt). À lancer en parallèle : T1.2 (A), T1.4 (envoi à l'enseignant), T1.6 (SP-1).

## Problèmes

| ID | Gravité | Docs | Description | Correctif | Statut |
|---|---|---|---|---|---|
| I-01 | mineur | Schéma, models.py | Le champ `proposal_status` existait dans le code mais pas dans le document | Ajouté au tableau E-attempt | fixed |
| I-02 | majeur | Schéma §12, Architecture §6 | La matrice d'accès laissait le rapport lire la vérité terrain, ce que la règle 3 interdit | Le rapport obtient les étiquettes via `metrics.labels` (IF-13) | fixed |
| I-03 | majeur | Architecture IF-02 | `materialize` couvrait aussi les étapes `fix` et `sentinel`, ce qui rendait la vérité terrain accessible via le module public | Séparation : `benchmark.materialize` (before/after) et `groundtruth.materialize_truth` (fix/sentinel) | fixed |
| I-04 | mineur | Architecture §6 | Arête `benchmark → runner` absente du diagramme | Ajoutée | fixed |
| I-05 | mineur | Schéma, Design Brief | Forme de la matrice de confusion ambiguë (MIXED fusionné ou non) | 3×3 affichée ; MIXED compté comme REAL_BUG pour la précision et le rappel | fixed |
| I-06 | mineur | TRD NFR-06, App Flow J-01 | « Aucun appel réseau » contredisait `doctor --prefetch` | Exception explicite dans NFR-06 | fixed |
| I-07 | majeur | PRD AC-04.3, AC-06.1 | Avec « REAL_BUG → `src/main` seulement », les cas MIXED étaient irréparables et le masquage était mal défini | AC réécrits avant la v1.0.0 ; table de décision du Schéma §8 | fixed |
| I-08 | mineur | System Design | Les identifiants d'état `E-0x` entraient en collision avec le préfixe d'entité `E-` | Renommés `ST-xx` | fixed |
| I-09 | mineur | PRD G-5 | « < 10 min » n'était pas atteignable (System Design : ≈ 11 min avec 4 workers) | G-5 aligné sur NFR-02 (rapport < 1 min, rejeu ≤ 15 min) avant la v1.0.0 | fixed |
| I-10 | mineur | TRD §10 | Renvoi à `LlmClient` (IF-05) alors que l'interface est IF-06 | Corrigé en IF-06 | fixed |
| I-11 | mineur | TRD §19, Architecture ADR-02, ADR-06 | Renvois au System Design « §5 » au lieu de §3 (débits) et §4 (capacité, volumes) | Renvois corrigés | fixed |
| I-12 | majeur | PRD AC-17.2, System Design DF-06 | Un budget de 6 appels ne permettait pas 2 révisions critiquées (diagnostic + 3 × (réparateur + critique) = 7 appels) | Budget porté à 7 appels dans PRD, TRD, Architecture, Schéma et `models.py` avant publication de la v1.1.0 | fixed |
| I-13 | mineur | TRD NFR-01, PRD §9 | La cible « p95 ≤ 180 s par tentative » ne peut pas couvrir `MULTI_AGENT` (≈ 3 appels de plus) | NFR-01 limitée à LLM et BASELINE ; NFR-11 ajoutée (p95 ≤ 360 s) | fixed |
| I-14 | mineur | System Design §4, Schéma `RunConfig` | Le produit cartésien `variants × include_commit_message` donnerait 6 bras, alors que `full` en décrit 4 | L'ablation du message ne s'applique qu'aux variantes `fs/*` | open |
| I-15 | mineur | TRD §8 | La clé de tentative omet le drapeau du message de commit, donc deux bras `fs/v1` s'écrasent | La clé inclut `0` ou `1` pour ce drapeau | open |
| I-16 | mineur | Architecture ADR-10 | Le pool demandé est un pool de processus ; Maven est déjà un processus | Validations Maven dans un pool de fils, un processus Maven par validation | open |
| I-17 | majeur | PRD §7, TRD NFR-06, AGENTS.md | La demande D-07 contredisait le hors-périmètre « API LLM cloud », NFR-06 (réseau limité à `localhost:11434`) et la règle d'AGENTS.md « aucun secret, aucune API cloud » | Décision explicite de l'utilisateur (D-07) ; PRD §7, NFR-06 et AGENTS.md réécrits ; ADR-02 remplacé par ADR-14 | fixed |
| I-18 | majeur | TRD (service externe), ADR-14, configs | AgentRouter (D-07) refuse tout client hors de sa liste d'outils de code : `401 unauthorized_client_error` au premier `doctor` live. Les noms de modèles `gpt-6.2-*` ne figuraient pas non plus dans sa documentation (`gpt-5.6-sol`, `gpt-6-astra`) | D-08 : fournisseur Mistral La Plateforme ; champ de graine configurable (`api_seed_field`) ; erreur `invalid_model` reconnue | fixed |
| I-19 | majeur | PRD §11, TRD §3, ADR-02, configs | La machine de référence a une RTX 2050 de 4 Go, alors que le PRD supposait un GPU ≥ 8 Go : `qwen2.5-coder:7b` (≈ 4,7 Go) et `deepseek-coder:6.7b` ne tiennent pas en VRAM et seraient répartis entre GPU et CPU | D-09 : modèles 3B, `num_gpu` = 999, contrôle `/api/ps`, arrêt si le modèle n'est pas à 100 % sur le GPU | fixed |
| I-20 | mineur | System Design DF-06, TRD NFR-11 | Les estimations multi-agents (DF-06 ≈ 77 s, p95 ≈ 301 s ; `agents` ≈ 1 h) ont été chiffrées avec la latence API supposée (D-07, 8 s par appel). Avec un modèle 3B local (≈ 20 s par appel), elles sont sous-estimées | Recalculer après la mesure de T7.2 | open |

## Questions

| ID | Question | Pourquoi c'est important | Options | Recommandation | Bloque | Statut |
|---|---|---|---|---|---|---|
| Q-01 | Périmètre validé ? | Avant la cascade | — | — | — | answered → D-01 |
| Q-02 | Date exacte de remise / soutenance ? | Calendrier, coupes | date | Hypothèse 2026-12-04 | — (ajuste §6 du Plan) | open |
| Q-03 | L'enseignant valide-t-il ShopCart (mini-projet Java créé pour le projet) comme SUT ? | Consigne : « le choix doit être validé par l'enseignant » | valider / imposer un projet existant | Envoyer la proposition (T1.4) | **T2.8 (porte M2)** | answered → D-10 |
| Q-04 | GPU de la machine de référence ? | Choix du modèle | — | — | — | answered → D-04 |
| Q-05 | Hébergement du dépôt (GitHub ou GitLab, public ou privé) ? | Livrable « dépôt Git », sauvegarde | GitHub public / privé partagé avec l'enseignant | GitHub privé + accès enseignant, public après notation | T6.1 | open |
| Q-06 | Noms du binôme et répartition A/B ? | En-têtes, annotations, AAR | — | A = SUT + benchmark, B = pipeline | — | open |
| Q-07 | Langage du pipeline ? | Pile | — | — | — | answered → D-02 |
| Q-08 | Second modèle pour F-15 (P2) ? | Comparaison des modèles | `deepseek-coder:6.7b-instruct` / `llama3.1:8b` / `codegemma:7b` | `deepseek-coder:6.7b-instruct` (autre famille, tient en 8 Go) | T4.7 | answered → D-07 (`gpt-6.2-astra`) |
| Q-09 | RAM de la machine de référence ? | 4 workers → NFR-02 | ≥ 16 Go / 8 Go | — (si 8 Go : 2 workers, NFR-02 à revoir) | T5.5 | open |
| Q-10 | Quels modèles et quel quota le compte Mistral donne-t-il réellement ? | Choix du modèle de référence, faisabilité de `full` et `agents` | `codestral-latest` + `mistral-small-latest` / `mistral-medium-latest` | Garder `codestral-latest` (code) et `mistral-small-latest` ; vérifier avec `tmender doctor --mode live` (T7.2). Historique : la question portait d'abord sur AgentRouter (D-07), abandonné par D-08 | T7.2, T7.3 | closed (sans objet depuis D-09) |
| Q-11 | Quel second modèle pour F-15, tenant entièrement dans 4 Go de VRAM ? | Valeur de la comparaison de modèles | `llama3.2:3b-instruct-q4_K_M` / `qwen2.5-coder:1.5b-instruct-q4_K_M` / `phi3.5:3.8b-mini-instruct-q4_K_M` | `llama3.2:3b` : autre famille, même taille ; à confirmer par `doctor` (100 % GPU) en T7.2 | T7.2 | open |

## Décisions

| ID | Répond à | Décision | Décidé par | Date | Docs mis à jour |
|---|---|---|---|---|---|
| D-00 | — | SUT Java/JUnit, LLM local Ollama, CLI + rapport HTML, documents en français | Utilisateur | 2026-10-26 | tous |
| D-01 | Q-01 | Périmètre validé tel quel (P0/P1/P2, hors périmètre) | Utilisateur | 2026-10-26 | PRD v1.0.0 |
| D-02 | Q-07 | Pipeline en Python 3.10 | Utilisateur | 2026-10-26 | TRD, Architecture (ADR-01) |
| D-03 | Q-02 (partiel) | Remise début décembre 2026 | Utilisateur | 2026-10-26 | PRD §11, Plan §6 |
| D-04 | Q-04 | GPU NVIDIA ≥ 8 Go → qwen2.5-coder:7b-instruct-q4_K_M | Utilisateur | 2026-10-26 | TRD, Architecture (ADR-02), System Design |
| D-05 | — (demande de changement) | Ajouter une stratégie de réparation multi-agents (diagnostiqueur, réparateur, critique) comme F-18, priorité P2 | Utilisateur | 2026-11-11 | PRD, TRD, Architecture (ADR-13), Schéma, System Design, App Flow, Design Brief, Plan v1.1.0 |
| D-06 | A-01.2 | F-18 reste dans le code : les tâches M4 sont implémentées. Le chronométrage live NFR-11 n'est pas mesuré | Implémentation | 2026-12-06 | AAR-04, PROGRESS.md |
| D-07 | Q-04, Q-08 (demande de changement) | Remplacer le modèle local Ollama par un modèle appelé par API via la passerelle AgentRouter (compatible OpenAI). Modèle de référence `gpt-6.2-sol`, second modèle `gpt-6.2-astra`. Clé dans `TESTMENDER_API_KEY`. Le rejeu reste sans réseau. Remplace D-04 et ADR-02 | Utilisateur | 2026-12-09 | PRD, TRD, Architecture (ADR-14), Schéma, System Design, App Flow, Plan v1.2.0, AGENTS.md, README, code (T7.1) |
| D-08 | I-18 | Remplacer AgentRouter par Mistral La Plateforme (`https://api.mistral.ai/v1`), qui accepte un client HTTP ordinaire. Modèle de référence `codestral-latest`, second modèle `mistral-small-latest`. Graine envoyée en `random_seed`. Imiter un outil autorisé par AgentRouter est exclu. Amende D-07 et ADR-14 | Utilisateur (choix du fournisseur et de la clé) | 2026-12-09 | PRD, TRD, Architecture (ADR-14), System Design, App Flow, Plan, traçabilité v1.2.1, AGENTS.md, README, configs, code, présentation |
| D-09 | I-19, demande de changement | Abandonner l'API (D-07, D-08 ; ADR-14 retiré) et revenir à Ollama en local. Le modèle doit tourner entièrement sur le GPU : `num_gpu` = 999, contrôle `GET /api/ps` après le premier appel, `doctor` vérifie `nvidia-smi` et le chargement ; sinon arrêt, jamais de repli CPU. Modèles 3B (RTX 2050, 4 Go) : `qwen2.5-coder:3b-instruct-q4_K_M` et `llama3.2:3b-instruct-q4_K_M` [assumes D-pending Q-11]. Remplace D-04 | Utilisateur (retour à Ollama, GPU obligatoire) ; choix des modèles par l'agent selon la VRAM | 2026-12-09 | PRD, TRD, Architecture (ADR-15), System Design, App Flow, Plan, traçabilité v1.3.0, AGENTS.md, README, configs, code (T7.1), présentation |
| D-10 | Q-03 | L'enseignant valide ShopCart (mini-projet Java créé pour le projet) comme SUT | Enseignant ; consigné par l'utilisateur | 2026-12-13 | review.md, PROGRESS.md, README, analysis.md, aar.md, PRD §17, Plan §13 |
| D-11 | A-03.1 | Les 32 étiquettes de `truth.yaml` sont validées (OBSOLETE_TEST / REAL_BUG / MIXED inchangées). Les colonnes A/B de `annotations.csv` restent un protocole d'accord, pas deux annotateurs indépendants à l'écriture | Utilisateur | 2026-12-13 | review.md, aar.md, PROGRESS.md, analysis.md |
