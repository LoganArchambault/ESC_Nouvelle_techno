# Synthèse ESC — Agent Blackjack qui apprend

**Cours :** Nouvelles technologies, 420-5D4-ST, A26, ESC (40 %)
**Binôme :** Logan Archambault Vallée et Samuel Cuerrier, groupe 00002
**Version finale examinée :** commit [`7d5e2f2`][c-final] (branche `b1-b2-recompense-degressive`), campagne `esc-final-v1`, protocole `esc-a26-protocole-v2`
**Date :** 30 novembre 2026

Les liens vers le code pointent vers le commit [`7d5e2f2`][c-final] : les numéros de ligne restent donc valides même si les fichiers changent par la suite. Les liens vers les résultats sont relatifs à ce dossier.

---

## 1. Le problème

Le moteur fourni ([`materiel-officiel/jeu-fourni`](materiel-officiel/jeu-fourni/README.md)) gère les cartes, les règles, les paiements et les fins de séance. Notre travail porte sur **l'agent** : il observe la main, choisit entre `hit` (tirer) et `hold` (rester), puis apprend à partir des résultats.

- **Une main** se termine par une victoire, un nul ou une défaite (+50, 0 ou −50 crédits).
- **Une séance** commence avec une réserve de 1 000, une mise fixe de 50 et un objectif de 2 000. Il y a ruine sous 50. Une séance peut aussi être tronquée par la borne de mains.
- **Observations permises :** seulement les informations publiques, c'est-à-dire le total du joueur, la carte visible du croupier et, pour B2, l'indicateur public « as compté pour 11 ». Aucune carte cachée, graine ou donnée interne n'entre dans les décisions.

**Question d'expérience :** dans les mêmes conditions, est-ce qu'une autre répartition de la récompense dans la main (B), moins d'exploration (A2) ou une information de plus sur l'as (B2) améliore les résultats mesurés de l'agent ?

---

## 2. La famille d'algorithmes : apprentissage par renforcement Monte-Carlo

**Pourquoi le renforcement ?** Personne ne fournit la « bonne action » pour chaque situation, contrairement à l'apprentissage supervisé. Le jeu donne seulement un résultat à la fin de la main. L'agent doit donc apprendre par essais et erreurs quelle action rapporte le plus dans chaque situation. C'est exactement le cadre du renforcement : un état, une action, puis une récompense qui arrive plus tard (Sutton et Barto, 2018, chapitre 5, qui utilise d'ailleurs le blackjack comme exemple).

**Pourquoi Monte-Carlo plutôt que Q-learning ?** Une main est courte, de une à quelques décisions, et se termine toujours. On peut donc attendre le vrai résultat et en faire la moyenne, sans estimer de valeur en cours de route. La méthode est simple à recalculer à la main, ce qui facilite la vérification.

### Comment l'agent fonctionne, avec le code

| Étape | Ce qui se passe | Code |
|---|---|---|
| 1. État | `(total, carte visible)` : as = 11, figures = 10. En B2, on ajoute l'indicateur d'as utilisable. | [`etat()`, joueur.py:9-19][etat] |
| 2. Décision | Avec une probabilité epsilon, une action légale au hasard (exploration). Sinon, l'action de plus grand Q (exploitation). Les égalités sont départagées au hasard. | [`choisir()`, joueur.py:40-45][choisir] |
| 3. Action acceptée | Une décision n'entre dans la trajectoire que si le moteur l'a vraiment appliquée : même main, révision +1. | [`action_acceptee()`, joueur.py:49][accepte] · [lancer.py:74-79][trajectoire] |
| 4. Apprentissage | Au règlement, pour chaque décision de la main : N + 1 et S + la part de récompense. Q = S / N. Chaque main n'est attribuée qu'une fois. | [`Bilans.attribuer()`, joueur.py:76-106][attribuer] |
| 5. Lecture | Un couple jamais visité vaut Q = 0, sans être ajouté à la table. | [`Bilans.consulter()`, joueur.py:72-74][consulter] |

**Récompenses internes** (identiques pour les quatre configurations) : victoire +1, nul 0, défaite −1. Elles donnent le même poids à gagner et à perdre, et elles sont proportionnelles au gain réel en mises. Ce ne sont pas des unités de performance : la performance se mesure avec les résultats du moteur (section 5).

---

## 3. Les changements apportés, en détail

### 3.1 Changement 1 : système B, le retour dégressif (gamma)

