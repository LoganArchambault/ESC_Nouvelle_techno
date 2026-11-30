"""Campagne finale ESC : protocole esc-a26-protocole-v2 (consignes v1.1, section 3).

Deux références (aléatoire, Fixed-17) et quatre configurations apprenantes :
  A1 : état simple, retour terminal entier (gamma 1), epsilon 0,15  -> référence du protocole
  A2 : A1 avec epsilon réduit                                      -> facteur : exploration
  B1 : A1 avec retour dégressif (gamma 0,8)                        -> facteur : répartition du retour
  B2 : B1 avec l'as utilisable dans l'état                         -> facteur : as utilisable

Pour chaque configuration : 5 répétitions neuves (table vide), 80 séances d'entraînement
(au plus 100 mains), puis un lot de 24 séances de mesure (au plus 300 mains) avec le modèle
figé : epsilon 0, apprentissage désactivé, paramètres complets comparés avant/après.
Références : 5 blocs de 24 séances de mesure, sans entraînement.

Utilisation (PowerShell, dans ce dossier) :
    py -3.13 campagne_esc.py resultats-final
"""
import argparse
import csv
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import platform
from random import Random
from statistics import mean, stdev
import sys
import time

from lancer import RACINE, Limits, LocalClient, executer, sauver
from atelier.joueur import Bilans

PROTOCOLE = 'esc-a26-protocole-v2'
VERSION = 'esc-final-v1'
BASE = 20261130
RECOMPENSES = {'win': 1, 'tie': 0, 'loss': -1}
LIMITES_ENTRAINEMENT = Limits(100, 120, 30, 60)
LIMITES_MESURE = Limits(300, 120, 30, 60)
REPETITIONS = 5
SEANCES_ENTRAINEMENT = 80
SEANCES_MESURE = 24

CONFIGURATIONS = {
    'A1': dict(epsilon=0.15, gamma=1.0, representation='simple',
               intention='Système initial : retour terminal entier à chaque visite, '
                         'exploration du protocole.'),
    'A2': dict(epsilon=0.05, gamma=1.0, representation='simple',
               intention="Ajustement A : réduire l'exploration pour exploiter plus tôt les "
                         'estimations, au risque de moins visiter certaines actions.'),
    'B1': dict(epsilon=0.15, gamma=0.8, representation='simple',
               intention='Système alternatif : retour dégressif, la dernière décision reçoit '
                         'le retour entier, chaque décision antérieure × 0,8.'),
    'B2': dict(epsilon=0.15, gamma=0.8, representation='as_utilisable',
               intention="Ajustement B : distinguer l'as compté pour 11 dans l'état."),
}
REFERENCES = ('aleatoire', 'fixed17')
CONTRASTES = (('B1', 'A1'), ('A2', 'A1'), ('B2', 'B1'))

# Décalages des quatre flux de graines (consignes, page 3).
DECALAGES = {('entrainement', 'moteur'): 0, ('entrainement', 'politique'): 10_000_000,
             ('mesure', 'moteur'): 20_000_000, ('mesure', 'politique'): 30_000_000}


def graine(phase, flux, repetition, seance, base=BASE):
    return base + DECALAGES[(phase, flux)] + 100_000 * repetition + seance


