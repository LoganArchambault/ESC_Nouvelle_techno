# Proposition à intégrer au journal existant — 26 octobre 2026

Membres du projet : Logan Archambault Vallée et Samuel Cuerrier. Ce texte décrit le travail préparé et exécuté par l’assistant; les vérifications personnelles des membres restent à consigner après réalisation.

- Périmètre : état (total joueur fourni par le moteur, valeur de carte visible du croupier), as 11 et figures 10. Fixed-17 : hit sous 17, hold dès 17, seulement en décision légale. Aucun apprentissage pour cette référence.
- Récompenses proposées, à confirmer : victoire +1, nul 0, défaite −1, pour donner un poids absolu égal à gagner et perdre; gains en crédits distincts.
- Question provisoire : comment les moyennes de retours des actions hit et hold évoluent-elles, pour un même état, lorsque la collecte aléatoire apporte de nouvelles visites? La collecte actuelle ne permet pas une conclusion de performance.
- Version : atelier08-v1, empreintes du code dans metadata.json de chaque preuve. Commandes, bornes et traces : voir LECTURE-PREUVES.md et preuves/.
- Résultat obtenu par l’assistant : Fixed-17, une main puis cinq dans une même séance; première mise à jour réelle de la main d9eb1702a47e48e6af585aeed9c8b141, retour -1, 3 visites. Les bilans avant/après sont recalculables dans preuves/20261026T182202-3bc4cf7e/trace.jsonl. Courte collecte suivante avec la même table conservée. Fins par hand_limit, pas des défaites de séance. 11 tests du joueur et 29 tests officiels réussis sous CPython 3.13.16.
- Blocage/limite : projet et journal existants du binôme non fournis; intégration non réalisée. Exécution Windows et compréhension par chaque membre non encore attestées. Les récompenses et conclusions restent à décider par le binôme.
- Prochaine vérification : reproduire les commandes sur notre poste, vérifier les changements, expliquer une décision et une transition chacun, recalculer un couple de la première main à la main, puis consigner ce qui a réellement été vérifié. Sélection par Q, exploration epsilon et gel réservés à la prochaine rencontre.


## 9 novembre 2026 — Observer A1, ajuster A2

**Auteur et usage de l’IA :** implémentation, exécution et vérification effectuées par l’assistant Codex à partir du joueur existant. Cette entrée est une proposition factuelle à relire; elle n’atteste pas une vérification personnelle de la personne étudiante. Dépôt individuel : Logan Archambault Vallée, groupe 00002. Coéquipier du projet : Samuel Cuerrier. Question personnelle à relire.

**Intention et modification décidées avant l’essai :** conserver A1 à epsilon 0,25; réduire uniquement epsilon à 0,10 pour A2. Effet attendu : exploiter plus souvent les estimations apprises, avec le risque de moins explorer des actions utiles. Récompenses inchangées : victoire +1, nul 0, défaite −1. L’attribution terminale demeure appliquée à chaque visite de la trajectoire (branche A).

**Conditions :** esc-cours10-v1; CPython 3.13.15. Le [fichier de métadonnées](resultats-cours10/metadata.json) conserve les empreintes SHA-256 du code utilisé. Deux tables vides indépendantes, conservées entre les mains et séances d’un même entraînement. 10 000 mains réglées par configuration; évaluations à 0, 2 000, 4 000, 6 000, 8 000 et 10 000; 500 autres mains à chaque mesure, epsilon 0 et apprentissage désactivé, sur copie de table. Égalités entre Q départagées au hasard. L’export complet de la copie et de la table d’entraînement est comparé avant/après chaque mesure : douze vérifications réussies.

Même moteur officiel esc-blackjack-a26-v1 et mêmes bornes : au plus 100 mains par séance, 60 secondes, inactivité 30 secondes, rétention 60 secondes; dernière séance plafonnée au nombre restant. Nouvelle séance après chaque fin, y compris ruine ou objectif atteint. Les graines ne sont jamais des entrées de la politique : pour le bloc se terminant au point p, graine moteur = 20261109 + p × 100 + indice de séance (début à zéro); en mesure = 30261109 + p × 100 + indice; graine des choix = graine moteur + 1 000 000. Même règle pour A1/A2; les trajectoires peuvent diverger et ne constituent pas des mains appariées. Toutes les graines effectivement utilisées sont dans les traces. Aucune trajectoire interrompue sans règlement n’a été relevée; aucune interruption n’est convertie en défaite.

