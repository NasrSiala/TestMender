# App Flow — TestMender (CLI + rapport HTML)

| Champ | Valeur |
|---|---|
| Propriétaire | Binôme [TBD: Q-06] |
| Statut | Validé |
| Version | v1.3.0 |
| Dernière mise à jour | 2026-12-09 |
| Version de la suite | v1.3.0 |
| Documents liés | [PRD](01-prd.md) · [TRD](02-trd.md) · [Schéma](04-backend-schema.md) · [System Design](05-system-design.md) · [Design Brief](07-design-brief.md) · [Plan](08-implementation-plan.md) |

## 1. Périmètre et plateformes

Deux surfaces : la **CLI `tmender`** (terminal Windows Terminal / PowerShell, bash Linux) et le **rapport HTML statique** (navigateur récent, hors ligne). Ici, un « écran » est une commande ou une section du rapport.

## 2. Rôles et accès

Étudiant opérateur : toutes les commandes. Enseignant évaluateur : parcours J-01 (rejeu, rapport) ; mêmes droits (TRD §9). La vérité terrain n'est affichée en CLI qu'avec `--show-truth` (S-05) ; elle figure toujours dans le rapport (nécessaire à l'analyse).

## 3. Schéma des parcours

```mermaid
flowchart LR
  subgraph Évaluateur J-01
    A1[git clone] --> A2[README] --> A3[S-15 demo] --> A4[S-01 doctor --mode replay] --> A5[S-06 run --replay] --> A6[S-08 report] --> A7[S-11 Synthèse]
  end
  subgraph Étudiant J-02
    B1[S-02 case new] --> B2[édite le code] --> B3[S-03 capture after/fix/sentinel] --> B4[écrit oracles + truth.yaml] --> B5[S-04 cases validate] --> B6[annotations.csv] --> B7[S-10 annotate kappa]
  end
  subgraph Étudiant J-03/J-04
    C1[S-01 doctor] --> C2[S-06 run] --> C3[S-07 eval] --> C4[S-08 report] --> C5[S-09 journal export]
    C2 -- interruption --> C6[ST-06] --> C2
  end
```

## 4. Points d'entrée

`README.md` → `scripts/demo.ps1` / `scripts/demo.sh` (S-15) ; `tmender --help` ; `results/runs/<ref>/report.html` ouvert directement.

## 5. Inventaire des écrans

| ID | Écran | Commande / emplacement | Données (entités) | Récits |
|---|---|---|---|---|
| S-01 | Diagnostic de l'environnement | `tmender doctor [--mode live\|replay] [--prefetch]` | — | US-11 |
| S-02 | Création d'un cas | `tmender case new <id>` | E-case | US-01 |
| S-03 | Capture d'une étape | `tmender case capture <id> --stage after\|fix\|sentinel:<S>` | E-case, E-truth | US-01 |
| S-04 | Validation du benchmark | `tmender cases validate [<id>…]` | E-case, E-truth | US-01 |
| S-05 | Liste des cas | `tmender cases list [--show-truth]` | E-case, E-truth | US-01 |
| S-06 | Exécution | `tmender run --config <yaml> [--replay <run>] [--resume <run>] [--cases …] [--variants …] [--reps n] [--strategies LLM,BASELINE,MULTI_AGENT] [--models …] [--pit] [--workers n] [--redo]` | E-run, E-attempt, E-llm_call | US-02–US-08, US-10, US-12–US-17 |
| S-07 | Évaluation | `tmender eval <run> [--group-by …]` | E-metric_set | US-07 |
| S-08 | Génération du rapport | `tmender report <run> [--compare <run>…] [--open]` | E-metric_set, E-attempt | US-09 |
| S-09 | Export du journal de prompts | `tmender journal export <run>` | E-llm_call, E-prompt_template | US-08 |
| S-10 | Accord inter-annotateurs | `tmender annotate kappa` | E-annotation | US-01 |
| S-11 | Rapport : Synthèse | `report.html#synthese` | E-run, E-metric_set | US-07, US-09 |
| S-12 | Rapport : Détail par tentative | `report.html#cas-<case>-<n>` | E-attempt, E-llm_call | US-04–US-06, US-09, US-17 |
| S-13 | Rapport : Fausses réparations | `report.html#fausses-reparations` | E-attempt | US-06 |
| S-14 | Rapport : Comparaisons | `report.html#comparaisons` | E-metric_set | US-12–US-17 |
| S-15 | Script de démo | `scripts/demo.ps1`, `scripts/demo.sh` | — | US-11 |

## 6. Parcours

### J-01 — L'enseignant reproduit la démo (premier usage, P0)
1. Clone, lit le README (prérequis : JDK 21, Git, Python ≥ 3.10 ; Ollama **non requis**).
2. Lance S-15 : crée un venv, `pip install -e .`, `tmender doctor --mode replay --prefetch`, `tmender report <ref>` (< 1 min, NFR-02), puis propose `tmender run --replay <ref> --config configs/reference.yaml` (≈ 11 min).
3. Le script affiche « Métriques identiques à la référence ✓ » (comparaison de `metrics.json`) ou la liste des écarts.
4. Ouvre S-11.

### J-02 — Un étudiant crée un cas (P0)
S-02 crée un dépôt de travail `work/cases/C07` à partir de la base → l'étudiant modifie le code → S-03 `--stage after` (écrit `after.patch`, demande le message de commit) → modifie pour corriger → S-03 `--stage fix` → écrit `truth/C07/oracle/*.java`, `truth.yaml` → S-03 `--stage sentinel:S1` (×2 si OBSOLETE_TEST) → S-04 → chaque membre ajoute sa ligne dans `annotations.csv` sans voir celle de l'autre → S-10.

### J-03 — Expérience live (P0)
S-01 `--mode live` → S-06 `--config configs/reference.yaml` → (interruption éventuelle → ST-06 → `--resume`) → S-07 → S-08 → S-09.

### J-04 — Itération sur un prompt (P1)
Copier `prompts/fs/v1.j2` en `v2.j2` + `v2.meta.yaml` (parent v1) → S-06 `--cases C01,C05,C09 --variants fs/v2` → S-08 `--compare <run v1>` → noter changement, raison et effet dans `docs/prompt-journal.md`.

### J-06 — Expérience multi-agents (P2, F-18)
S-01 `--mode live` → S-06 `--config configs/agents.yaml` (stratégie `MULTI_AGENT`, variante `ma/v1`, 3 répétitions) → S-08 `--compare <run full>` → S-14 › « Appel unique vs multi-agents » (TRC, TFR-M, TFR-W, abstention, multiplicateur de coût, trois politiques, statistiques de la critique) → S-12 d'une tentative (chronologie des agents, premier et dernier brouillon côte à côte avec leurs issues). Toute nouvelle version des gabarits `ma` suit J-04 et est notée dans `docs/prompt-journal.md`.

### J-05 — Analyse des fausses réparations (P0)
S-11 → tuile TFR-M → S-13 (liste) → S-12 (diff du cas, modifications proposées, raisonnement du modèle, oracles en échec, sentinelles survivantes, heuristiques).

### Parcours de retour
L'étudiant relance S-08 sur une exécution existante, ou S-06 `--resume`.

## 7. Spécification des actions

| Action | Validation des entrées | Chargement | Succès | Erreurs | Délai |
|---|---|---|---|---|---|
| S-01 doctor | `--mode` ∈ {live, replay} | liste de contrôles avec ✓/✗ au fil de l'eau | « Environnement prêt (mode X) », code 0 | ST-01 à ST-04 avec la commande corrective, code 3 | 10 s par contrôle |
| S-02 case new | id `^C\d{2}$`, non existant, non retiré | — | chemin du dépôt de travail | « C07 existe déjà » / « C07 est retiré », code 1 | — |
| S-03 capture | dépôt de travail existant ; diff non vide | — | fichier écrit + résumé (fichiers, lignes ±) | « Aucun changement à capturer », code 1 ; « Le diff touche des fichiers hors src/ », code 1 | — |
| S-04 validate | ids existants | barre de progression par cas | tableau cas × contrôles (base, after rouge, échecs attendus, fix+oracles, sentinelles, message neutre) ; « 32/32 valides » | lignes ✗ avec le contrôle fautif ; code 2 si ≥ 1 invalide | 120 s par exécution Maven |
| S-06 run | config valide (Pydantic) ; modèles disponibles (live) ; cache complet vérifié d'avance (rejeu) | ST-07 progression | « Exécution R-… terminée : 64 tentatives » + mini-synthèse (TRC, TFR-M, TFR-W) + chemin du rapport | ST-02, ST-03, ST-04, ST-05, ST-06 | 120 s Maven, 300 s LLM |
| S-07 eval | run existant et COMPLETED (sinon avertissement « résultats partiels ») | — | tableau des métriques avec IC | « Exécution introuvable », code 1 | — |
| S-08 report | run(s) existant(s) | — | « Rapport : results/runs/R-…/report.html » (+ ouverture si `--open`) | idem S-07 | — |
| S-09 journal | run existant | — | chemin de `prompt-journal.md` | idem | — |
| S-10 kappa | `annotations.csv` avec 2 annotateurs par cas | — | κ global et par classe + liste des désaccords | « Cas annotés une seule fois : C12, C14 », code 2 | — |

Pas de mode hors ligne à gérer : tout est local ; seul Ollama peut manquer (ST-03).

## 8. Navigation

CLI : `tmender --help`, `tmender <groupe> --help` ; chaque erreur se termine par une ligne « → Que faire : … ». Rapport : page unique, sommaire fixe à gauche (Synthèse, Comparaisons, Fausses réparations, Détail par cas, Journal, Méthodologie) ; chaque ligne de tableau renvoie vers son ancre S-12 ; bouton « ↑ Sommaire ».

## 9. États vides, chargement, blocage

| ID | Écran | État | Message |
|---|---|---|---|
| ST-01 | S-01 | JDK, Git ou Python absent | « Java 21 introuvable. → Installez Temurin 21 puis relancez `tmender doctor`. » |
| ST-02 | S-01, S-06 | Modèle absent (FM-02) | « Le modèle qwen2.5-coder:3b-instruct-q4_K_M n'est pas installé. → `ollama pull qwen2.5-coder:3b-instruct-q4_K_M` » |
| ST-03 | S-01, S-06 | Ollama injoignable (FM-01, FM-05) | « Ollama ne répond pas sur http://localhost:11434 (3 essais). Exécution R-… interrompue après 17/64 tentatives. → Lancez `ollama serve`, puis `tmender run --resume R-…`. Pour une erreur de mémoire GPU, essayez un modèle plus petit. » |
| ST-04 | S-01, S-06 | Maven hors ligne sans dépendances, disque plein (FM-10, FM-13) | « Dépendance Maven introuvable hors ligne. → `tmender doctor --prefetch` (nécessite Internet une fois). » / « Espace disque insuffisant (< 2 Go). » |
| ST-05 | S-06 | Cache manquant en rejeu (FM-11) | « Rejeu impossible : 3 réponses absentes du cache (C04/fs/v2/rep0…). Le prompt a changé depuis l'exécution de référence ? → Relancez en live ou revenez au commit de référence. » |
| ST-06 | S-06 | Exécution interrompue (Ctrl+C, FM-12) | « Exécution R-… interrompue (41/64). → `tmender run --resume R-…` » |
| ST-07 | S-06 | Progression | `C07 [fs/v1 rep0] ▸ LLM… 18 s` ; en `MULTI_AGENT` : `C07 [ma/v1 rep0] ▸ critique (tour 2, appel 5/7)… 9 s` ; barre globale + ETA ; compteurs ✓ CORRECT · ✗ FR-M · ⚠ FR-W · ○ autres · ! sorties invalides · ⊗ rejetés par la critique (MULTI_AGENT) |
| ST-08 | S-05, S-04 | Aucun cas | « Aucun cas dans benchmark/cases. → `tmender case new C01` » |
| ST-09 | S-07, S-08 | Aucune exécution | « Aucune exécution dans results/runs. → `tmender run --config configs/smoke.yaml` » |
| ST-10 | S-13 | Aucune fausse réparation | « Aucune fausse réparation détectée dans cette exécution. » (état normal, pas d'erreur) |
| ST-11 | S-12 | Tentative FAILED | Encadré : statut (INVALID_OUTPUT, PATCH_FAILED…), réponse brute du LLM, erreur de validation |
| ST-12 | S-14 | Une seule configuration | « Une seule configuration dans cette exécution : utilisez `--compare` ou la config `full`. » |
| ST-13 | S-14 | Multi-agents sans point de comparaison | « Aucune tentative à appel unique avec le même modèle : ajoutez `--compare <run full>` pour comparer à l'appel unique. » |
| ST-14 | S-12 | Tentative rejetée par la critique (FM-17) | Badge « ⊗ Rejeté par la critique » ; motifs du dernier tour ; issue du dernier brouillon affichée comme « si soumis : … » |
| ST-16 | S-01, S-06 | Modèle pas entièrement sur le GPU (FM-19) | « ✗ gpu-modèle : qwen2.5-coder:3b-instruct-q4_K_M n'est qu'à 80 % sur le GPU. → Fermez les applications qui utilisent le GPU, réduisez `num_ctx` ou choisissez un modèle plus petit. » ; en exécution : « Exécution interrompue : … Le modèle doit tourner entièrement sur le GPU (ADR-15). → … `tmender run --resume` » |

## 10. Sessions

Sans objet. L'« état » persistant est l'exécution (E-run), reprenable.

## 11. Notifications

Fin d'exécution : sonnerie du terminal (`\a`) si `--bell` ; rien d'autre.

## 12. Cycle de vie des comptes

Sans objet.

## 13. Actions destructives

| Action | Protection |
|---|---|
| `run --redo` (remplace des tentatives) | Confirmation « Remplacer N tentatives existantes ? [o/N] » ; `--yes` pour scripter |
| `case capture` sur une étape existante | Confirmation avant d'écraser le patch |
| Suppression de répertoires de travail | Automatique, limitée à `%TEMP%\tm` et `work/` |

Aucune commande ne supprime de cas ni d'exécution (suppression manuelle via Git).

## 14. États système (pannes du System Design)

| FM | État visible |
|---|---|
| FM-01, FM-05 | ST-03 |
| FM-02 | ST-02 |
| FM-03, FM-04 | compteur « sorties invalides » dans ST-07 ; ST-11 dans S-12 |
| FM-06 | badge « contexte tronqué » dans S-12 |
| FM-07, FM-09 | ST-11 (PATCH_FAILED / FORBIDDEN_API + API repérée) |
| FM-08 | S-12 « Délai de 120 s dépassé : exécution arrêtée » |
| FM-10, FM-13 | ST-04 |
| FM-11 | ST-05 |
| FM-12 | ST-06 |
| FM-14 | avertissement dans ST-07 « Impossible de supprimer … (fichier verrouillé), ignoré » |
| FM-15 | aucun (bloqué par les tests avant exécution) |
| FM-16 | note dans S-11 › Méthodologie : « En live, les résultats peuvent varier ; seul le rejeu est déterministe. » |
| FM-17 | ST-14 dans S-12 ; compteur ⊗ dans ST-07 |
| FM-19 | ST-16 dans S-01 (`doctor`) et S-06 (exécution) |

## 15. Accessibilité

CLI : respecte `NO_COLOR` et `--no-color` ; chaque statut a un symbole **et** un mot (jamais la couleur seule) ; pas d'animation si la sortie n'est pas un terminal. Rapport : voir [Design Brief](07-design-brief.md) §20 (WCAG 2.2 AA).

## 16. Textes clés

Le rapport définit chaque métrique au survol et dans « Méthodologie », reprenant le glossaire du PRD : « Réparation correcte », « Fausse réparation masquante », « Fausse réparation affaiblissante », TRC, TFR-M, TFR-W, TFR-P.

## 17. Hypothèses et questions

Hypothèse : le terminal de référence prend en charge UTF-8 (symboles ✓ ✗ ⚠) ; sinon repli ASCII `[OK] [FR-M] [FR-W]` automatique si l'encodage n'est pas UTF-8.
