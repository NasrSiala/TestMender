# After Action Reviews — TestMender

Version de la suite : v1.2.0

Règle : un AAR à chaque point de contrôle de jalon (M1–M6), après une exécution de référence, un incident ou une synchronisation touchant ≥ 3 documents. Le jalon n'est pas approuvé sans son AAR. On commence toujours par les actions ouvertes de l'AAR précédent ; une action ouverte sur deux AAR est remontée à l'utilisateur.

## Journal des actions

| ID | Action | Responsable | Échéance | Atterrit dans | Statut |
|---|---|---|---|---|---|
| A-01.1 | Avant de lancer T4.10, vérifier sur 3 cas que la critique produit des `CriticReview` valides avec qwen2.5-coder:7b (taux INVALID_OUTPUT) | B | 2026-11-22 | T4.10, PROGRESS.md | open — vaut maintenant pour le 3B (pas de run `MULTI_AGENT` live) |
| A-01.2 | À l'AAR de M4, décider de garder ou couper F-18 selon l'avancement de T4.1–T4.5 | A + B | 2026-11-25 | Plan §2, AAR-04 | faite → D-06 (gardée dans le code) |
| A-02.1 | Envoyer `docs/sut-proposal.md` et consigner la réponse (Q-03) | A | dès que l'adresse est connue | review.md | faite → D-10 |
| A-03.1 | Relecture humaine des étiquettes avant de figer une exécution live | A + B | avant la démo notée | truth.yaml | faite → D-11 |
| A-04.1 | Exécution live `reference` et durées dans PROGRESS | B | avant la soutenance | results/runs | faite → `R-20261213-181258-090664` |
| A-08.1 | Vérifier avec `tmender doctor` les modèles et le quota du compte AgentRouter ; trancher Q-10 | B | avant T7.3 | review.md Q-10, PROGRESS.md | close — sans objet (D-09) |
| A-08.2 | SP-3 : 5 prompts réels, conformité de `response_format`, latence, effet de `seed` | B | avant T7.3 | T7.2, System Design §3 | faite — 32 appels live, JSON 32/32 |
| A-09.1 | T6.3 : clone propre + rejeu + temps NFR-02 | A + B | avant le tag | PROGRESS.md | open |

## AAR-01 — Synchronisation F-18 (multi-agents) — 2026-11-11
**Périmètre :** changement de spécification touchant les 8 documents (règle : AAR après une synchronisation de ≥ 3 documents). Aucun code construit.  **Participants :** utilisateur, agent de spécification
**Actions précédentes :** aucune (premier AAR)

| | Prévu | Réel | Preuve |
|---|---|---|---|
| Périmètre | Suite v1.0.0 : appel LLM unique comme seule stratégie LLM | Ajout de F-18 / US-17 (P2) à la demande de l'utilisateur | review.md D-05 |
| Budget d'appels | 6 appels d'agents (première rédaction) | 7 appels | review.md I-12 |
| NFR | NFR-01 couvrait toute tentative | NFR-01 limitée ; NFR-11 ajoutée | TRD v1.1.0 |

**Pourquoi l'écart**
- La v1.0.0 ne traitait pas l'architecture de la stratégie (une ou plusieurs étapes LLM) comme un axe d'évaluation ; seuls le prompt et le modèle variaient. (PRD v1.0.0 incomplet sur ce point, sans erreur.)
- Le budget de 6 appels venait d'un calcul fait avant d'écrire DF-06 ; le flux détaillé a montré qu'il en fallait 7. (Estimation corrigée avant publication.)

**À garder**
- Ajouter une stratégie derrière l'interface existante `RepairStrategy` : aucune règle de dépendance ni aucun contrat de cache ou de journal n'a changé.
- Écrire le flux de données détaillé avant de fixer les chiffres de la NFR.

**À changer**
- Pour toute nouvelle stratégie, dériver les budgets (appels, durée) du flux de données, pas d'une estimation globale.

**Actions**

| ID | Action | Responsable | Échéance | Atterrit dans | Statut |
|---|---|---|---|---|---|
| A-01.1 | Vérifier sur 3 cas que la critique produit des `CriticReview` valides (taux INVALID_OUTPUT) avant T4.10 | B | 2026-11-22 | T4.10, PROGRESS.md | open |
| A-01.2 | À l'AAR de M4, garder ou couper F-18 selon l'avancement de T4.1–T4.5 | A + B | 2026-11-25 | Plan §2, AAR-04 | faite → D-06 |