**Preuves :** [CSV réel](resultats-cours10/mes-resultats.csv), [graphique](resultats-cours10/comparaison-A1-A2.png), configurations [A1](resultats-cours10/A1/configuration.json) et [A2](resultats-cours10/A2/configuration.json), modèles finaux [A1](resultats-cours10/A1/modele-final.json) et [A2](resultats-cours10/A2/modele-final.json). Les dossiers A1/A2 conservent les tables aux six points et les traces JSONL compressées. Un recomptage des traces confirme par configuration 10 000 règlements d’entraînement et 3 000 règlements de mesure. Les 17 tests du joueur/pilotage et 29 tests officiels réussissent.

**Constat et décision :** A1 obtient successivement 31,6; 40,6; 45,6; 42,8; 41,0; 42,8 %; A2 obtient 31,6; 38,8; 40,2; 42,8; 41,0; 41,2 %. Au point final : A1 = 214/500, A2 = 206/500, écart A2 − A1 = −1,6 point de pourcentage. Les courbes ne sont pas monotones; A2 rejoint A1 aux points 6 000 et 8 000 puis finit en dessous. Décision provisoire : conserver A1 comme référence et retester A2 avec plusieurs graines; cet essai ne justifie pas de remplacer A1 ni d’affirmer qu’A2 est systématiquement inférieur. Les résultats défavorables sont conservés. Les courbes montrent des évaluations successives, pas un cumul des victoires d’entraînement.

**État du jalon :** A1/A2, CSV et graphique terminés. Restent la relecture personnelle du code et des preuves et la vérification du format avec le CSV officiel non disponible ici. Question proposée pour la rétroaction : notre protocole de graines et nos bornes permettent-ils une comparaison adéquate avant les répétitions finales? Prochaine vérification : expliquer une décision du joueur, recalculer une ligne de taux et réaliser des répétitions indépendantes. Le système B et la campagne finale restent à réaliser ultérieurement.

## 23 novembre 2026 — Faire fonctionner B1

**Travail effectué par l’assistant IA, à relire personnellement.** B1 distingue désormais les mains ayant le même total et la même carte visible du croupier selon qu’un as compte pour 11, tant pour choisir une action que pour apprendre.

**Essai local :** CPython 3.13.5, politique apprise avec exploration epsilon 0,25, table B1 initialement vide, récompenses +1/0/−1; 30 mains réglées dans une séance. [Trace complète](preuves/20261123T201335-bbe454d5/trace.jsonl), [conditions](preuves/20261123T201335-bbe454d5/metadata.json) et [table obtenue](preuves/table-b1-j2.json).

**Extrait réel :** main `1f0708cd99c342b28b40656396f4e0fe`, joueur as et 2 (total 13, as utilisable), croupier 3. B1 enregistre `(13, 3, true)` et choisit `hold`; après la victoire, le bilan de cette action passe de `N=0, S=0, Q=0` à `N=1, S=1, Q=1`. A1 aurait représenté cette situation par `(13, 3)` seulement. Le choix de cette main ne démontre pas à lui seul que B1 aurait choisi autrement : la table était vide et les égalités sont départagées au hasard.

**Limite :** cet essai vérifie l’utilisation de la nouvelle information, pas une amélioration des performances. Une comparaison officielle A1/B1 reste à faire selon le protocole ESC; B2 reste à réaliser.


## 30 novembre 2026 — Redéfinir B1 et B2 selon les consignes

**Auteur et usage de l'IA :** modification et tests réalisés par l'assistant IA (Claude), à relire et à expliquer par chaque membre.

**Intention :** les consignes v1.1 (section 1) exigent que le système B change les valeurs des récompenses ou leur répartition dans la main. L'essai du 23 novembre changeait l'état (as utilisable), une option facultative : B1 − A1 ne comparait donc pas deux systèmes de récompenses.

**Changement :** B1 garde l'état et les récompenses de A1 (+1/0/−1) mais répartit le retour de façon dégressive (gamma 0,8) : la dernière décision reçoit le retour entier, chaque décision antérieure reçoit une fois de plus × 0,8. L'as utilisable est conservé comme ajustement B2 (B2 = B1 + as utilisable). Facteurs isolés : B1 − A1 = répartition, A2 − A1 = exploration, B2 − B1 = as utilisable. Epsilon d'entraînement par défaut ramené à 0,15, valeur du protocole.

