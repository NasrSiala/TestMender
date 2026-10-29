# Revue de la suite — TestMender

Version de la suite : v1.0.0 · Revue du 2026-10-26

## Préparation à l'implémentation

**Statut : PRÊT POUR M1, PAS ENCORE PRÊT POUR M2.**

- ✅ Les 8 documents existent et passent leurs contrôles ; 0 problème bloquant ou majeur ouvert.
- ✅ Périmètre du PRD confirmé par l'utilisateur (D-01).
- ✅ Matrice complète pour tous les récits P0/P1 (statut `ready`) ; chaque NFR a sa preuve (System Design §1) et sa tâche de test.
- ✅ `aar.md` créé ; règle d'AAR présente dans `AGENTS.md`.
- ✅ Tous les documents sont en suite v1.0.0.
- ⚠️ Code du schéma (`schema/models.py`) **non exécuté** : son exécution est prévue en T2.1.
- ❌ **Q-03** (validation du SUT par l'enseignant) bloque la porte M2 (T2.8). M1 n'en dépend pas.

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

## Questions

| ID | Question | Pourquoi c'est important | Options | Recommandation | Bloque | Statut |
|---|---|---|---|---|---|---|
| Q-01 | Périmètre validé ? | Avant la cascade | — | — | — | answered → D-01 |
| Q-02 | Date exacte de remise / soutenance ? | Calendrier, coupes | date | Hypothèse 2026-12-04 | — (ajuste §6 du Plan) | open |
| Q-03 | L'enseignant valide-t-il ShopCart (mini-projet Java créé pour le projet) comme SUT ? | Consigne : « le choix doit être validé par l'enseignant » | valider / imposer un projet existant | Envoyer la proposition cette semaine (T1.4), en insistant sur l'absence de contamination du LLM | **T2.8 (porte M2)** | open |
| Q-04 | GPU de la machine de référence ? | Choix du modèle | — | — | — | answered → D-04 |
| Q-05 | Hébergement du dépôt (GitHub ou GitLab, public ou privé) ? | Livrable « dépôt Git », sauvegarde | GitHub public / privé partagé avec l'enseignant | GitHub privé + accès enseignant, public après notation | T6.1 | open |
| Q-06 | Noms du binôme et répartition A/B ? | En-têtes, annotations, AAR | — | A = SUT + benchmark, B = pipeline | — | open |
| Q-07 | Langage du pipeline ? | Pile | — | — | — | answered → D-02 |
| Q-08 | Second modèle pour F-15 (P2) ? | Comparaison des modèles | `deepseek-coder:6.7b-instruct` / `llama3.1:8b` / `codegemma:7b` | `deepseek-coder:6.7b-instruct` (autre famille, tient en 8 Go) | T4.7 | open |
| Q-09 | RAM de la machine de référence ? | 4 workers → NFR-02 | ≥ 16 Go / 8 Go | — (si 8 Go : 2 workers, NFR-02 à revoir) | T5.5 | open |

## Décisions

| ID | Répond à | Décision | Décidé par | Date | Docs mis à jour |
|---|---|---|---|---|---|
| D-00 | — | SUT Java/JUnit, LLM local Ollama, CLI + rapport HTML, documents en français | Utilisateur | 2026-10-26 | tous |
| D-01 | Q-01 | Périmètre validé tel quel (P0/P1/P2, hors périmètre) | Utilisateur | 2026-10-26 | PRD v1.0.0 |
| D-02 | Q-07 | Pipeline en Python 3.10 | Utilisateur | 2026-10-26 | TRD, Architecture (ADR-01) |
| D-03 | Q-02 (partiel) | Remise début décembre 2026 | Utilisateur | 2026-10-26 | PRD §11, Plan §6 |
| D-04 | Q-04 | GPU NVIDIA ≥ 8 Go → qwen2.5-coder:7b-instruct-q4_K_M | Utilisateur | 2026-10-26 | TRD, Architecture (ADR-02), System Design |
