# ESC — Projet et preuves A1/A2/B1/B2

**Synthèse finale : [SYNTHESE.md](SYNTHESE.md)** (problème, méthode, changements détaillés avec liens vers le code, résultats, décision, impacts, contributions, usage de l'IA, sources).

## Les quatre configurations apprenantes (branche b1-b2)

Les consignes v1.1 demandent que le système B change **les valeurs des récompenses ou leur répartition dans la main**. L'as compté pour 11 y est une option facultative. Nous l'avons donc gardé, mais comme **ajustement de B** (B2) plutôt que comme système B. Ainsi, chaque comparaison ne change qu'un seul facteur :

| Configuration | État | Répartition du retour (`--gamma`) | Exploration (`--epsilon`) | Facteur isolé |
|---|---|---|---|---|
| A1 | `simple` : (total, carte visible) | 1 : retour terminal entier à chaque visite | 0,15 | Référence commune du protocole |
| A2 | `simple` | 1 | 0,05 (à confirmer en binôme) | A2 − A1 : exploration |
| B1 | `simple` | 0,8 : retour dégressif | 0,15 | B1 − A1 : répartition du retour |
| B2 | `as_utilisable` : (total, carte visible, as compté pour 11) | 0,8 | 0,15 | B2 − B1 : as utilisable |

Les récompenses restent victoire +1, nul 0, défaite −1 dans les quatre configurations. Ce sont des récompenses internes : la performance se compare avec les résultats du moteur, pas avec ces valeurs.

**Retour dégressif (B1, B2).** La dernière décision de la main reçoit le retour entier. Chaque décision plus ancienne reçoit le retour multiplié une fois de plus par gamma. Exemple avec la main `d9eb1702…` de [LECTURE-PREUVES.md](LECTURE-PREUVES.md), perdue (−1) :

| Décision | A (gamma 1) | B (gamma 0,8) |
|---|---:|---:|
| (12, 10) hit | −1 | −1 × 0,8² = −0,64 |
| (13, 10) hit | −1 | −1 × 0,8 = −0,8 |
| (18, 10) hold | −1 | −1 |

N augmente toujours de 1 par visite, S reçoit la part, et Q = S/N. Avec gamma = 1, l'attribution est identique à l'ancien calcul. Le code est dans `Bilans.attribuer` ([atelier/joueur.py](atelier/joueur.py)).

**Hypothèse.** La dernière décision pourrait être plus directement liée au résultat que les décisions précédentes. Le retour dégressif pourrait donc favoriser son apprentissage, mais atténue aussi le signal reçu par les décisions antérieures. L'expérience ne démontre pas à elle seule une causalité ni un apprentissage plus rapide.

Une table enregistre ses récompenses, sa représentation et son gamma. `lancer.py` refuse une table incompatible, même en mesure : il faut fournir les mêmes options qu'à l'entraînement. Les anciens noms `a1`/`b1` enregistrés dans une table sont lus comme `simple`/`as_utilisable`; les options de commande acceptent uniquement les nouveaux noms. Une ancienne table sans gamma est considérée comme gamma 1.

Essais courts (tables distinctes) :

```powershell
py -3.13 lancer.py --politique apprise --apprendre --gamma 0.8 --table preuves/table-B1.json --max-hands 30 --max-seconds 60 --idle-seconds 30 --retention-seconds 60
py -3.13 lancer.py --politique apprise --apprendre --gamma 0.8 --representation as_utilisable --table preuves/table-B2.json --max-hands 30 --max-seconds 60 --idle-seconds 30 --retention-seconds 60
```

Ces essais vérifient le fonctionnement, ils ne constituent pas la comparaison officielle.
Pour essayer A2, utiliser une table distincte et remplacer les options de B par `--epsilon 0.05` : la représentation et gamma restent à leurs valeurs par défaut (`simple` et 1).

## Campagne finale (protocole esc-a26-protocole-v2, 30 novembre 2026)

Pour relancer la campagne (environ 6 minutes lors de l'exécution enregistrée), choisir un **nouveau dossier inexistant** : `resultats-final` existe déjà et ne peut pas être utilisé comme sortie. Matplotlib est requis uniquement pour le graphique, dans l'interpréteur qui le génère.

```powershell
py -3.13 -X utf8 campagne_esc.py resultats-nouvel-essai
py -3.14 graphique_final.py resultats-nouvel-essai
py -3.13 -m unittest discover -s tests -v
```

`campagne_esc.py` définit les quatre configurations (`CONFIGURATIONS`), la base de graines 20261130 et les budgets. Les listes de graines sont communes aux joueurs d'une même répétition, mais leurs actions différentes ne garantissent pas les mêmes mains. Exécution enregistrée : CPython 3.13, 2 320 séances (1 600 d'entraînement et 720 de mesure), 361 s, aucun incident. Graphique enregistré sous CPython 3.14 avec Matplotlib.

| Fichier dans `resultats-final/` | Contenu |
|---|---|
| `metadata.json` | Versions, empreintes SHA-256 du code, budgets, bornes, listes complètes des graines, durée |
| `synthese.json` | Par joueur : 5 résultats, moyenne, écart-type (n − 1), min/max, ratio global pondéré; contrastes par répétition |
| `lots.csv` | Un lot de mesure par joueur et répétition : comptes, proportions, gain, G/A, troncatures, empreintes du modèle avant/après |
| `seances.csv` | Chaque séance : graines, résultats, fin, réserve finale, durée, chemin de la trace |
| `<configuration>/r<r>/modele-avant-mesure.json`, `modele-apres-mesure.json` | Paramètres complets (N/S) figés, identiques pour les 20 modèles appris; pas de modèle pour les références |
| `<joueur>/r<r>/traces/*.jsonl.gz` | Trace JSONL compressée de chaque séance |
| `comparaison-finale.png` | Graphique des six joueurs |

Résultats de mesure (moyenne ± écart-type sur 5 répétitions ou blocs; H = mains réglées) :

| Joueur | Taux de victoire | Gain net moyen par main (crédits) | Objectifs G / A (120 séances) |
|---|---:|---:|---:|
| Aléatoire | 31,9 % ± 0,4 | −16,25 ± 0,63 | 0 / 120 |
| Fixed-17 | 41,8 % ± 0,8 | −3,46 ± 0,71 | 5 / 120 |
| A1 | 42,0 % ± 0,7 | −4,42 ± 0,67 | 2 / 120 |
| A2 | 41,3 % ± 0,8 | −5,33 ± 0,70 | 1 / 120 |
| B1 | 42,3 % ± 0,7 | −3,84 ± 0,59 | 3 / 120 |
| B2 | 42,4 % ± 0,4 | −3,83 ± 0,24 | 2 / 120 |

Contrastes (répétition par répétition, gain net moyen par main) : B1 − A1 = +0,57 ± 0,80 (3 sur 5 positifs); A2 − A1 = −0,91 ± 1,19 (4 sur 5 négatifs); B2 − B1 = +0,01 ± 0,64. Interprétation et décision : voir l'entrée du 30 novembre du [journal](JOURNAL-A-INTEGRER.md).

**Limite connue du conducteur :** les incidents sont inscrits dans la trace et les données de séance, mais si un lot de mesure ne contient aucune main réglée, l'affichage des métriques absentes provoque une erreur avant l'écriture des CSV et de la synthèse. Les traces déjà produites restent disponibles. La campagne enregistrée ne présente aucun incident; ce cas doit être corrigé avant de compter sur le conducteur pour une campagne interrompue.

Les empreintes SHA-256 de `metadata.json` portent sur les octets locaux au moment de l'exécution et les chemins utilisent les séparateurs de la plateforme. L'exécution enregistrée a utilisé Windows : sur Linux, normaliser les chemins et tenir compte des fins de ligne CRLF avant de comparer ces empreintes.

## Cours 10 — jalon A1/A2 (9 novembre 2026)

Version déposée : esc-cours10-v1. Nom et groupe : **Logan Archambault Vallée — groupe 00002**.
Les ajouts et les exécutions de cette section ont été réalisés par l’assistant IA.

- Résultats : [CSV réel](resultats-cours10/mes-resultats.csv), [graphique](resultats-cours10/comparaison-A1-A2.png).
- Configurations, modèles et tables aux six points : `resultats-cours10/A1/` et `resultats-cours10/A2/`.
- Journal : entrée du 9 novembre dans [JOURNAL-A-INTEGRER.md](JOURNAL-A-INTEGRER.md).
- Traces complètes compressées : `trace.jsonl.gz` dans chaque dossier A1/A2; ouvrables avec le module Python `gzip`.

En PowerShell, dans ce dossier :

```powershell
py -3.13 -m unittest discover -s tests -v
py -3.13 experience_esc.py resultats-cours10-nouvel-essai
py -3.14 graphique_esc.py resultats-cours10-nouvel-essai
```

Si `py -3.13` ne détecte pas l'installation sur votre poste, utiliser le chemin vérifié de l'interpréteur Python 3.13.
L’entraînement et les 46 tests ont été exécutés sous CPython 3.13.15. Le graphique a été généré sous CPython 3.14 avec Matplotlib 3.11.1, car Matplotlib manque dans l’installation 3.13. Le moteur ne dépend pas de Matplotlib.
Chaque nouvelle campagne exige un dossier de sortie inexistant, afin de préserver les résultats précédents. La campagne commence avec deux tables vides et ne reprend pas les anciens modèles.
Le CSV de démonstration officiel n’a pas été fourni : vérifier les noms des colonnes avec `38-Graphique-ESC` si sa compatibilité exacte est demandée. Le script joint lit directement notre CSV.

Pour ce jalon historique : dépôt individuel avant le cours du **16 novembre 2026 à 14 h (100692)** ou du **19 novembre 2026 à 12 h (100444)**; aucun système B n'était inclus à ce stade. Le portfolio reste un travail personnel distinct.

---

# Atelier initial — Fixed-17 et politique apprise

Version : atelier08-v1. Auteur du code ajouté : assistant IA, à vérifier et à expliquer par les membres du binôme. Membres du projet : Logan Archambault Vallée et Samuel Cuerrier.

Ce dossier contient le matériel officiel v1.1 dans `materiel-officiel/`, l'implémentation de l'atelier et la campagne finale A1/A2/B1/B2 décrite ci-dessus. Les preuves de l'atelier et du cours 10 sont conservées comme historique.

## Démarrage sous Windows (PowerShell)

Extraire le ZIP, puis ouvrir PowerShell dans le dossier contenant `lancer.py`.

```powershell
py -3.13 -c "import sys, platform; print(platform.python_implementation()); print(sys.version); print(sys.executable)"
py -3.13 -m unittest discover -s tests -v
```

La version doit réellement être CPython 3.13. Le joueur, la campagne et les tests n'exigent aucun paquet externe, réseau ou jeton; les graphiques exigent Matplotlib. Si le lanceur manque, remplacer `py -3.13` par `& 'CHEMIN_VERIFIE_VERS_PYTHON_3.13.exe'`. Le programme ajoute lui-même le dossier `src` officiel au chemin d'importation.

Une main Fixed-17 :

```powershell
py -3.13 lancer.py --politique fixed17 --max-hands 1 --max-seconds 60 --idle-seconds 30 --retention-seconds 60
```

Nouvelle séance de cinq mains, distribuées explicitement dans la même séance :

```powershell
py -3.13 lancer.py --politique fixed17 --max-hands 5 --max-seconds 60 --idle-seconds 30 --retention-seconds 60
```

Première main avec choix aléatoires et apprentissage :

```powershell
py -3.13 lancer.py --politique aleatoire --apprendre --table preuves/table-atelier-nouvelle.json --max-hands 1 --max-seconds 60 --idle-seconds 30 --retention-seconds 60
```

Si cette main est un naturel, elle ne produit aucune décision : conserver sa trace et exécuter une nouvelle séance pour obtenir une main décisionnelle. Aucun objectif de victoire. Après vérification de la première mise à jour, courte collecte en gardant la même table :

```powershell
py -3.13 lancer.py --politique aleatoire --apprendre --table preuves/table-atelier-nouvelle.json --max-hands 5 --max-seconds 60 --idle-seconds 30 --retention-seconds 60
```

Puis jouer cinq mains en utilisant les informations récoltées, sans modifier la table :

```powershell
py -3.13 lancer.py --politique apprise --table preuves/table-atelier-nouvelle.json --max-hands 5 --max-seconds 60 --idle-seconds 30 --retention-seconds 60
```

La première commande choisit les actions au hasard et apprend des résultats; la seconde exploite les estimations de la même table, avec départage aléatoire des égalités. Utiliser un nom de table encore inexistant pour repartir de zéro : un fichier existant est repris et modifié pendant l'apprentissage. Une limite de temps peut interrompre une séance avant cinq mains.

Sous Linux/macOS : remplacer `py -3.13` par le chemin de CPython 3.13, généralement `python3.13`.

## Politique apprise

Entraîner à partir de la table existante (ou en créer une si elle n'existe pas) :

```powershell
py -3.13 lancer.py --politique apprise --apprendre --table preuves/table-atelier-nouvelle.json --max-hands 5 --max-seconds 60 --idle-seconds 30 --retention-seconds 60
```

Entraînement : à chaque décision, exploration uniforme parmi les actions légales avec epsilon = 0,15 par défaut (modifiable avec `--epsilon`); sinon, choix uniforme parmi les actions légales de Q maximal. Les lectures inconnues valent zéro sans ajouter d'entrée. Chaque visite acceptée reçoit sa part du retour au règlement : le retour entier par défaut (`--gamma 1`), ou un retour dégressif si gamma est inférieur à 1. La table est réutilisée pour les mains suivantes.

Mesurer avec la même table, sans apprentissage et avec epsilon = 0 :

```powershell
py -3.13 lancer.py --politique apprise --table preuves/table-atelier-nouvelle.json --max-hands 5 --max-seconds 60 --idle-seconds 30 --retention-seconds 60
```

La mesure exige un fichier de table existant et ne le modifie pas; les égalités restent départagées uniformément au hasard. Q est une récompense moyenne estimée, pas une probabilité de victoire. Utiliser les mêmes options de récompense, de représentation et de gamma que lors de la création de la table. Par exemple, pour mesurer le modèle B2 enregistré :

```powershell
py -3.13 lancer.py --politique apprise --table resultats-final/B2/r0/modele-avant-mesure.json --gamma 0.8 --representation as_utilisable --max-hands 5 --max-seconds 60 --idle-seconds 30 --retention-seconds 60
```

## Fichiers à comprendre

- `atelier/joueur.py` : état public, politiques Fixed-17, aléatoire et apprise, reconnaissance d'une action acceptée et table N/S/Q.
- `lancer.py` : cycle création → distribution → décisions → règlement, sauvegarde immédiate des traces, table persistante entre séances.
- `tests/test_atelier.py` : propres vérifications de la frontière, des bilans et du pilotage.
- `preuves/` : exécutions réelles réalisées par l'assistant; chaque nouvelle commande produit un autre sous-dossier.
- `LECTURE-PREUVES.md` : résultats et calcul manuel de la première mise à jour.
- `JOURNAL-A-INTEGRER.md` : proposition à relire et intégrer au journal existant, sans inventer une exécution par les membres.

## Récompenses utilisées et options

Par défaut : victoire +1, nul 0, défaite −1. Cela donne le même poids absolu à victoire et défaite. Les gains du moteur restent +50/0/−50 crédits. Options : `--victoire`, `--nul`, `--defaite` (entiers). Changer les récompenses exige une nouvelle table pour éviter de mélanger deux systèmes.

Pour chaque visite acceptée, au règlement : N augmente de 1, S augmente de sa part du retour terminal, Q devient S/N. Avec gamma 1, chaque visite reçoit le retour entier; avec gamma inférieur à 1, les parts sont dégressives vers le début de la main. Les répétitions comptent toutes. Une lecture inconnue retourne 0 sans insertion; ce n'est pas une moyenne observée. Un nul réglé augmente N pour chaque visite acceptée, sans augmenter S; un naturel sans décision n'ajoute aucune visite. Une main inachevée n'attribue aucun retour. Les identifiants des mains attribuées empêchent la double attribution dans les bilans.

## Lire une preuve

Chaque sous-dossier contient :

- `metadata.json` : commande argv réelle, interpréteur, quatre bornes, politique, récompenses, empreintes SHA-256 du code et bilans avant.
- `trace.jsonl` : une ligne JSON par commande, réponse publique, choix, règlement et fin. Les commandes sont écrites avant leur exécution.
- `bilans-apres.json` : table après le passage, même en cas d'erreur.

La trace `main_reglee` relie hand_id, trajectoire ordonnée, résultat, retour et occurrences avec bilans avant/après. `truncated/hand_limit` signifie que la borne est atteinte; le résultat de la dernière main reste distinct.

Les mains et événements affichés ne sont pas rejouables dans un nouveau processus LocalClient : les preuves doivent être conservées. Ce programme local s'arrête sur une erreur, conserve la commande et ne lance pas de mutation de remplacement. Il ne propose pas de reprise durable de séance ni de transport HTTPS.

## Limites à expliquer

L'état simple de A1, A2 et B1 `(total, carte visible)` regroupe les as utilisables et non utilisables; B2 les distingue. Les deux représentations utilisent les informations publiques du moteur; aucune carte cachée, graine ou donnée privée ne participe au choix. Les tests déterministes du cycle utilisent des graines locales de test, jamais des entrées de la politique. Les preuves d'atelier sont produites sans graine imposée.

Fixed-17 n'apprend pas. La collecte aléatoire avec `--apprendre` alimente une table mais ne choisit jamais selon Q; la politique apprise l'utilise pour ses décisions. La référence aléatoire de la campagne finale n'apprend pas. Aucun score minimal ni couverture exhaustive n'est revendiqué.

Les tests synthétiques vérifient 16/17, naturels, interruption, réattribution, inconnus et zéro; ils sont identifiés comme tels. Une partie aléatoire ne prouve pas à elle seule ces cas limites. Le test du hasard vérifie l'appel à `Random.choice` sur la liste légale, pas une fréquence exacte dans une petite collecte.

Validation réalisée ici sous CPython 3.13.16 sur Linux; exécution sur votre poste Windows encore à vérifier. L'option `--autoriser-version-hors-cible` sert uniquement au diagnostic et marque les traces non conformes à la cible de version.