**Vérification :** main réelle `d9eb1702…` recalculée par test : −0,64 / −0,8 / −1 avec gamma 0,8, et −1 / −1 / −1 avec gamma 1. Test d'une visite répétée (parts additionnées, N = 2), refus d'un gamma hors de ]0, 1] et refus de mélanger des tables de gamma ou de représentation différents. 24 tests du joueur et 29 tests officiels réussis sous CPython 3.13.

**Décision et suite :** conserver cette définition de B1/B2. À faire : choisir l'epsilon de A2, puis exécuter la campagne complète selon le protocole esc-a26-protocole-v2 pour les quatre configurations et les deux références. Les résultats A1/A2 du cours 10 (epsilon 0,25/0,10, une seule répétition) restent conservés comme essai préliminaire.

## 30 novembre 2026 — Campagne finale A1/A2/B1/B2 et références

**Auteur et usage de l'IA :** script `campagne_esc.py`, tests `tests/test_campagne.py`, exécution et graphique réalisés par l'assistant IA (Claude), à relire et à expliquer par chaque membre. A2 utilise epsilon 0,05, valeur proposée par l'assistant (réduction depuis 0,15, dans la direction décidée au cours 10) : à confirmer en binôme.

**Intention :** répondre à trois questions, chacune avec un seul facteur changé. B1 − A1 : un retour dégressif (gamma 0,8) apprend-il mieux qu'un retour terminal entier? A2 − A1 : explorer moins (0,05 au lieu de 0,15) aide-t-il? B2 − B1 : distinguer l'as compté pour 11 aide-t-il?

**Conditions :** protocole esc-a26-protocole-v2, base de graines 20261130, CPython 3.13. Par configuration : 5 répétitions neuves de 80 séances d'entraînement (au plus 100 mains, 120 s, inactivité 30 s, rétention 60 s), puis 24 séances de mesure (au plus 300 mains, epsilon 0, sans apprentissage). Références : 5 blocs de 24 séances. Mêmes listes de graines de mesure pour tous les joueurs d'une même répétition. Les paramètres complets (N/S) sont sauvegardés avant et après chaque lot : identiques pour les 20 modèles. 2 320 séances, 361 s, aucun incident, aucune séance arrêtée par le temps. [Synthèse](resultats-final/synthese.json), [lots](resultats-final/lots.csv), [séances](resultats-final/seances.csv), [graphique](resultats-final/comparaison-finale.png).

**Résultats (gain net moyen par main, moyenne ± écart-type) :** aléatoire −16,25 ± 0,63; Fixed-17 −3,46 ± 0,71; A1 −4,42 ± 0,67; A2 −5,33 ± 0,70; B1 −3,84 ± 0,59; B2 −3,83 ± 0,24. Taux de victoire entre 41,3 % (A2) et 42,4 % (B2), 31,9 % pour l'aléatoire. Objectifs atteints : 0 à 5 sur 120 séances selon le joueur. Contrastes : B1 − A1 = +0,57 ± 0,80 crédit/main (positif dans 3 répétitions sur 5); A2 − A1 = −0,91 ± 1,19 (négatif dans 4 sur 5); B2 − B1 = +0,01 ± 0,64, avec un écart-type de B2 nettement plus faible (0,24 contre 0,59).

**Interprétation :** les quatre configurations entraînées obtiennent un meilleur gain moyen que l'aléatoire dans cette campagne. Le retour dégressif donne une tendance favorable, mais l'écart est plus petit que sa dispersion : avec 5 répétitions, il ne prouve pas une amélioration. A2 est moins performant que A1 dans 4 répétitions sur 5; une exploration insuffisante est une explication possible, non démontrée. B2 et B1 ont des moyennes presque identiques; l'écart-type observé de B2 est plus faible, sans démontrer une stabilité supérieure. Aucun agent appris ne dépasse Fixed-17 en gain moyen. Les récompenses internes (+1/0/−1, parts dégressives) ne sont pas une unité de performance; la comparaison utilise les résultats du moteur.

**Décision rapportée après l'essai :** abandonner A2 et retenir B2, notamment pour la dispersion observée. Ces choix restent provisoires et à confirmer en binôme : ils ne démontrent pas un avantage ou une stabilité supérieure de B2 à A1 ou B1. Coût observé : environ 6 minutes de calcul et 106 Mo de traces compressées.

**Limites :** 5 répétitions restent modestes; la dispersion combine entraînement et bruit de mesure. Les mêmes graines n'impliquent pas les mêmes mains si les actions diffèrent. L'état ne contient pas les cartes déjà sorties. Un objectif rarement atteint (G/A de 0 à 4 %) ne prouve pas qu'il est impossible au-delà de la borne de mains.
