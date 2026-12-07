# After Action Reviews — TestMender

Version de la suite : v1.1.0

Règle : un AAR à chaque point de contrôle de jalon (M1–M6), après une exécution de référence, un incident ou une synchronisation touchant ≥ 3 documents. Le jalon n'est pas approuvé sans son AAR. On commence toujours par les actions ouvertes de l'AAR précédent ; une action ouverte sur deux AAR est remontée à l'utilisateur.

## Journal des actions

| ID | Action | Responsable | Échéance | Atterrit dans | Statut |
|---|---|---|---|---|---|
| A-01.1 | Avant de lancer T4.10, vérifier sur 3 cas que la critique produit des `CriticReview` valides avec qwen2.5-coder:7b (taux INVALID_OUTPUT) | B | 2026-11-22 | T4.10, PROGRESS.md | open — remontée (pas de modèle live) |
| A-01.2 | À l'AAR de M4, décider de garder ou couper F-18 selon l'avancement de T4.1–T4.5 | A + B | 2026-11-25 | Plan §2, AAR-04 | faite → D-06 (gardée dans le code) |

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
| A-02.1 | Envoyer `docs/sut-proposal.md` et consigner la réponse (Q-03) | A | dès que l'adresse est connue | review.md | open |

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
| A-03.1 | Relecture humaine des étiquettes avant de figer une exécution live | A + B | avant la démo notée | truth.yaml | open |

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
| A-04.1 | Exécution live `reference` et durées dans PROGRESS | B | avant la soutenance | results/runs | open |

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
| A-06.1 | Figer l'exécution de référence seulement après un live ou un rejeu complet | B | avant M6 noté | results/runs | open |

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