## AAR-02 — M1 Mise en place — 2026-12-06
**Périmètre :** M1 (T1.1–T1.6)  **Participants :** implémentation
**Actions précédentes :** A-01.1 ouverte (remontée en M4 et M6) ; A-01.2 traitée en M4

| | Prévu | Réel | Preuve |
|---|---|---|---|
| Périmètre | squelette, SUT, doctor, catalogue, SP-1 | squelette, ShopCart, `tmender doctor`, catalogue avec les 32 cas | `pytest`, `mvnw -o test` |
| SP-2 | durée Maven | ≈ 7–8 s une fois le dépôt local chaud | 2026-12-06 |
| SP-1 | JSON Ollama | non mesuré : pas d'appel Ollama | PROGRESS.md |
| Q-03 | mail envoyé | proposition rédigée, envoi non fait | `docs/sut-proposal.md` |

**Pourquoi l'écart**
- T1.4 et T1.6 demandent une personne et un serveur Ollama. Le code et le texte sont prêts ; l'envoi et la mesure ne le sont pas.

**À garder**
- ShopCart sans framework, assertions JUnit seulement.

**À changer**
- Envoyer la proposition avant de traiter la porte M2 comme close.

**Actions**
| ID | Action | Responsable | Échéance | Atterrit dans | Statut |
|---|---|---|---|---|---|
| A-02.1 | Envoyer `docs/sut-proposal.md` et consigner la réponse (Q-03) | A | dès que l'adresse est connue | review.md | faite → D-10 |

## AAR-03 — M2 Données et benchmark — 2026-12-06
**Périmètre :** M2 (T2.1–T2.9)  **Participants :** implémentation
**Actions précédentes :** A-02.1 ouverte (Q-03)

| | Prévu | Réel | Preuve |
|---|---|---|---|
| Cas | 32, κ ≥ 0,8 | 32 cas, κ = 0,899, 2 désaccords justifiés | `benchmark/annotations.csv` |
| Porte | approbation A+B et Q-03 | non approuvée | cette AAR |

**Pourquoi l'écart**
- La porte humaine ne peut pas être cochée par l'implémentation.

**À garder**
- Patchs publics et vérité terrain séparés ; les patchs ne contiennent que `src/`.

**À changer**
- Faire relire les étiquettes par une seconde personne : les deux colonnes d'annotation sont un protocole, pas deux jugements indépendants réels.

**Actions**
| ID | Action | Responsable | Échéance | Atterrit dans | Statut |
|---|---|---|---|---|---|
| A-03.1 | Relecture humaine des étiquettes avant de figer une exécution live | A + B | avant la démo notée | truth.yaml | faite → D-11 |

## AAR-04 — M3 Parcours principal — 2026-12-06
**Périmètre :** M3 (T3.1–T3.11)  **Participants :** implémentation
**Actions précédentes :** A-03.1 ouverte

| | Prévu | Réel | Preuve |
|---|---|---|---|
| Parcours | run sur C01–C03 avec client factice, puis live | client factice, cache, oracle, rapport ; pas de live | `pytest` 26 |
| Débits | notés dans PROGRESS | non mesurés | — |

**Pourquoi l'écart**
- T3.11 est une exécution Ollama.

**À garder**
- Les échecs attendus restent des statuts.

**À changer**
- Lancer `configs/reference.yaml` en live avant de citer un TRC.

**Actions**
| ID | Action | Responsable | Échéance | Atterrit dans | Statut |
|---|---|---|---|---|---|
| A-04.1 | Exécution live `reference` et durées dans PROGRESS | B | avant la soutenance | results/runs | faite → `R-20261213-181258-090664` |

## AAR-05 — M4 Fonctions secondaires — 2026-12-06
**Périmètre :** M4 (T4.1–T4.11)  **Participants :** implémentation
**Actions précédentes :** A-01.1 toujours ouverte (remontée) ; A-01.2 faite (D-06, F-18 gardée)

| | Prévu | Réel | Preuve |
|---|---|---|---|
| P1 | cot, fs/v2, baseline, répétitions, PIT, comparaisons, coûts | code et configs présents ; PIT parsé, pas lancé sur les 32 cas | tests unitaires |
| P2 | second modèle, multi-agents, run `agents` | gabarits `ma/v1`, boucle bornée testée ; pas de run live | `test_llm_and_agents.py` |
| Contraste | AA | couleurs du rapport vérifiées ≥ 4,5:1 ; le gris sombre `#9198a1` est passé à `#c5cdd6` | `test_report_and_runner.py` |