**Avant :** en A, chaque décision de la main reçoit **le même** retour terminal.
**Après :** en B, la dernière décision reçoit le retour entier. Chaque décision plus ancienne le reçoit multiplié une fois de plus par gamma = 0,8.

Code : [joueur.py:76-106][attribuer]. La ligne clé est [joueur.py:96][gamma-ligne] :

```python
parts[cle] += retour if gamma == 1 else retour * gamma ** (dernier - indice)
```

**Exemple réel** (main `d9eb1702…`, [LECTURE-PREUVES.md](LECTURE-PREUVES.md)) : (12, 10) hit → (13, 10) hit → (18, 10) hold, défaite.

| Décision | A (gamma 1) | B (gamma 0,8) | Calcul en B |
|---|---:|---:|---|
| (12, 10) hit | −1 | −0,64 | −1 × 0,8² |
| (13, 10) hit | −1 | −0,8 | −1 × 0,8¹ |
| (18, 10) hold | −1 | −1 | −1 × 0,8⁰ |

Mise à jour pour (13, 10) hit, à partir d'une table vide : N = 0 + 1 = 1, S = 0 + (−0,8) = −0,8, Q = −0,8 / 1 = −0,8.

- **Hypothèse :** la dernière décision pourrait être plus directement liée au résultat que les décisions précédentes.
- **Attente :** B pourrait mieux apprendre les décisions de fin de main; ce mécanisme n'est pas établi par la campagne.
- **Risque :** les décisions de début de main reçoivent un signal plus faible.
- **Attribution pour A :** avec gamma = 1, on ajoute exactement `retour` comme avant, en nombre entier. Le défaut d'exploration a toutefois changé de 0,25 à 0,15 pour le protocole final.
- **Tests :** [calcul de la main réelle][t-degressif] · [visite répétée : parts additionnées, N = 2][t-repetee] · [gamma hors de ]0, 1] refusé][t-gamma].

### 3.2 Changement 2 : l'as utilisable devient l'ajustement B2

Samuel avait ajouté l'as utilisable à l'état dans le commit [`c006d75`][c-samuel-b1] et l'avait appelé « B1 ». Or les consignes (section 1) demandent que **le système B change les valeurs des récompenses ou leur répartition**. L'as utilisable y est cité comme une option facultative. Nous l'avons donc gardé, mais comme **ajustement de B** :

- B2 = B1 + l'état `(total, carte visible, as compté pour 11)` : [joueur.py:9-19][etat]. Les noms `a1`/`b1` deviennent `simple`/`as_utilisable`.
- Une ancienne table au format `b1` reste lisible : [lancer.py:20][anciennes].
- **Justification :** avec un as compté pour 11, tirer ne peut pas faire dépasser 21 au prochain coup. « 16 avec as » et « 16 sans as » sont donc des situations différentes, que l'état simple confond.
- **Tests :** [l'état distingue les deux cas et la décision suit la table][t-as] · [la trajectoire et l'apprentissage utilisent le même état à 3 éléments][t-as-cycle].

### 3.3 Changement 3 : paramètres exposés et protégés dans `lancer.py`

