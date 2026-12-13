# Design Brief — TestMender (rapport HTML et sortie CLI)

| Champ | Valeur |
|---|---|
| Propriétaire | Binôme [TBD: Q-06] |
| Statut | Validé |
| Version | v1.3.0 |
| Dernière mise à jour | 2026-12-09 |
| Version de la suite | v1.3.0 |
| Documents liés | [PRD](01-prd.md) · [TRD](02-trd.md) · [App Flow](06-app-flow.md) · [Plan](08-implementation-plan.md) |

## 1. Objectifs

1. Un évaluateur comprend **en 30 secondes** les deux chiffres clés (TRC, TFR-M) et leur incertitude.
2. Une fausse réparation est **impossible à rater** et facile à examiner (diff, raisonnement du modèle, preuve).
3. Sobre et lisible en soutenance (vidéoprojecteur) et en impression.

## 2. Public et contexte

Enseignant (lecture attentive, écran ou projection), étudiants (analyse répétée). Desktop uniquement ; largeur cible 1280 px, lisible jusqu'à 1024 px ; impression A4.

## 3. Marque

Pas de marque. Nom « TestMender » en texte, sans logo.

## 4. Voix et ton

Factuel, précis, en français ; chiffres toujours accompagnés de leur dénominateur (« 14/32 ») et de leur IC. Pas de superlatifs (« excellent », « impressionnant »). Les limites sont énoncées à côté des résultats, pas cachées en annexe.

## 5. Références

Rapports de couverture JaCoCo/PIT (tableaux denses, liens vers le détail), vue de diff GitHub (lignes +/−).

## 6. Jetons (tokens)

Déclarés en variables CSS dans `report/templates/base.css`, thème clair par défaut, thème sombre via `prefers-color-scheme: dark`. Valeurs issues de la palette GitHub Primer (conçue pour AA) — **contraste à vérifier en T4.6**.

## 7. Couleurs

| Jeton | Rôle | Clair | Sombre |
|---|---|---|---|
| `--bg` | fond | `#ffffff` | `#0d1117` |
| `--bg-subtle` | fond des cartes, en-têtes de tableau | `#f6f8fa` | `#161b22` |
| `--fg` | texte | `#1f2328` | `#e6edf3` |
| `--fg-muted` | texte secondaire | `#59636e` | `#9198a1` |
| `--border` | bordures | `#d1d9e0` | `#3d444d` |
| `--accent` | liens, focus | `#0969da` | `#4493f8` |
| `--ok` | CORRECT | `#1a7f37` | `#3fb950` |
| `--danger` | FALSE_REPAIR_MASKING | `#d1242f` | `#f85149` |
| `--warn` | FALSE_REPAIR_WEAKENING | `#9a6700` | `#d29922` |
| `--info` | WRONG_VERDICT, ORACLE_FAILED | `#8250df` | `#a371f7` |
| `--neutral` | NOT_PLAUSIBLE, ABSTAINED, FAILED | `#59636e` | `#9198a1` |
| `--diff-add-bg` / `--diff-del-bg` | diff | `#dafbe1` / `#ffebe9` | `#033a16` / `#4b1113` |

Règle : texte coloré sur `--bg` ou `--bg-subtle` uniquement ; cible ≥ 4,5:1. Couleurs des séries de graphiques = jetons d'issue ci-dessus (une couleur = une issue, partout).

## 8. Typographie

| Usage | Police | Taille / graisse |
|---|---|---|
| Texte | `system-ui, -apple-system, "Segoe UI", Roboto, sans-serif` | 16 px / 400, interligne 1,5 |
| Titres | idem | h1 28 px/600 · h2 22 px/600 · h3 18 px/600 |
| Chiffres clés | idem, `font-variant-numeric: tabular-nums` | 36 px / 600 |
| Code, diff, prompts | `ui-monospace, "Cascadia Code", Consolas, monospace` | 13 px / 400 |

Aucune police web téléchargée (NFR-06).

## 9. Mise en page et espacement

Échelle 4 px : 4, 8, 12, 16, 24, 32, 48. Sommaire fixe à gauche 220 px ; contenu max 1100 px ; grille de tuiles 4 colonnes (2 sous 1024 px). Tableaux pleine largeur avec en-têtes collants.

## 10. Élévation

Pas d'ombres ; cartes = bordure 1 px `--border` + rayon 6 px.

## 11. Icônes

Glyphes Unicode doublés d'un mot : ✓ Correcte · ✗ Masquante · ⚠ Affaiblissante · ≠ Mauvais verdict · ⊘ Oracle en échec · ○ Non plausible · ? Abstention · ! Échec. Pas de bibliothèque d'icônes.

## 12. Images

Aucune image ; graphiques en SVG en ligne générés par le gabarit.

## 13. Mouvement

Aucun, sauf l'ouverture/fermeture native de `<details>`.

## 14. Composants

