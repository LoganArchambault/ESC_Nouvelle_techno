# Journal de bord — Finale Blackjack (cours 15)

**Auteur : Samuel Cuerrier**

Comparaison de A1, A2, B1 et B2 : 100 000 mains d'entraînement par modèle, table vide au départ.

## Protocole appliqué

- Mesure au palier 0, puis tous les 2 000 mains jusqu'à 100 000 (51 paliers).
- À chaque palier : 500 mains de test sur une copie du modèle (`deepcopy`), exploration à 0, apprentissage désactivé, N, S et Q figés. L'entraînement se poursuit ensuite avec la table d'origine. Le programme vérifie que la table est identique avant et après la mesure.
- Mesure (moteur) : `graines_mesure = count(40_261_116)`, recréé au début de chaque palier (y compris à 0) et pour chaque modèle. Chaque nouvelle séance, même après une ruine, prend `next(graines_mesure)`; on cumule les mains réglées jusqu'à 500.
- Entraînement (moteur) : `graines_entrainement = count(30_261_116)`, créé au début de chaque modèle et conservé entre les paliers. Séances d'au plus 100 mains; une séance finie plus tôt est remplacée par la suivante jusqu'à 2 000 mains réglées par palier.
- Politique : flux aléatoire séparé de celui du moteur (`Random(graine_politique)`), avec la même règle : `count(140_261_116)` recréé à chaque palier en mesure, `count(130_261_116)` conservé entre les paliers en entraînement. Les graines réellement utilisées sont enregistrées dans `resultats-finale/graines-{A1,A2,B1,B2}.json`.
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
| A1 | 44,8 % | −1,3 | 44,6 % | −1,55 | 340 |
| A2 | 44,0 % | −2,3 | 43,9 % | −2,33 | 340 |
| B1 | 44,0 % | −1,9 | 43,6 % | −2,15 | 340 |
| B2 | 46,0 % | −0,5 | 45,6 % | −0,77 | 520 |

Le gain net est en crédits du moteur (mise de 50). Il ne dépend donc pas des récompenses internes. Aucun modèle n'a un gain positif : le joueur reste perdant face à la maison.

## Comparaison des écarts

- Tous les modèles apprennent vite : à 2 000 mains, le gain par main passe de −10,5 à une plage de −4,8 (B1) à −0,5 (A1). Les courbes se stabilisent après environ 20 000 à 40 000 mains.
- Au palier 100 000, l'ordre sur le gain par main est B2 (−0,5) > A1 (−1,3) > B1 (−1,9) > A2 (−2,3).
- Sur les 26 paliers ≥ 50 000, B2 reste dans la plage −1,7 à −0,3, au-dessus de A1 (−2,2 à −1,3), A2 (−3,9 à −1,7) et B1 (−2,5 à −1,9) pour la grande majorité des paliers.
- Le retour dégressif seul (B1 contre A1) ne donne pas d'avantage ici : B1 est sous A1. L'exploration réduite (A2) n'aide pas non plus. Seul B2, qui ajoute l'as utilisable à B1, se démarque : environ +1,4 crédit par main par rapport à B1 sur la moyenne des paliers ≥ 50 000.

## Choix : B2

**Je retiens B2.** Au palier 100 000 mains, B2 obtient 46,0 % de victoires et −0,5 crédit par main, contre 44,8 % et −1,3 pour A1 (la référence), 44,0 % et −1,9 pour B1 et 44,0 % et −2,3 pour A2. Sur la moyenne des paliers ≥ 50 000, B2 est aussi premier (45,6 % et −0,77, contre 44,6 % et −1,55 pour A1). Mon indicateur est le gain net moyen par main : il tient compte des victoires, des nuls et des défaites, contrairement au taux de victoire seul.

**Limite.** Chaque point repose sur 500 mains d'un seul entraînement par modèle. L'erreur-type d'un palier est d'environ 2 crédits par main (écart-type d'une main près de 47 pour une mise de 50) et d'environ 2,2 points pour le taux de victoire. Les écarts de 1 à 2 crédits entre modèles ne sont donc pas démontrés à un palier donné. Les listes de graines de mesure étant identiques à chaque palier, les points voisins ne sont pas indépendants. Seule la régularité de B2 en tête sur de nombreux paliers appuie le choix. Sans répétitions de l'entraînement, je ne peux pas séparer l'effet de l'as utilisable de la trajectoire d'apprentissage. B2 a aussi plus d'états à apprendre (520 couples contre 340), ce qui explique sans doute en partie son avantage tardif.