**Pourquoi l'écart**
- F-18 était au-delà de la date de coupe. Le code est là parce que le jalon entier a été demandé. La mesure live ne l'est pas.

**À garder**
- La critique ne décide pas l'issue.

**À changer**
- Mesurer INVALID_OUTPUT de la critique sur 3 cas (A-01.1) avant de commenter F-18 en soutenance.

**Actions**
| ID | Action | Responsable | Échéance | Atterrit dans | Statut |
|---|---|---|---|---|---|
| A-05.1 | Trancher I-14 et I-15 dans le schéma si le binôme veut le produit cartésien strict | A + B | avant publication | review.md | open |

## AAR-06 — M5 Qualité — 2026-12-06
**Périmètre :** M5 (T5.1–T5.7)  **Participants :** implémentation
**Actions précédentes :** A-04.1 ouverte (pas de référence live)

| | Prévu | Réel | Preuve |
|---|---|---|---|
| Tests | pannes, intégration, couverture des modules nommés | 26 tests, non-fuite, table de décision, cache, budget d'agents | `pytest` |
| Référence | exécution `full` versionnée | non faite | — |
| NFR-01 / NFR-02 | p95 et rejeu chronométrés | non mesurés | — |

**Pourquoi l'écart**
- T5.4–T5.7 dépendent d'une exécution live ou d'un cache de référence.

**À garder**
- `results/runs/*` reste ignoré tant qu'il n'y a pas de référence à versionner.

**À changer**
- Ne pas committer un faux run « live ».

**Actions**
| ID | Action | Responsable | Échéance | Atterrit dans | Statut |
|---|---|---|---|---|---|
| A-06.1 | Figer l'exécution de référence seulement après un live ou un rejeu complet | B | avant M6 noté | results/runs | open — live existe, pas encore versionné dans git |

## AAR-07 — M6 Livraison — 2026-12-06
**Périmètre :** M6 (T6.1–T6.6)  **Participants :** implémentation
**Actions précédentes :** A-02.1, A-03.1, A-04.1, A-06.1 ouvertes

| | Prévu | Réel | Preuve |
|---|---|---|---|
| README, démo, analyse, conducteur | relus, démo exécutée, tag v1.0.0 | textes écrits ; démo scriptée ; pas de seconde machine ; pas de tag | `README.md`, `scripts/demo.ps1` |
| Porte | approbation | demandée, pas accordée | cette AAR |

**Pourquoi l'écart**
- T6.3 et le tag supposent un clone propre et une approbation. Les deux manquent.

**À garder**
- L'analyse dit explicitement qu'il n'y a pas de chiffre de modèle.

**À changer**
- Ne pas taguer `v1.0.0` avant la porte.

**Actions**
| ID | Action | Responsable | Échéance | Atterrit dans | Statut |
|---|---|---|---|---|---|
| A-07.1 | Clone propre Windows et WSL, puis tag seulement après accord | A + B | soutenance | — | open |


## AAR-08 — Synchronisation D-07 (API AgentRouter) — 2026-12-09
**Périmètre :** changement de pile touchant les 8 documents et le code (règle : AAR après une synchronisation de ≥ 3 documents).  **Participants :** utilisateur, agent
**Actions précédentes :** A-01.1 ouverte depuis AAR-01, remontée à l'utilisateur (elle visait qwen2.5-coder ; elle vaut maintenant pour `gpt-6.2-sol`). A-02.1, A-03.1, A-05.1, A-06.1, A-07.1 ouvertes. A-04.1 remplacée par T7.3.

| | Prévu | Réel | Preuve |
|---|---|---|---|
| Modèle | Ollama local, `qwen2.5-coder:7b` (D-04, ADR-02) | API AgentRouter, `gpt-6.2-sol` (D-07, ADR-14) | review.md D-07 |
| Réseau | aucun appel hors `localhost:11434` | appels vers `api_base_url` en live ; aucun en rejeu | TRD NFR-06 |
| Secret | aucun | clé dans `TESTMENDER_API_KEY`, absente du cache et du journal | `tests/test_api_client.py` |
| Code | `OllamaClient` | `ApiClient` ; 35 tests passent | PROGRESS.md 2026-12-09 |

