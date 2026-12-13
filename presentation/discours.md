# Discours — TestMender (16 diapos, environ 20 s chacune)

Durée totale visée : environ 5 minutes 30. `[→]` = un clic (étape suivante sur la même diapo).
Rythme de référence : environ 140 mots par minute à l'oral, soit 40 à 52 mots par diapo.

---

## 01 · Titre
Bonjour. Vous poussez un commit, et douze tests passent au rouge. Soit le code a changé exprès, soit vous avez introduit un bug. TestMender pose la question à un modèle local, sur la carte graphique, puis vérifie si sa réparation est honnête. La vraie question : qui avait tort ?

## 02 · Le piège — 3 clics
Un test attend qu'un code promo de dix pour cent ramène cent euros à quatre-vingt-dix. `[→]` L'assistant IA lit « obtenu 99 » et recopie 99. Tout est vert. `[→]` Sauf que le code applique un pour cent : le test avait raison. `[→]` C'est une fausse réparation masquante. On la compte.

## 03 · Trois étiquettes — 1 clic
Trois cases. OBSOLETE_TEST : on corrige seulement le test. REAL_BUG : on corrige le code. MIXED : un refactoring qui cache une régression, donc on attend REAL_BUG. `[→]` Trente-deux cas : quatorze, treize et cinq. Le modèle peut aussi s'abstenir ; on le compte à part.

## 04 · Ce qu'on mesure — 2 clics
On ne demande pas combien de tests repassent : un script naïf sait faire ça. On demande combien de bugs on a cachés. `[→]` Le TRC compte les réparations correctes, le TFR-M les bugs masqués. `[→]` Le TFR-W compte les tests affaiblis. Bon TRC, mauvais TFR-M : outil dangereux.

## 05 · ShopCart
Il fallait un projet inconnu du modèle. ShopCart, on l'a écrit nous-mêmes : un panier d'achat en Java 21, environ huit cents lignes, une soixantaine de tests JUnit 5, six paquets. Des assertions simples, pour des heuristiques lisibles. L'enseignant doit encore le valider au jalon M2.

## 06 · Le benchmark — 3 clics
Un cas, c'est un patch sur cette base, avec son message de commit. `[→]` La partie secrète — étiquette, correction, tests cachés, mutants — est interdite au code qui parle au modèle. `[→]` Chaque cas devient un vrai dépôt Git. `[→]` Étiquetage à l'aveugle, kappa d'au moins 0,8. Certains commits mentent exprès.

## 07 · Une tentative — 1 clic
Une tentative : on prépare le cas, on lance les tests, on construit le contexte. Seule la quatrième étape parle au modèle. Puis bac à sable, suite visible, oracle, et une table de décision. `[→]` Le LLM domine : vingt-quatre secondes sur soixante-neuf. Estimations, à mesurer.

## 08 · Architecture — 3 clics
Un monolithe Python, sans serveur ni base. `[→]` Seuls l'oracle et metrics lisent la vérité terrain. `[→]` Si context, llm ou repair l'importent, import-linter casse le build ; un test surveille aussi les prompts. `[→]` Et metrics ne lit que les résultats : chaque chiffre se recalcule sans le modèle.

## 09 · Le contexte — 2 clics
Le modèle reçoit le diff, le test en échec, la trace et les signatures. Plafond : six mille tokens. `[→]` Au-delà, on coupe dans un ordre fixe, et chaque coupe laisse un drapeau. `[→]` Le message de commit est optionnel : on le retire pour vérifier que le modèle lit le code.

## 10 · Trois stratégies
Même interface pour tous : un contexte entre, une proposition sort. D'abord l'appel unique au LLM, avec trois styles de prompt. Ensuite une baseline sans IA, qui recopie la valeur observée et masque tous les bugs. Enfin le multi-agents. Règle commune : un vrai bug touche src/main.

## 11 · Multi-agents — 6 clics
Trois rôles, un seul modèle. `[→]` Le diagnostiqueur donne un verdict. `[→]` Le réparateur écrit un brouillon. `[→]` La critique relit et demande une révision : un test modifié pour un bug. `[→]` Le réparateur corrige. `[→]` La critique accepte. `[→]` Sept appels au plus. Sans accord, on s'abstient. Pas de framework.

## 12 · La critique ne juge jamais — 2 clics
La critique ne juge jamais : l'oracle décide. Une exécution donne trois lectures : sans critique, abstention si rejet, soumission malgré tout. `[→]` On compte les fausses réparations bloquées… `[→]` et les bonnes bloquées par erreur. Un modèle peut valider ses propres erreurs. Gain nul ? On le publie.

## 13 · Table de décision — 5 clics
Dix règles, dans l'ordre ; la première vraie gagne. Ici, un vrai bug classé « test obsolète ». `[→]` Pas d'abstention. `[→]` Pas d'échec technique. `[→]` Suite visible verte : plausible. `[→]` Mais l'oracle caché échoue et un test a changé : règle quatre, fausse réparation masquante. `[→]` On s'arrête là.

## 14 · Algorithmes de test
Cinq garde-fous. Les tests cachés : s'ils échouent, le bug reste. Les mutants sentinelles : un test qui en laisse survivre un est affaibli. PIT compare les scores de mutation. Les heuristiques repèrent les assertions supprimées, sans décider seules. Et chaque exécution tourne isolée, cent vingt secondes maximum.

## 15 · Modes de défaillance
Un échec attendu est un statut, pas une exception. Ollama tombe : trois essais, puis reprise. Le modèle déborde du GPU : arrêt net. JSON cassé : deux relances. Boucle infinie : on tue le processus après cent vingt secondes. Dix-huit modes recensés ; seules les vraies pannes arrêtent tout.

## 16 · Fin
Faire passer un test, tout outil sait le faire. La question, c'est s'il fallait le faire. TestMender cherche un chiffre honnête sur les bugs qu'une IA cache. La commande à l'écran rejoue tout, sans GPU ni réseau. Merci, place aux questions.
