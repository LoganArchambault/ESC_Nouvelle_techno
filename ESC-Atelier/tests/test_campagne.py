"""Vérifications du conducteur de campagne finale (petit budget, vrai moteur local)."""
import csv
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from campagne_esc import bilan_lot, campagne, dispersion, graine


class GrainesTests(TestCase):
    def test_formules_du_protocole_v2(self):
        self.assertEqual(graine('entrainement', 'moteur', 2, 7, base=1000), 1000 + 200_000 + 7)
        self.assertEqual(graine('entrainement', 'politique', 0, 0, base=0), 10_000_000)
        self.assertEqual(graine('mesure', 'moteur', 4, 23, base=0), 20_000_000 + 400_023)
        self.assertEqual(graine('mesure', 'politique', 1, 3, base=0), 30_000_000 + 100_003)

    def test_aucun_chevauchement_entre_flux(self):
        flux = [{graine(p, f, r, i) for r in range(5) for i in range(80)}
                for p in ('entrainement', 'mesure') for f in ('moteur', 'politique')]
        self.assertEqual(sum(len(x) for x in flux), len(set().union(*flux)))


class MesuresTests(TestCase):
    def test_bilan_denominateurs_et_incidents(self):
        s = lambda v, n, d, gain, raison: dict(victoires=v, nulles=n, defaites=d,
                                               gain_net=gain, raison=raison)
        b = bilan_lot([s(3, 1, 1, 100, 'goal_reached'), s(0, 0, 2, -100, 'ruin'),
                       s(1, 0, 0, 50, 'hand_limit'), s(0, 0, 0, 0, 'time_limit')])
        self.assertEqual((b['H'], b['objectifs'], b['A'], b['incidents']), (8, 1, 3, 1))
        self.assertEqual(b['gain_moyen_par_main'], 50 / 8)
        self.assertEqual(b['reussite_G_sur_A'], 1 / 3)
        self.assertEqual(b['bornes_reussite'], [1 / 4, 2 / 4])
        vide = bilan_lot([s(0, 0, 0, 0, 'time_limit')])
        self.assertIsNone(vide['gain_moyen_par_main'])
        self.assertIsNone(vide['reussite_G_sur_A'])

    def test_ecart_type_n_moins_un_absent_si_n_inferieur_a_deux(self):
        self.assertAlmostEqual(dispersion([1, 2, 3])['ecart_type'], 1.0)
        self.assertIsNone(dispersion([0.4])['ecart_type'])
        self.assertIsNone(dispersion([None]))


class CampagneTests(TestCase):
    def test_petite_campagne_complete(self):
        with TemporaryDirectory() as d:
            sortie = Path(d) / 'res'
            synthese, contrastes = campagne(sortie, repetitions=2, seances_entrainement=3,
                                            seances_mesure=2, configurations=['A1', 'B1'],
                                            references=['fixed17'], afficher=lambda t: None)
            self.assertIn('B1-A1', contrastes)
            self.assertEqual(contrastes['B1-A1']['taux_victoire']['n'], 2)
            with (sortie / 'lots.csv').open(encoding='utf-8') as f:
                lots = list(csv.DictReader(f))
            self.assertEqual(len(lots), 6)  # 3 joueurs x 2 répétitions
            self.assertTrue(all(l['modele_identique'] == 'True' for l in lots))
            with (sortie / 'seances.csv').open(encoding='utf-8') as f:
                seances = list(csv.DictReader(f))
            # 2 configs x 2 rép. x (3 + 2) + 1 référence x 2 blocs x 2 = 24 séances
            self.assertEqual(len(seances), 24)
            mesures = [s for s in seances if s['phase'] == 'mesure']
            # Mêmes graines de mesure pour tous les joueurs d'une même répétition.
            for r in ('0', '1'):
                listes = {nom: [s['graine_moteur'] for s in mesures
                                if s['configuration'] == nom and s['repetition'] == r]
                          for nom in ('A1', 'B1', 'fixed17')}
                self.assertEqual(len({tuple(v) for v in listes.values()}), 1)
            # Les résultats se recalculent à partir des traces.
            s = mesures[0]
            with gzip.open(sortie / s['trace'], 'rt', encoding='utf-8') as f:
                evenements = [json.loads(ligne) for ligne in f]
            reglees = [e for e in evenements if e['type'] == 'main_reglee']
            self.assertEqual(len(reglees), int(s['H']))
            self.assertEqual(sum(e['resultat']['net_gain'] for e in reglees), int(s['gain_net']))
            self.assertTrue(all(e['retour'] is None for e in reglees))  # aucune mise à jour
            avant = json.loads((sortie / 'B1' / 'r0' / 'modele-avant-mesure.json')
                               .read_text(encoding='utf-8'))
            self.assertEqual(avant['gamma'], 0.8)
            self.assertTrue(avant['bilans'])
            self.assertFalse((sortie / 'fixed17' / 'r0' / 'modele-avant-mesure.json').exists())
