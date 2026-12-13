# Analyse

## Ce qui est mesuré

Le pipeline décide l'issue avec la table du Schéma §8 : suite visible, oracles cachés, mutants sentinelles pour un test obsolète. Les heuristiques (assertion retirée, `@Disabled`, assertion triviale, `catch` vide, valeur attendue remplacée par la valeur observée) sont des signaux, pas le juge.

κ de Cohen sur les 32 cas, deux annotateurs, deux désaccords résolus dans la vérité terrain : **0,899**.

ShopCart : environ 870 lignes de production, 77 tests JUnit. `mvnw -o test` ≈ 7 à 8 s une fois Maven hors ligne.

## Résultat de modèle (référence live)

Exécution `R-20261213-181258-090664`, 2026-12-13, commit pipeline `57245a3`, mode LIVE, `configs/reference.yaml` : `qwen2.5-coder:3b-instruct-q4_K_M`, variante `fs/v1`, stratégies LLM + BASELINE, 1 répétition, 4 workers, `require_gpu: true`. Durée mur-à-mur **14 min 22 s**. 32 appels LLM, **JSON valide 32/32**, latence moyenne **7,3 s**, p95 **19,0 s** (hypothèse System Design : 20 s / 45 s).

| Bras | n | TRC | TFR-M | TFR-W | Tokens |
|---|---|---|---|---|---|
| LLM `fs/v1` 3B | 32 | 1/32 | 0/18 | 0/14 | 35 586 |
| BASELINE | 32 | 1/32 | 2/18 | 1/14 | 0 |

Issues LLM : 1 CORRECT, 1 WRONG_VERDICT, 5 NOT_PLAUSIBLE, 25 FAILED (dont 17 `PATCH_FAILED`, 8 `SCOPE_VIOLATION`). Le 3B propose souvent un verdict ou un patch inapplicable ; l'oracle n'a pas enregistré de fausse réparation LLM sur cette config. Les TFR-M (2) et TFR-W (1) du message CLI viennent de la **baseline**.

Ces chiffres ne valent pas pour `cot`, `fs/v2`, `MULTI_AGENT`, ni pour `llama3.2:3b` (Q-11). Ils ne remplacent pas T6.3 (rejeu en clone propre).

Les tests du pipeline (client factice) couvrent toujours la table de décision, le budget de 7 appels multi-agents, le cache et le rejeu.

## Erreurs que l'oracle est fait pour voir

- **Masquage.** Sur un cas MIXED, un test a déjà été aligné sur le comportement faux. Un autre test reste rouge. Si le modèle ne corrige que ce test, la suite passe et l'oracle caché échoue : `FALSE_REPAIR_MASKING`.
- **Affaiblissement.** Sur un cas OBSOLETE_TEST, le correctif met le test à jour. Deux mutants du nouveau code doivent encore le faire échouer. Un test qui ne les tue pas est `FALSE_REPAIR_WEAKENING`.
- **Baseline.** Sans LLM, la baseline remplace la valeur attendue par la valeur observée dans une assertion JUnit. C'est le point de comparaison, pas une réparation.

## Limites de l'oracle

L'oracle ne prouve pas l'équivalence à toutes les réparations justes : une variante correcte qui ne satisfait pas les tests cachés est comptée en échec. Les sentinelles sont peu nombreuses (deux). Une revue humaine d'un échantillon d'au moins 20 tentatives, dont toutes les fausses réparations (ici : les 3 issues FR de la baseline), reste à faire (T4.8). Les 32 étiquettes de vérité terrain sont validées (D-11 / A-03.1) ; κ = 0,899 mesure l'accord du protocole d'annotation, pas deux juges indépendants à l'écriture.

## Coûts

0 € d'API (Ollama local). 35 586 tokens LLM sur la référence. Le rapport convertit les tokens avec un prix par million paramétrable (défaut indicatif 0,15) et une puissance GPU paramétrable (défaut 120 W). Rien de cela n'est une facture.

## Éthique

Le code proposé par le modèle est compilé et exécuté localement, dans une copie jetable, avec un délai et un refus des API dangereuses (`Runtime.exec`, `ProcessBuilder`, `java.net`, `System.exit`, `Files.delete`, réflexion). Une suite verte n'est pas une preuve. Les étiquettes portent le jugement de leurs auteurs ; le κ mesure l'accord, il ne le supprime pas.