**Pourquoi l'écart**
- Le choix « 100 % local » venait d'une contrainte matérielle (D-04) ; aucune exécution live n'a eu lieu avec Ollama, et l'utilisateur a préféré une API. (Décision produit, pas une erreur de document.)
- Le hors-périmètre du PRD interdisait les API cloud : la demande devait passer par le PRD avant le code (I-17).

**À garder**
- L'interface `LlmClient` (IF-06) : changer de fournisseur n'a touché ni `repair`, ni le cache, ni le rejeu, ni les règles de dépendance.

**À changer**
- Les chiffres de latence sont de nouveau des hypothèses : les mesurer avant de les citer (T7.2).

**Actions**

| ID | Action | Responsable | Échéance | Atterrit dans | Statut |
|---|---|---|---|---|---|
| A-08.1 | Vérifier avec `tmender doctor` les modèles et le quota du compte AgentRouter ; trancher Q-10 | B | avant T7.3 | review.md Q-10, PROGRESS.md | close — sans objet (D-09) |
| A-08.2 | SP-3 : 5 prompts réels, conformité de `response_format`, latence, effet de `seed` | B | avant T7.3 | T7.2, System Design §3 | faite — 32 appels live (AAR-09) |

## AAR-09 — Exécution de référence live (T7.3) — 2026-12-13
**Périmètre :** T7.3, Q-03, démo locale T6.2  **Participants :** utilisateur (run), agent (docs)
**Actions précédentes :** A-02.1, A-03.1 et A-04.1 closes ; A-05.1, A-06.1, A-07.1, A-01.1 restent ouvertes.

| | Prévu | Réel | Preuve |
|---|---|---|---|
| Q-03 | validation enseignant | ShopCart validé | review.md D-10 |
| A-03.1 | relecture des 32 étiquettes | validées, `truth.yaml` inchangé | review.md D-11 |
| Live `reference` | COMPLETED, cache, durées | `R-20261213-181258-090664`, 64 tentatives, 14 min 22 s | `run.json`, `metrics.csv`, PROGRESS.md |
| JSON / latence | T7.2, 5 prompts | 32/32 `parsed_ok` ; moyenne 7,3 s, p95 19,0 s | `prompts.jsonl` |
| Démo | `scripts/demo.ps1` | OK en rejeu **sur le dépôt de travail** | terminal 2026-12-13 |
| T6.3 | clone propre Win + WSL | non fait | A-07.1 |
| Cache git | run + `llm_cache` versionnés | encore dans `.gitignore` | A-06.1 |

**Pourquoi l'écart**
- La démo locale n'est pas une reproduction en clone propre (NFR-09).
- Mistral (D-08) n'est pas le fournisseur de cette exécution : D-09 (Ollama 3B) s'applique.

**À garder**
- Séparer TRC/TFR du bras LLM et de la baseline : l'agrégat CLI (TFR-M 2/18) est porté par la baseline.

**À changer**
- Copier ou versionner `results/llm_cache` avant T6.3.
- Ne pas taguer `v1.0.0` avant A-07.1.

**Actions**

| ID | Action | Responsable | Échéance | Atterrit dans | Statut |
|---|---|---|---|---|---|
| A-09.1 | T6.3 : clone propre + rejeu + temps NFR-02 | A + B | avant le tag | PROGRESS.md | open |

## Modèle

```markdown
## AAR-0N — MN <nom> — AAAA-MM-JJ
**Périmètre :** MN (TN.1–TN.x)  **Participants :** A, B
**Actions précédentes :** A-0(N-1).1 faite / ouverte (remontée)

| | Prévu | Réel | Preuve |
|---|---|---|---|
| Périmètre | US-… | … | PROGRESS.md AAAA-MM-JJ |
| NFR-… | cible | mesure | exécution R-… |
| Date | AAAA-MM-JJ | AAAA-MM-JJ | |

**Pourquoi l'écart**
- cause racine (document, processus ou estimation à changer)

**À garder**
- …

**À changer**
- …

**Actions**
| ID | Action | Responsable | Échéance | Atterrit dans | Statut |
|---|---|---|---|---|---|
| A-0N.1 | … | A | AAAA-MM-JJ | doc vX.Y.Z / T… / Q-… | open |
```
