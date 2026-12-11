"""Finale Blackjack (cours 15) : compare A1, A2, B1 et B2 sur 100 000 mains d'entraînement.

Mesure au palier 0, puis tous les 2 000 mains jusqu'à 100 000 : 500 mains de test avec le
modèle figé (epsilon 0, N, S et Q inchangés). Les séances de mesure utilisent les graines
moteur 40 261 116 + i (i repart à 0 à chaque palier et pour chaque modèle). L'entraînement
utilise 30 261 116 + j (j repart à 0 au début de chaque modèle et se poursuit entre les
paliers). Les graines de la politique suivent la même règle avec un décalage de 100 000 000. Une séance qui se termine avant 500 mains (ruine ou objectif)
est suivie d'une nouvelle séance, jusqu'à 500 mains réglées.

Utilisation : python3.13 finale_blackjack.py resultats-finale
"""
import argparse
import csv
from copy import deepcopy
from itertools import count
from multiprocessing import Pool
from pathlib import Path
from random import Random

from lancer import RACINE, Limits, LocalClient, executer, sauver
from atelier.joueur import Bilans

GRAINE_MESURE = 40_261_116
DECALAGE_POLITIQUE_MESURE = 100_000_000
GRAINE_ENTRAINEMENT = 30_261_116
DECALAGE_POLITIQUE_ENTRAINEMENT = 100_000_000
MAINS_ENTRAINEMENT = 100_000
PAS = 2_000
MAINS_MESURE = 500
MAINS_PAR_SEANCE_ENTRAINEMENT = 100
RECOMPENSES = {'win': 1, 'tie': 0, 'loss': -1}

CONFIGURATIONS = {
    'A1': dict(epsilon=0.15, gamma=1.0, representation='simple'),
    'A2': dict(epsilon=0.05, gamma=1.0, representation='simple'),
    'B1': dict(epsilon=0.15, gamma=0.8, representation='simple'),
    'B2': dict(epsilon=0.15, gamma=0.8, representation='as_utilisable'),
}


def limites(mains):
    return Limits(mains, 600, 120, 60)


def aucune_trace(_evenement):
    pass


def entrainer(table, parametres, mains, graines, graines_politique, utilisees):
    """Joue des séances d'entraînement jusqu'à `mains` mains réglées exactement."""
    restantes = mains
    while restantes > 0:
        borne = min(MAINS_PAR_SEANCE_ENTRAINEMENT, restantes)
        graine = next(graines)
        graine_politique = next(graines_politique)
        utilisees.append(dict(moteur=graine, politique=graine_politique))
        resumes, _ = executer(
            LocalClient(limites(borne), seed=graine), 'apprise',
            Random(graine_politique), table, RECOMPENSES, True,
            aucune_trace, epsilon=parametres['epsilon'],
            representation=parametres['representation'], gamma=parametres['gamma'])
        restantes -= len(resumes)


def mesurer(modele_appris, parametres, utilisees):
    """500 mains de test sur une copie figée; les séances finies en ruine sont remplacées."""
    table = deepcopy(modele_appris)
    avant = table.exporter()
    victoires = nulles = defaites = gain = seances = ruines = 0
    mains = 0
    graines = count(GRAINE_MESURE)
    graines_politique = count(GRAINE_MESURE + DECALAGE_POLITIQUE_MESURE)
    while mains < MAINS_MESURE:
        graine = next(graines)
        graine_politique = next(graines_politique)
        utilisees.append(dict(moteur=graine, politique=graine_politique))
        resumes, fin = executer(
            LocalClient(limites(MAINS_MESURE - mains), seed=graine), 'apprise',
            Random(graine_politique), table, RECOMPENSES, False,
            aucune_trace, epsilon=0, representation=parametres['representation'],
            gamma=parametres['gamma'])
        seances += 1
        ruines += fin['end_reason'] == 'ruin'
        for r in resumes:
            issue = r['resultat']['outcome']
            victoires += issue == 'win'
            nulles += issue == 'tie'
            defaites += issue == 'loss'
            gain += r['resultat']['net_gain']
        mains += len(resumes)
    if table.exporter() != avant or modele_appris.exporter() != avant:
        raise RuntimeError('Le modèle a changé pendant la mesure.')
    return dict(mains_test=mains, victoires=victoires, nulles=nulles, defaites=defaites,
                taux_victoire=victoires / mains, gain_net_total=gain,
                gain_moyen_par_main=gain / mains, seances_test=seances, ruines=ruines)


def modele(nom, sortie):
    parametres = CONFIGURATIONS[nom]
    table = Bilans()
    graines = count(GRAINE_ENTRAINEMENT)
    graines_politique = count(GRAINE_ENTRAINEMENT + DECALAGE_POLITIQUE_ENTRAINEMENT)
    lignes = []
    graines_utilisees = []
    for palier in range(0, MAINS_ENTRAINEMENT + 1, PAS):
        entrainement, mesure = [], []
        if palier:
            entrainer(table, parametres, PAS, graines, graines_politique, entrainement)
        ligne = dict(modele=nom, mains_entrainement=palier, **mesurer(table, parametres, mesure),
                     couples_appris=len(table.table))
        graines_utilisees.append(dict(mains_entrainement=palier, entrainement=entrainement,
                                      mesure=mesure))
        lignes.append(ligne)
        print(f"{nom} {palier:>7} : victoires {ligne['taux_victoire']:.3f} "
              f"gain/main {ligne['gain_moyen_par_main']:+.2f}", flush=True)
    sauver(sortie / f'graines-{nom}.json', graines_utilisees)
    sauver(sortie / f'modele-{nom}.json',
           dict(table.exporter(), recompenses=RECOMPENSES, **parametres))
    return lignes


def lancer(nom_sortie):
    sortie = nom_sortie if nom_sortie.is_absolute() else RACINE / nom_sortie
    sortie.mkdir(parents=True, exist_ok=True)
    sauver(sortie / 'protocole.json', dict(
        graine_mesure=GRAINE_MESURE, decalage_politique_mesure=DECALAGE_POLITIQUE_MESURE,
        graine_entrainement=GRAINE_ENTRAINEMENT,
        decalage_politique_entrainement=DECALAGE_POLITIQUE_ENTRAINEMENT,
        mains_entrainement=MAINS_ENTRAINEMENT, pas=PAS, mains_test=MAINS_MESURE,
        mains_par_seance_entrainement=MAINS_PAR_SEANCE_ENTRAINEMENT,
        recompenses=RECOMPENSES, configurations=CONFIGURATIONS))
    with Pool(len(CONFIGURATIONS)) as pool:
        resultats = pool.starmap(modele, [(n, sortie) for n in CONFIGURATIONS])
    lignes = [ligne for groupe in resultats for ligne in groupe]
    with (sortie / 'mesures.csv').open('w', newline='', encoding='utf-8') as f:
        ecrivain = csv.DictWriter(f, fieldnames=list(lignes[0]))
        ecrivain.writeheader()
        ecrivain.writerows(lignes)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('sortie', type=Path)
    lancer(parser.parse_args().sortie)
