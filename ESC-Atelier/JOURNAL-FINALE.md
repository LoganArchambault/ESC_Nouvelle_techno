# Journal de bord — Finale Blackjack (cours 15)

Comparaison de A1, A2, B1 et B2 : 100 000 mains d'entraînement par modèle, table vide au départ.

## Protocole appliqué

- Mesure au palier 0, puis tous les 2 000 mains jusqu'à 100 000 (51 paliers).
- À chaque palier : 500 mains de test, exploration à 0, N, S et Q figés. Le programme vérifie que la table est identique avant et après la mesure.
- Graine moteur de la séance de mesure i : `LocalClient(limites, seed=40_261_116 + i)`. `i` repart à 0 à chaque palier et pour chaque modèle. Une séance qui finit avant la fin des 500 mains (ruine ou objectif) est suivie de la séance suivante, avec les mains restantes.
- Graines de mesure séparées de l'entraînement : le hasard de la politique en mesure est `Random(40_261_116 + i + 100_000_000)`. L'entraînement utilise des graines moteur à partir de 500 000 000 (séances d'au plus 100 mains), avec le hasard de la politique décalé de 100 000 000.
- Les quatre modèles utilisent les mêmes listes de graines de mesure.
- Récompenses internes : victoire +1, nul 0, défaite −1.

| Modèle | État | Exploration (ε) | γ |
|---|---|---:|---:|
| A1 | (total, carte visible) | 0,15 | 1 |
| A2 | (total, carte visible) | 0,05 | 1 |
| B1 | (total, carte visible) | 0,15 | 0,8 |
| B2 | (total, carte visible, as compté pour 11) | 0,15 | 0,8 |

Code : [`finale_blackjack.py`](finale_blackjack.py), [`graphique_finale.py`](graphique_finale.py), [`atelier/joueur.py`](atelier/joueur.py). Données : [`resultats-finale/mesures.csv`](resultats-finale/mesures.csv). Modèles sauvegardés : `resultats-finale/modele-{A1,A2,B1,B2}.json`.

Reproduire : `python3.13 finale_blackjack.py resultats-finale && python3.13 graphique_finale.py resultats-finale`.

## Graphiques

![Taux de victoire](resultats-finale/taux-victoire.png)

![Gain net moyen par main](resultats-finale/gain-net-moyen.png)

## Résultats

Tous les modèles partent du même point à 0 main (table vide) : 37,4 % de victoires, −10,5 crédits par main.

| Modèle | À 100 000 mains : victoires | À 100 000 : gain/main | Moyenne des paliers ≥ 50 000 : victoires | Moyenne des paliers ≥ 50 000 : gain/main | Couples (état, action) appris |
|---|---:|---:|---:|---:|---:|
| A1 | 44,4 % | −1,8 | 42,7 % | −3,33 | 340 |
| A2 | 44,0 % | −1,9 | 44,3 % | −1,84 | 339 |
| B1 | 44,8 % | −1,2 | 44,9 % | −1,41 | 340 |
| B2 | 47,0 % | +0,7 | 45,3 % | −1,01 | 520 |

Le gain net est en crédits du moteur (mise de 50). Il ne dépend donc pas des récompenses internes.

## Comparaison des écarts

- Tous les modèles apprennent vite : à 2 000 mains, le gain par main est déjà passé de −10,5 à une plage de −7,6 à −1,6. Les courbes se stabilisent après environ 20 000 à 40 000 mains.
- À 100 000 mains, B2 est au-dessus (47,0 %, +0,7), mais seul le dernier palier lui est aussi favorable. B2 était à 45,2 % et −1,2 deux paliers plus tôt.
- Sur la moyenne des 26 derniers paliers (≥ 50 000), l'ordre est B2 > B1 > A2 > A1 sur le gain par main. A1 reste le plus bas et le plus instable (pics à −1,5 et à −4,6 selon les paliers).
- Les deux modèles à retour dégressif (B1, B2) sont devant A1 et A2 sur le gain moyen. B2 ajoute l'as utilisable, qui améliore encore le résultat moyen d'environ 0,4 crédit par main par rapport à B1.

## Choix : B2

**Je retiens B2.** Sur la moyenne des paliers ≥ 50 000 mains, B2 obtient 45,3 % de victoires et −1,01 crédit par main, contre 42,7 % et −3,33 pour A1 (la référence). C'est le meilleur gain net moyen par main, l'indicateur que j'utilise pour conclure : il tient compte à la fois des victoires, des nuls et des défaites, contrairement au taux de victoire seul. Au dernier palier, B2 est le seul modèle à gain positif (+0,7).

**Limite.** Chaque point repose sur 500 mains d'un seul entraînement par modèle. L'incertitude est grande : pour le gain par main, l'erreur-type d'un palier est d'environ 2 crédits (écart-type d'une main près de 47 pour une mise de 50 sur 500 mains), et pour le taux de victoire d'environ 2,2 points. Les écarts de 1 à 2 crédits entre B1, B2 et A2 ne sont donc pas démontrés, et le +0,7 du dernier palier peut être du bruit. Les listes de graines étant les mêmes à chaque palier, les points voisins ne sont pas indépendants. Seule la différence entre A1 et les modèles B, constante sur plusieurs dizaines de paliers, est assez nette pour appuyer la conclusion. Sans répétitions de l'entraînement, je ne peux pas séparer l'effet de γ, de l'exploration ou de l'as utilisable du hasard de la trajectoire d'apprentissage. B2 a aussi plus d'états à apprendre (520 couples contre 340), ce qui explique sans doute son bon résultat tardif mais aussi sa variabilité.