| ID | Composant | Variantes | États | Écrans |
|---|---|---|---|---|
| C-metric-tile | Tuile de métrique : libellé, valeur %, `num/den`, IC 95 % en petit, définition en `title` | neutre, danger (TFR-*) | normal, focus (lien vers la section) | S-11 |
| C-status-badge | Pastille d'issue : glyphe + mot + couleur de l'issue | 8 issues | — | S-11 à S-14 |
| C-confusion-matrix | Tableau 3×3 (étiquette × verdict) ; intensité de fond proportionnelle au nombre ; nombres toujours affichés | — | cellule vide = « 0 » | S-11, S-14 |
| C-data-table | Tableau triable côté serveur (tri par défaut : case_id) ; ligne cliquable vers S-12 | dense, normal | survol, focus, ligne d'une fausse réparation surlignée (bordure gauche 4 px `--danger`) | S-11 à S-14 |
| C-diff-view | Diff unifié ou blocs search/replace ; numéros de ligne ; `+`/`−` en plus de la couleur | diff Git, modifications proposées | replié par défaut au-delà de 40 lignes (`<details>`) | S-12 |
| C-bar-chart-ci | Barres horizontales SVG avec moustaches d'IC 95 % ; valeur écrite au bout | par variante, par modèle, baseline | — | S-14 |
| C-callout | Encadré : bordure gauche colorée + titre + texte | info, avertissement, danger | — | S-11 (limites), S-12 (ST-11) |
| C-prompt-view | Messages système/utilisateur/réponse brute en monospace, repliables | — | réponse invalide marquée ! | S-12 |
| C-agent-timeline | Chronologie verticale d'une tentative `MULTI_AGENT` : une ligne par appel (rôle, tour, décision, durée), chaque ligne dépliable en C-prompt-view ; décision de la critique en mot + glyphe (✓ ACCEPT, ↺ REVISE, ⤺ REJECT_VERDICT, ⊗ rejet final) | — | appel en relance JSON marqué ! ; dernier appel souligné | S-12 |
| C-draft-compare | Deux colonnes : premier brouillon / dernier brouillon, chacune avec C-diff-view et C-status-badge de son issue ; une seule colonne si les brouillons sont identiques | — | — | S-12 |
| C-toc | Sommaire fixe avec ancres | — | section courante soulignée (CSS `:target`) | toutes |
| C-cli-table | Tableau `rich` (S-04, S-07, S-01) | — | ✓/✗ par cellule | S-01, S-04, S-05, S-07, S-10 |
| C-cli-progress | Barre `rich` + compteurs (ST-07) | TTY / non-TTY (lignes simples) | — | S-06 |
| C-cli-error | Bloc d'erreur : titre rouge « Erreur », détail, ligne « → Que faire : » | erreur, avertissement | — | ST-01 à ST-06 |

## 15. États d'interaction

Liens : soulignés ; focus visible `outline: 2px solid var(--accent); outline-offset: 2px` ; survol des lignes `--bg-subtle`. Aucune interaction ne dépend de JavaScript (le rapport fonctionne JS désactivé).

## 16. Conventions de plateforme

CLI : options longues en kebab-case, `--help` partout, codes de sortie du TRD §8. HTML : un seul fichier, CSS en ligne.

## 17. Localisation

Français ; nombres au format français dans le texte (`43,8 %`), point décimal dans les CSV (lecture machine). Énumérations affichées traduites dans les pastilles, valeur brute dans les CSV.

## 18. Visualisation de données

Toujours : dénominateur et IC ; axe des pourcentages de 0 à 100 % (pas d'axe tronqué) ; pas de camembert ; pas de 3D ; légende directe sur les barres.

## 19. Notes par écran

- **S-11 Synthèse** : en-tête (run, mode, modèle, commit, date) → 4 tuiles : TRC, TFR-M, TFR-W, Exactitude → matrice de confusion → tableau des issues → C-callout « Limites » (taille du benchmark, modèle 7B, étiquettes produites par les auteurs).
- **S-12 Détail** : pastille d'issue + étiquette attendue + verdict et confiance → raisonnement du modèle → diff Git du cas → modifications proposées → résultats (suite, oracles, sentinelles tuées/survivantes) → heuristiques → prompts (repliés). Pour `MULTI_AGENT` : C-agent-timeline puis C-draft-compare, insérés avant les résultats.
- **S-13 Fausses réparations** : tableau filtré FR-M puis FR-W, avec la colonne « Preuve » (oracle en échec / sentinelle survivante).
- **S-14 Comparaisons** : C-bar-chart-ci du TRC et du TFR-M par variante, ablation du message de commit, baseline, modèles ; tableau des coûts (tokens, latence, équivalent cloud). Bloc « Appel unique vs multi-agents » : C-bar-chart-ci avec quatre barres par métrique (appel unique, MA sans critique, MA abstention si rejet, MA soumission si rejet), multiplicateur de coût, tableau des statistiques de la critique (REVISE, rejet final, FR bloquées, réparations correctes bloquées) avec dénominateurs.

## 20. Accessibilité (WCAG 2.2 AA)

Contraste ≥ 4,5:1 pour le texte, ≥ 3:1 pour les éléments graphiques ; jamais la couleur seule (glyphe + mot) ; tableaux avec `<th scope>` et `<caption>` ; SVG avec `<title>` et tableau de données équivalent dans un `<details>` ; ordre de tabulation logique ; `lang="fr"`.

## 21. Ressources

Aucune ressource externe ; tout est généré.

## 22. Remise

Gabarits Jinja2 dans `src/testmender/report/templates/` ; jetons dans `base.css`.

## 23. Validation

T4.6 : contrôle des contrastes (outil de contraste du navigateur, ou calcul en script) dans les deux thèmes ; rapport ouvert hors ligne ; impression A4 lisible ; navigation au clavier.

## 24. Contraintes

Pas de JavaScript requis ; pas de CDN ; un seul fichier HTML < 5 Mo pour l'exécution `full`.

## 25. Hypothèses et questions

Hypothèse : les valeurs Primer passent AA (à confirmer en T4.6, sinon assombrir/éclaircir de 10 %).