def empreinte(document):
    texte = json.dumps(document, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(texte.encode('utf-8')).hexdigest()


def seance(nom, phase, repetition, indice, politique, table, apprendre, parametres, limites,
           dossier_traces):
    """Une séance complète; une erreur devient un incident conservé, jamais une défaite."""
    gm = graine(phase, 'moteur', repetition, indice)
    gp = graine(phase, 'politique', repetition, indice)
    reglees, fins = [], []
    chemin = dossier_traces / f'{phase}-{indice:02d}.jsonl.gz'
    debut = time.perf_counter()
    incident = None
    with gzip.open(chemin, 'wt', encoding='utf-8') as fichier:
        def trace(evenement):
            if evenement['type'] == 'main_reglee':
                reglees.append(evenement)
            elif evenement['type'] == 'fin':
                fins.append(evenement)
            fichier.write(json.dumps(evenement, ensure_ascii=False) + '\n')
        trace({'type': 'conditions_seance', 'configuration': nom, 'phase': phase,
               'repetition': repetition, 'seance': indice, 'graine_moteur': gm,
               'graine_politique': gp, 'apprentissage': apprendre,
               'epsilon': parametres['epsilon'] if apprendre else 0,
               'gamma': parametres['gamma'], 'representation': parametres['representation'],
               'limites': asdict(limites)})
        fin = None
        try:
            _, fin = executer(LocalClient(limites, seed=gm), politique, Random(gp), table,
                              RECOMPENSES, apprendre, trace,
                              epsilon=parametres['epsilon'] if apprendre else 0,
                              representation=parametres['representation'],
                              gamma=parametres['gamma'])
        except Exception as erreur:  # conservé tel quel, sans relance de remplacement
            incident = f'{type(erreur).__name__}: {erreur}'
            trace({'type': 'incident', 'message': incident})
    comptes = {issue: sum(1 for m in reglees if m['resultat']['outcome'] == issue)
               for issue in ('win', 'tie', 'loss')}
    return {
        'configuration': nom, 'phase': phase, 'repetition': repetition, 'seance': indice,
        'graine_moteur': gm, 'graine_politique': gp,
        'victoires': comptes['win'], 'nulles': comptes['tie'], 'defaites': comptes['loss'],
        'H': len(reglees), 'gain_net': sum(m['resultat']['net_gain'] for m in reglees),
        'statut': fin['session_status'] if fin else None,
        'raison': fin['end_reason'] if fin else None,
        'reserve_finale': fin['bankroll'] if fin else None,
        'trajectoire_sans_reglement': len(fins[-1]['trajectoire_sans_reglement']) if fins else None,
        'incident': incident, 'duree_s': round(time.perf_counter() - debut, 3),
        'trace': chemin.relative_to(dossier_traces.parents[2]).as_posix(),
    }


def bilan_lot(seances):
    """Mesures communes (consignes, section 4) d'un lot de séances de mesure."""
    v = sum(s['victoires'] for s in seances)
    n = sum(s['nulles'] for s in seances)
    d = sum(s['defaites'] for s in seances)
    h = v + n + d
    gain = sum(s['gain_net'] for s in seances)
    raisons = [s['raison'] for s in seances]
    g = raisons.count('goal_reached')
    ruines = raisons.count('ruin')
    troncatures = raisons.count('hand_limit')
    a = g + ruines + troncatures
    incidents = len(seances) - a  # temps dépassé, expiration, erreur : signalés à part
    return {
        'seances': len(seances), 'H': h, 'victoires': v, 'nulles': n, 'defaites': d,
        'taux_victoire': v / h if h else None, 'taux_nul': n / h if h else None,
        'taux_defaite': d / h if h else None,
        'gain_net_total': gain, 'gain_moyen_par_main': gain / h if h else None,
        'objectifs': g, 'ruines': ruines, 'troncatures': troncatures, 'A': a,
        'reussite_G_sur_A': g / a if a else None,
        'proportion_troncatures': troncatures / a if a else None,
        'incidents': incidents,
        'incidents_detail': sorted({str(r) for r in raisons
                                    if r not in ('goal_reached', 'ruin', 'hand_limit')}),
        'bornes_reussite': [g / len(seances), (g + incidents) / len(seances)] if seances else None,
    }


MESURES = ('taux_victoire', 'gain_moyen_par_main', 'reussite_G_sur_A', 'proportion_troncatures')


def dispersion(valeurs):
    valeurs = [x for x in valeurs if x is not None]
    if not valeurs:
        return None
    return {'n': len(valeurs), 'valeurs': valeurs, 'moyenne': mean(valeurs),
            'ecart_type': stdev(valeurs) if len(valeurs) >= 2 else None,
            'min': min(valeurs), 'max': max(valeurs)}


def resume_joueur(lots):
    """Cinq résultats (un par répétition ou bloc), leur dispersion et le ratio global pondéré."""
    global_ = bilan_lot([s for lot in lots for s in lot['seances_detail']])
    return {'par_mesure': {m: dispersion([lot[m] for lot in lots]) for m in MESURES},
            'global_pondere': {m: global_[m] for m in MESURES}, 'global': global_}


def campagne(sortie, repetitions=REPETITIONS, seances_entrainement=SEANCES_ENTRAINEMENT,
             seances_mesure=SEANCES_MESURE, configurations=None, references=REFERENCES,
             afficher=print):
    configurations = configurations or list(CONFIGURATIONS)
    sortie.mkdir(parents=True, exist_ok=False)
    debut = time.perf_counter()
    metadata = {
        'version': VERSION, 'protocole': PROTOCOLE, 'graine_base': BASE,
        'python': sys.version, 'implementation': platform.python_implementation(),
        'date_debut_utc': datetime.now(timezone.utc).isoformat(),
        'recompenses': RECOMPENSES, 'limites_entrainement': asdict(LIMITES_ENTRAINEMENT),
        'limites_mesure': asdict(LIMITES_MESURE), 'repetitions': repetitions,
        'seances_entrainement': seances_entrainement, 'seances_mesure': seances_mesure,
        'configurations': {k: CONFIGURATIONS[k] for k in configurations},
        'references': list(references),
        'graines': {f'{phase}_{flux}': [[graine(phase, flux, r, i) for i in range(nb)]
                                        for r in range(repetitions)]
                    for phase, nb in (('entrainement', seances_entrainement),
                                      ('mesure', seances_mesure))
                    for flux in ('moteur', 'politique')},
        'sha256_sources': {str(p.relative_to(RACINE)): hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in sorted(RACINE.rglob('*.py'))},
    }
    sauver(sortie / 'metadata.json', metadata)
    toutes_seances, lots = [], {}

    for nom in [*references, *configurations]:
        reference = nom in references
        parametres = (dict(epsilon=0, gamma=1.0, representation='simple') if reference
                      else CONFIGURATIONS[nom])
        dossier = sortie / nom
        dossier.mkdir()
        sauver(dossier / 'configuration.json', dict(
            configuration=nom, type='reference' if reference else 'apprenante',
            **parametres, recompenses=RECOMPENSES, protocole=PROTOCOLE, graine_base=BASE))
        lots[nom] = []
        for r in range(repetitions):
            dossier_r = dossier / f'r{r}'
            traces = dossier_r / 'traces'
            traces.mkdir(parents=True)
            table = Bilans()
            if not reference:
                for i in range(seances_entrainement):
                    toutes_seances.append(seance(nom, 'entrainement', r, i, 'apprise', table,
                                                 True, parametres, LIMITES_ENTRAINEMENT, traces))
            # Gel : paramètres complets (N/S compris) avant et après le lot de mesure.
            avant = deepcopy(table.exporter())
            modele = dict(avant, recompenses=RECOMPENSES, **parametres)
            if not reference:
                sauver(dossier_r / 'modele-avant-mesure.json', modele)
            politique = nom if reference else 'apprise'
            mesures = [seance(nom, 'mesure', r, i, politique, table, False, parametres,
                              LIMITES_MESURE, traces) for i in range(seances_mesure)]
            apres = table.exporter()
            if not reference:
                sauver(dossier_r / 'modele-apres-mesure.json',
                       dict(apres, recompenses=RECOMPENSES, **parametres))
            toutes_seances.extend(mesures)
            lot = dict(configuration=nom, repetition=r, **bilan_lot(mesures),
                       modele_sha256_avant=empreinte(avant), modele_sha256_apres=empreinte(apres),
                       modele_identique=avant == apres,
                       couples_appris=len(avant['bilans']),
                       seances_detail=mesures)
            if not lot['modele_identique']:
                raise RuntimeError(f'{nom} r{r} : modèle modifié pendant la mesure.')
            lots[nom].append(lot)
            afficher(f"{nom} r{r} : H={lot['H']} victoires={lot['taux_victoire']:.3f} "
                     f"gain/main={lot['gain_moyen_par_main']:.2f} "
                     f"G/A={lot['objectifs']}/{lot['A']} incidents={lot['incidents']}")

    synthese = {nom: resume_joueur(l) for nom, l in lots.items()}
    contrastes = {}
    for x, y in CONTRASTES:
        if x in lots and y in lots:
            contrastes[f'{x}-{y}'] = {
                m: dispersion([None if a[m] is None or b[m] is None else a[m] - b[m]
                               for a, b in zip(lots[x], lots[y])]) for m in MESURES}
    duree = time.perf_counter() - debut
    sauver(sortie / 'synthese.json', dict(
        version=VERSION, protocole=PROTOCOLE, joueurs=synthese, contrastes=contrastes,
        note=('Contrastes calculés répétition par répétition (même r = mêmes listes de graines). '
              "Leur dispersion combine entraînement et bruit de mesure; elle n'isole pas une "
              "variance pure de l'apprentissage.")))
    champs = [k for k in toutes_seances[0]]
    with (sortie / 'seances.csv').open('w', newline='', encoding='utf-8') as f:
        ecrivain = csv.DictWriter(f, fieldnames=champs)
        ecrivain.writeheader()
        ecrivain.writerows(toutes_seances)
    champs_lot = ['configuration', 'repetition', 'seances', 'H', 'victoires', 'nulles',
                  'defaites', 'taux_victoire', 'taux_nul', 'taux_defaite', 'gain_net_total',
                  'gain_moyen_par_main', 'objectifs', 'ruines', 'troncatures', 'A',
                  'reussite_G_sur_A', 'proportion_troncatures', 'incidents', 'couples_appris',
                  'modele_identique', 'modele_sha256_avant', 'modele_sha256_apres']
    with (sortie / 'lots.csv').open('w', newline='', encoding='utf-8') as f:
        ecrivain = csv.DictWriter(f, fieldnames=champs_lot, extrasaction='ignore')
        ecrivain.writeheader()
        for l in lots.values():
            ecrivain.writerows(l)
    metadata.update(date_fin_utc=datetime.now(timezone.utc).isoformat(),
                    duree_s=round(duree, 1), seances_executees=len(toutes_seances))
    sauver(sortie / 'metadata.json', metadata)
    return synthese, contrastes


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('sortie', type=Path, help='Dossier de sortie inexistant.')
    args = parser.parse_args()
    if platform.python_implementation() != 'CPython' or sys.version_info[:2] != (3, 13):
        parser.error('Exécuter avec CPython 3.13 (py -3.13).')
    campagne(args.sortie if args.sortie.is_absolute() else RACINE / args.sortie,
             afficher=lambda texte: print(texte, flush=True))


if __name__ == '__main__':
    main()