- `--gamma`, `--epsilon` et `--representation` : [lancer.py:84-96][options]. Epsilon vaut maintenant **0,15** par défaut, la valeur du protocole (c'était 0,25 avant).
- Une table enregistre ses récompenses, sa représentation et son gamma. Le programme refuse de poursuivre une table avec d'autres valeurs : [lancer.py:127-136][protection]. Cela évite de mélanger deux systèmes dans une même moyenne.
- **Tests :** [représentations différentes refusées][t-rep] · [gamma différents refusés][t-gamma-table].

### 3.4 Changement 4 : la campagne finale `campagne_esc.py`

| Élément du protocole | Où dans le code |
|---|---|
| Les quatre configurations et leur intention | [campagne_esc.py:45-57][configs] |
| Budgets : 5 répétitions, 80 séances (≤ 100 mains), 24 séances (≤ 300 mains), bornes de 120/30/60 s | [campagne_esc.py:35-43][budgets] |
| Les quatre flux de graines (base 20261130) | [campagne_esc.py:62-67][graines] |
| Une séance, avec un incident conservé sans relance ni défaite inventée | [campagne_esc.py:75-120][seance] |
| Mesures communes : H, proportions, gain/H, G/A, troncatures, incidents, bornes | [campagne_esc.py:123-148][bilan] |
| Écart-type n − 1, absent si n < 2 | [campagne_esc.py:154-160][dispersion] |
| Table neuve à chaque répétition, puis gel avant/après la mesure, avec arrêt si la table change | [campagne_esc.py:210-234][gel] |
| Contrastes B1 − A1, A2 − A1 et B2 − B1, répétition par répétition | [campagne_esc.py:242-246][contrastes] |

**Tests :** [formules des graines][t-graines] · [aucun chevauchement entre les flux][t-chevauchement] · [dénominateurs, H = 0 et incidents][t-bilan] · [écart-type][t-ecart] · [mini-campagne complète, résultats recalculés depuis les traces][t-mini].

---

## 4. Plan expérimental

| Configuration | État | gamma | Epsilon (entraînement) | Facteur isolé |
|---|---|---:|---:|---|
| Aléatoire | — | — | — | référence sans apprentissage |
| Fixed-17 | — | — | — | référence : hit sous 17 |
| A1 | simple | 1 | 0,15 | système initial |
| A2 | simple | 1 | **0,05** | **A2 − A1 : exploration** |
| B1 | simple | **0,8** | 0,15 | **B1 − A1 : répartition du retour** |
| B2 | **as utilisable** | 0,8 | 0,15 | **B2 − B1 : information sur l'as** |

**Conditions communes :**
- Récompenses +1/0/−1.
- Chaque répétition repart d'une table vide : A2 ne poursuit pas A1, et B2 ne poursuit pas B1.
- En mesure : epsilon 0 et apprentissage désactivé.
- Pour une répétition donnée, tous les joueurs utilisent **les mêmes listes de graines de mesure**. Les références utilisent ces mêmes listes, avec un bloc par numéro de répétition. Des actions différentes peuvent cependant produire des mains différentes; ces graines ne garantissent pas des mains identiques.
- Les graines servent au conducteur de l'expérience, jamais aux décisions de l'agent.
- Les listes complètes des graines sont dans [`metadata.json`](resultats-final/metadata.json).

Volume réel : 20 modèles, 1 600 séances d'entraînement et 720 séances de mesure (références comprises), en 361 s sous CPython 3.13. Aucun incident, aucune expiration, aucune séance arrêtée par le temps.

---

## 5. Résultats

Source : [`synthese.json`](resultats-final/synthese.json), [`lots.csv`](resultats-final/lots.csv) (un lot de 24 séances par répétition), [`seances.csv`](resultats-final/seances.csv) et les traces `resultats-final/<joueur>/r<r>/traces/`. H = mains réglées. Les valeurs sont des moyennes sur 5 répétitions (ou 5 blocs), ± l'écart-type (n − 1).

| Joueur | Taux de victoire | Gain net moyen / main (crédits) | Min / max du gain | G / A (120 séances) | Troncatures |
|---|---:|---:|---:|---:|---:|
| Aléatoire | 31,9 % ± 0,4 | −16,25 ± 0,63 | −17,05 / −15,35 | 0 / 120 | 0 % |
| Fixed-17 | 41,8 % ± 0,8 | −3,46 ± 0,71 | −4,45 / −2,76 | 5 / 120 | 29 % |
| A1 | 42,0 % ± 0,7 | −4,42 ± 0,67 | −5,13 / −3,68 | 2 / 120 | 20 % |
| A2 | 41,3 % ± 0,8 | −5,33 ± 0,70 | −5,90 / −4,24 | 1 / 120 | 13 % |
| B1 | 42,3 % ± 0,7 | −3,84 ± 0,59 | −4,27 / −2,81 | 3 / 120 | 28 % |
| B2 | 42,4 % ± 0,4 | −3,83 ± 0,24 | −4,16 / −3,52 | 2 / 120 | 30 % |

Les ratios globaux pondérés par les volumes sont presque identiques aux moyennes des ratios (par exemple, A1 : −4,37 globalement contre −4,42 en moyenne). Ils sont tous dans `synthese.json`.

![Comparaison finale](resultats-final/comparaison-finale.png)

### Contrastes, répétition par répétition (gain net moyen par main)

| Contraste | r0 | r1 | r2 | r3 | r4 | Moyenne ± écart-type |
|---|---:|---:|---:|---:|---:|---:|
| B1 − A1 | −0,11 | +1,14 | −0,41 | +1,42 | +0,84 | **+0,57 ± 0,80** |
| A2 − A1 | −1,72 | +0,89 | −2,22 | −0,78 | −0,74 | **−0,91 ± 1,19** |
| B2 − B1 | +0,52 | +0,27 | +0,26 | −1,10 | +0,11 | **+0,01 ± 0,64** |

La dispersion combine la variation de l'entraînement et le bruit de la mesure. Elle n'isole pas une variance « pure » de l'apprentissage.

---

## 6. Interprétation et décision

1. **Les quatre agents entraînés font mieux que la référence aléatoire dans cette campagne.** Leur gain moyen par main est moins négatif (environ −4 à −5 contre −16 crédits); cette comparaison ne mesure pas à elle seule la progression pendant l'entraînement.
2. **B1 contre A1 (répartition du retour) :** +0,57 crédit par main en moyenne, positif dans 3 répétitions sur 5. La tendance va dans le sens attendu, mais l'écart-type (0,80) est plus grand que la moyenne. Avec 5 répétitions, ce n'est **pas** une amélioration démontrée.
3. **A2 contre A1 (moins d'exploration) :** −0,91 crédit par main, négatif dans 4 répétitions sur 5. Une exploration insuffisante est une explication possible, mais les résultats ne l'établissent pas. **A2 est abandonné à titre provisoire.**
4. **B2 contre B1 (as utilisable) :** l'écart moyen observé est de +0,01 et l'écart-type observé passe de 0,59 à 0,24. Cet échantillon de cinq répétitions ne démontre pas une meilleure stabilité ni que l'information supplémentaire compense les états à apprendre (environ 500 couples appris au lieu de 330).
5. **Aucun agent appris ne dépasse Fixed-17** en gain moyen (−3,46). 80 séances d'entraînement, soit 6 700 à 7 500 mains réglées par répétition, laissent beaucoup de couples rarement visités. Le classement ne permet de conclure ni à un optimum, ni à une convergence.

**Décision rapportée après la campagne :** retenir **B2**, en invoquant notamment la dispersion observée, et abandonner A2. Ces choix restent provisoires et à confirmer en binôme : cinq répétitions ne démontrent pas que B2 est meilleur ou plus stable que B1 ou A1. Les résultats défavorables sont conservés dans `resultats-final/`.

**Coût observé :** environ 6 minutes de calcul sur un poste du collège, et 106 Mo de traces compressées (2 370 fichiers).

### Limites

- Cinq répétitions restent peu nombreuses : un écart de moins d'un crédit par main n'est pas tranché.
- L'agent ne retient pas les cartes déjà sorties. Il ne peut donc pas profiter d'un paquet riche ou pauvre en figures.
- Avec une mise fixe et seulement hit/hold, le jeu est défavorable : un gain moyen négatif est attendu, quelle que soit la stratégie.
- G/A mesure la réussite **dans la borne** de 300 mains. Un objectif rarement atteint ne prouve pas qu'il est impossible au-delà.
- Les résultats préliminaires du cours 10 ([`resultats-cours10/`](resultats-cours10/), epsilon 0,25/0,10, une répétition) ne suivent pas le protocole final. Ils sont conservés comme historique.
- La campagne enregistrée ne présente aucun incident. Dans le conducteur actuel, un lot sans aucune main réglée fait échouer l'affichage des métriques absentes avant la production des CSV et de la synthèse; les traces déjà écrites restent disponibles.
- Les empreintes de sources portent sur les octets locaux et les chemins de la plateforme d'exécution. Pour les comparer depuis Linux aux fichiers de cette campagne Windows, il faut tenir compte des séparateurs de chemins et des fins de ligne CRLF.

---

## 7. Potentiel, impacts et enjeux

**Jeu pédagogique ou déploiement réel ?** Notre agent apprend dans un monde fermé : règles fixes, résultats en fin de main, aucune conséquence réelle. Un système réel qui apprend par renforcement (recommandation, tarification, conduite) agit dans un monde qui change, où chaque essai exploratoire a un coût réel. Dans notre campagne, A2 explore moins et obtient une performance moyenne inférieure à A1, sans que la cause soit établie. Explorer davantage peut aussi entraîner des choix moins favorables pendant l'entraînement. Dans un vrai service, ces choix touchent de vraies personnes.

**Fiabilité :** une seule séance varie énormément. Pour un même agent, le gain d'une séance de mesure va de −1 000 à +1 000 crédits (écart-type d'environ 440). Sans répétitions et sans écart-type, on aurait pu « prouver » n'importe quelle conclusion. Avant de déployer un modèle appris, il faut donc un protocole répété et figé, avec des graines contrôlées, comme celui de la section 4.

**Explicabilité :** notre table est entièrement lisible. On peut ouvrir [`modele-avant-mesure.json`](resultats-final/B2/r0/modele-avant-mesure.json) et lire N, S et Q pour chaque situation. Une décision est ainsi plus facile à expliquer qu'avec un réseau de neurones complexe. Le prix à payer : la table ne généralise pas entre des situations voisines.

**Enjeux sociaux et économiques : le jeu d'argent.** Un agent qui optimise un jeu de casino rappelle que ces jeux sont conçus pour être défavorables au joueur. Nos agents perdent tous en moyenne. Un outil qui promettrait de « battre le casino » à partir d'un agent semblable serait trompeur, et pourrait encourager le jeu problématique.

**Enjeux réglementaires et confidentialité :**
- Au Québec, la Loi 25 (L.Q. 2021, c. 25) encadre les décisions fondées exclusivement sur un traitement automatisé de renseignements personnels : la personne doit en être informée.
- Dans l'Union européenne, le Règlement (UE) 2024/1689 sur l'intelligence artificielle impose des exigences de documentation, de traçabilité et de supervision humaine aux systèmes à haut risque.

L'agent utilise des observations de jeu, et non des renseignements personnels pour choisir ses actions. Le dépôt et certaines métadonnées peuvent néanmoins contenir des noms ou des chemins locaux. Les traces, empreintes et modèles facilitent la traçabilité, sans établir à eux seuls une conformité réglementaire. Les jetons d'accès au service commun doivent rester hors du code et des traces.

**Dépendance :** l'agent dépend entièrement du contrat du moteur (`esc-api-v1`). Si les règles changeaient, la table apprise ne serait plus valide et il faudrait réentraîner. C'est pour ça que chaque table enregistre ses récompenses, son gamma et sa représentation.

---

## 8. Contributions

Le tableau ci-dessous s'appuie sur l'historique Git. La colonne « revue croisée » et la description personnelle des réalisations **doivent être complétées et confirmées par chaque membre** : un commit ne prouve pas à lui seul une contribution.

| Membre | Réalisations (historique Git) | Fichiers / configurations | Preuve de test ou de résultat | Revue croisée |
|---|---|---|---|---|
| Logan Archambault Vallée | Premier exercice ([`f5b652f`][c-f5b652f], 26 oct.); jalon A1/A2 du cours 10 ([`d57f01b`][c-d57f01b], 9 nov.); redéfinition B1/B2 et campagne finale ([`7d5e2f2`][c-final], 30 nov.) | `atelier/joueur.py` (`attribuer`, gamma), `lancer.py`, `campagne_esc.py`, `resultats-cours10/`, `resultats-final/` | 29 tests du joueur et de la campagne, 29 tests officiels; modèles appris identiques avant/après mesure (20/20) | À compléter : relecture de l'état à l'as utilisable de Samuel |
| Samuel Cuerrier | Données apprises de l'atelier ([`caa6498`][c-caa6498], [`8a8fa7e`][c-8a8fa7e], 2 nov.); état à l'as utilisable, devenu l'ajustement B2 ([`c006d75`][c-samuel-b1], 23 nov.) | `atelier/joueur.py` (`etat`, représentation), `lancer.py`, `preuves/table-b1-j2.json` | Tests de l'as utilisable; essai de 30 mains (`preuves/20261123T201335-bbe454d5/`) | À compléter : relecture du retour dégressif et de la campagne |

---

## 9. Usage de l'IA : trace et retour critique

| Outil | Usage | Parties concernées | Vérifications |
|---|---|---|---|
| Codex (OpenAI) | Implémentation de l'atelier 08, campagne A1/A2 du cours 10, journal et brouillon de portfolio | `atelier/joueur.py`, `lancer.py`, `experience_esc.py`, `graphique_esc.py`, `resultats-cours10/` | Tests, recomptage des traces, tables identiques pendant la mesure |
| Claude (Anthropic, Claude Code) | Analyse des consignes, redéfinition de B1/B2, retour dégressif, campagne finale, graphique, journal, README et cette synthèse | `Bilans.attribuer`, `lancer.py` (options), `campagne_esc.py`, `graphique_final.py`, `tests/test_campagne.py`, `resultats-final/` | Calcul de la main réelle refait par test, mini-campagne recalculée depuis les traces, gel vérifié sur 20 modèles appris |
| Copilot CLI (GPT-6.1 Terra) | Revue du code et mise à jour documentaire | `README.md`, `JOURNAL-A-INTEGRER.md`, `SYNTHESE.md` | Tests du projet et officiels, vérification des volumes et des modèles enregistrés; campagne complète non relancée |

**Retour critique :**
- L'IA a produit la majorité du code. Le risque principal est de remettre un travail qu'on ne sait pas expliquer. Chaque membre doit pouvoir refaire à la main une mise à jour (section 3.1) et suivre une décision dans `choisir()`.
- L'IA a repéré une erreur de conception : notre premier « B1 » ne respectait pas la définition du système B. Elle a aussi proposé, sans qu'on le demande, l'epsilon de A2 (0,05). Ce choix reste à confirmer en binôme, car le choix de l'ajustement nous appartient.
- Les outils d'IA ne remplacent pas la vérification. Ce sont les tests et les traces qui prouvent le comportement, pas les explications de l'assistant.

---

## 10. Sources

- Consignes ESC v1.1 et grille v1.1, 420-5D4-ST, A26 ([`materiel-officiel/consignes-grille/`](materiel-officiel/consignes-grille/)).
- Documentation du jeu fourni : [`REGLES.md`](materiel-officiel/jeu-fourni/docs/REGLES.md), [`INTERFACE.md`](materiel-officiel/jeu-fourni/docs/INTERFACE.md).
- Sutton, R. S. et Barto, A. G. (2018). *Reinforcement Learning: An Introduction* (2e éd.). MIT Press. Chapitre 2 (exploration epsilon-greedy) et chapitre 5 (méthodes Monte-Carlo, exemple du blackjack).
- Loi modernisant des dispositions législatives en matière de protection des renseignements personnels, L.Q. 2021, c. 25 (Québec).
- Règlement (UE) 2024/1689 du Parlement européen et du Conseil établissant des règles harmonisées concernant l'intelligence artificielle.

**Faits et interprétations :** les chiffres des sections 4 et 5 sont des faits mesurés et recalculables depuis `resultats-final/`. Les sections 6 et 7 sont nos interprétations.

[c-final]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/commit/7d5e2f2241194cb7beef97e87e5708d363d15e55
[c-samuel-b1]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/commit/c006d75fe1e0a72102f0546eefff117660b9502f
[c-d57f01b]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/commit/d57f01b1c63a1954156313d920e18bf2e1f26f16
[c-f5b652f]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/commit/f5b652fca86fbb19936d227a73e11a3e135876a2
[c-caa6498]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/commit/caa6498d1019e8e408f0410b3448b17b28664cc2
[c-8a8fa7e]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/commit/8a8fa7e717b3a3fbc48c619dc6785cdc93a9c12d
[etat]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/atelier/joueur.py#L9-L19
[choisir]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/atelier/joueur.py#L40-L45
[accepte]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/atelier/joueur.py#L49-L60
[trajectoire]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/lancer.py#L74-L79
[attribuer]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/atelier/joueur.py#L76-L106
[gamma-ligne]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/atelier/joueur.py#L96
[consulter]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/atelier/joueur.py#L72-L74
[anciennes]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/lancer.py#L20
[options]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/lancer.py#L84-L96
[protection]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/lancer.py#L127-L136
[configs]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/campagne_esc.py#L45-L57
[budgets]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/campagne_esc.py#L35-L43
[graines]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/campagne_esc.py#L62-L67
[seance]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/campagne_esc.py#L75-L120
[bilan]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/campagne_esc.py#L123-L148
[dispersion]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/campagne_esc.py#L154-L160
[gel]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/campagne_esc.py#L210-L234
[contrastes]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/campagne_esc.py#L242-L246
[t-degressif]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/tests/test_atelier.py#L139-L151
[t-repetee]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/tests/test_atelier.py#L153-L160
[t-gamma]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/tests/test_atelier.py#L162-L166
[t-as]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/tests/test_atelier.py#L34-L47
[t-as-cycle]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/tests/test_atelier.py#L175-L186
[t-rep]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/tests/test_atelier.py#L188-L206
[t-gamma-table]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/tests/test_atelier.py#L208-L221
[t-graines]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/tests/test_campagne.py#L13-L17
[t-chevauchement]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/tests/test_campagne.py#L19-L22
[t-bilan]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/tests/test_campagne.py#L26-L37
[t-ecart]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/tests/test_campagne.py#L39-L42
[t-mini]: https://github.com/LoganArchambault/ESC_Nouvelle_techno/blob/7d5e2f2241194cb7beef97e87e5708d363d15e55/ESC-Atelier/tests/test_campagne.py#L46-L81
