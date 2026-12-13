# Proposition de système sous test — ShopCart

À envoyer à l'enseignant (T1.4, Q-03). **Réponse (2026-12-13) :** ShopCart est validé comme SUT (D-10). **Étiquettes (A-03.1 / D-11) :** les 32 `truth.yaml` sont validés, inchangés. Porte M2 close.

## Message

Objet : validation du système sous test du projet TestMender (Sujet 3)

Bonjour,

Nous construisons un benchmark de réparation de tests JUnit. Le système sous test est ShopCart, un mini-projet Java 21 écrit pour l'occasion (panier, remises, taxes, stock, commande, livraison). Il ne provient pas d'un dépôt public, afin que le modèle local ne l'ait pas mémorisé.

La base passe tous ses tests. Chaque cas du benchmark est un patch sur cette base. La vérité terrain (étiquette, correctif, oracles, mutants) est isolée du prompt.

Pouvez-vous valider ShopCart comme système sous test, ou préférez-vous imposer un projet existant ?

Merci,

## Pourquoi ce choix

- Six paquets prévus par le TRD §5 : `model`, `pricing`, `tax`, `inventory`, `checkout`, `shipping`.
- Assertions JUnit uniquement, pour les heuristiques d'affaiblissement.
- Aucune dépendance au-delà de JUnit 5. Maven Wrapper, mode hors ligne après un préchargement.

## Statut

| Date | Fait |
|---|---|
| 2026-12-06 | Proposition rédigée. Envoi en attente de la personne qui a l'adresse de l'enseignant. |
