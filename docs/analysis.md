# Analyse

## Ce qui est mesuré

Le pipeline décide l'issue avec la table du Schéma §8 : suite visible, oracles cachés, mutants sentinelles pour un test obsolète. Les heuristiques (assertion retirée, `@Disabled`, assertion triviale, `catch` vide, valeur attendue remplacée par la valeur observée) sont des signaux, pas le juge.

κ de Cohen sur les 32 cas, deux annotateurs, deux désaccords résolus dans la vérité terrain : **0,899**.

ShopCart : environ 870 lignes de production, 77 tests JUnit. `mvnw -o test` ≈ 7 à 8 s une fois Maven hors ligne.

## Ce qui n'est pas un résultat de modèle

Aucune exécution live avec `qwen2.5-coder:7b` n'a été faite sur cette machine (Ollama non utilisé). Il n'y a donc pas de TRC, de TFR-M ni de coût GPU à rapporter comme performance du modèle. Les présenter serait faux.

Les tests du pipeline couvrent la table de décision, le budget de 7 appels multi-agents, le cache et le rejeu, avec un client factice.

## Erreurs que l'oracle est fait pour voir

- **Masquage.** Sur un cas MIXED, un test a déjà été aligné sur le comportement faux. Un autre test reste rouge. Si le modèle ne corrige que ce test, la suite passe et l'oracle caché échoue : `FALSE_REPAIR_MASKING`.
- **Affaiblissement.** Sur un cas OBSOLETE_TEST, le correctif met le test à jour. Deux mutants du nouveau code doivent encore le faire échouer. Un test qui ne les tue pas est `FALSE_REPAIR_WEAKENING`.
- **Baseline.** Sans LLM, la baseline remplace la valeur attendue par la valeur observée dans une assertion JUnit. C'est le point de comparaison, pas une réparation.

## Limites de l'oracle

L'oracle ne prouve pas l'équivalence à toutes les réparations justes : une variante correcte qui ne satisfait pas les tests cachés est comptée en échec. Les sentinelles sont peu nombreuses (deux). Une revue humaine d'un échantillon d'au moins 20 tentatives, dont toutes les fausses réparations, reste à faire quand une exécution live existera (T4.8).

## Coûts

0 € d'API. Le rapport convertit les tokens avec un prix par million paramétrable (défaut indicatif 0,15) et une puissance GPU paramétrable (défaut 120 W). Rien de cela n'est une facture.

## Éthique

Le code proposé par le modèle est compilé et exécuté localement, dans une copie jetable, avec un délai et un refus des API dangereuses (`Runtime.exec`, `ProcessBuilder`, `java.net`, `System.exit`, `Files.delete`, réflexion). Une suite verte n'est pas une preuve. Les étiquettes portent le jugement de leurs auteurs ; le κ mesure l'accord, il ne le supprime pas.
