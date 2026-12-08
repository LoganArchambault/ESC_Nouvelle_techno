"""Graphiques de la finale : taux de victoire et gain net moyen par main selon les mains d'entraînement.

Utilisation : python3.13 graphique_finale.py resultats-finale
"""
import csv
from pathlib import Path
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

MODELES = ('A1', 'A2', 'B1', 'B2')
PANNEAUX = (('taux_victoire', 'Taux de victoire', 100, '%', 'taux-victoire.png'),
            ('gain_moyen_par_main', 'Gain net moyen par main', 1, 'crédits',
             'gain-net-moyen.png'))


def lire(dossier):
    with (dossier / 'mesures.csv').open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def graphiques(dossier):
    lignes = lire(dossier)
    for cle, titre, echelle, unite, fichier in PANNEAUX:
        fig, ax = plt.subplots(figsize=(9, 5))
        for nom in MODELES:
            points = [(int(r['mains_entrainement']), float(r[cle]) * echelle)
                      for r in lignes if r['modele'] == nom]
            ax.plot(*zip(*points), label=nom, linewidth=1.5)
        ax.set_xlabel("Mains d'entraînement")
        ax.set_ylabel(f'{titre} ({unite})')
        ax.set_title(f'{titre} · 500 mains de test par palier, modèle figé')
        ax.grid(alpha=0.3)
        ax.legend()
        fig.tight_layout()
        fig.savefig(dossier / fichier, dpi=150)
        plt.close(fig)


if __name__ == '__main__':
    graphiques(Path(sys.argv[1]) if len(sys.argv) > 1 else Path('resultats-finale'))
