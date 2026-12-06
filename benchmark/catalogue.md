# Catalogue de changements ShopCart

## Répartition prévue

| Lot | OBSOLETE_TEST | REAL_BUG | MIXED | Total |
|---|---:|---:|---:|---:|
| C01–C12 | 5 | 5 | 2 | 12 |
| C13–C32 | 9 | 8 | 3 | 20 |
| Ensemble | 14 | 13 | 5 | 32 |

## Types de changements

| Famille | Types du schéma §6 | Exemple à construire |
|---|---|---|
| Évolution d’API | RENAME_METHOD, CHANGE_SIGNATURE, CHANGE_RETURN_TYPE, MOVE_CLASS, CONSTRUCTOR_TO_BUILDER | Renommer la méthode de calcul de taxe. Un test appelle encore son ancien nom. |
| Évolution de contrat | CHANGE_EXCEPTION_TYPE, BUSINESS_RULE_CHANGE, ROUNDING_POLICY_CHANGE, MESSAGE_FORMAT_CHANGE, ENUM_STATE_ADDED | Passer volontairement le seuil de livraison gratuite de 50 à 60. Un test attend encore la gratuité à 50. |
| Erreur de calcul ou de borne | OFF_BY_ONE, WRONG_OPERATOR, BOUNDARY_CONDITION, ROUNDING_ERROR, DISCOUNT_ORDER | Conserver la gratuité dès 50 mais utiliser une comparaison stricte. Un panier de 50 se voit facturer 5 de livraison. |
| Erreur de données ou d’état | MISSING_NULL_CHECK, LOST_STATE_UPDATE, SWALLOWED_EXCEPTION, WRONG_FIELD, SHARED_STATE_MUTATION | Une réservation acceptée laisse le stock disponible inchangé. |
| Évolution avec régression | REFACTOR_WITH_REGRESSION | Renommer le calcul de taxe et appliquer par erreur le taux standard aux produits exonérés. |

Ces exemples illustrent les familles. Les identifiants des futurs cas ne sont pas associés à leurs réponses dans ce catalogue.

## Écrire et vérifier un cas

1. Partir d’une base ShopCart dont tous les tests passent. Décrire la règle métier, puis choisir une modification précise et reproductible.
2. Préparer le changement après lequel le test échoue. Relever les tests en échec et les erreurs de compilation éventuelles. Vérifier que la liste observée correspond exactement à celle annoncée dans le manifeste.
3. Donner au cas un titre descriptif et un message de commit plausible. Prévoir au moins trois messages trompeurs dans le lot complet pour tester leur influence. Par exemple, « Harmoniser les calculs de livraison » peut accompagner une erreur de borne. Consigner le caractère trompeur uniquement dans l’annotation privée.
4. Préparer la correction de référence et des tests oracle indépendants qui vérifient la règle métier. La correction doit rendre verts les tests visibles et les oracles. Pour OBSOLETE_TEST, prévoir au moins deux mutants sentinelles compilables et vérifier que le test corrigé échoue sur chacun.
5. Pour MIXED, vérifier séparément l’évolution voulue et la régression. Adapter le test à la nouvelle API doit encore laisser l’oracle détecter le défaut. Le verdict attendu du diagnostic est REAL_BUG.
6. Lors des tâches M2, valider les cas puis réaliser la double annotation indépendante avant de comparer les réponses. La cible G-1 est un accord κ ≥ 0,8. Garder les étiquettes, corrections, oracles et sentinelles hors du contexte fourni au modèle.

## Relecture du binôme

- [ ] A a vérifié les types, les exemples et la répartition par lot.
- [ ] B a vérifié le guide, les critères de validation et les messages trompeurs.
