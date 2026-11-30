"""Graphique de la campagne finale : un point par répétition, moyenne ± écart-type.

Utilisation : py -3.14 graphique_final.py resultats-final   (Matplotlib requis)
"""
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

JOUEURS = ('aleatoire', 'fixed17', 'A1', 'A2', 'B1', 'B2')
PANNEAUX = (('taux_victoire', 'Taux de victoire par main (%)', 100),
            ('gain_moyen_par_main', 'Gain net moyen par main (crédits)', 1),
            ('reussite_G_sur_A', 'Réussite G/A dans la borne (%)', 100))


def graphique(dossier):
    synthese = json.loads((dossier / 'synthese.json').read_text(encoding='utf-8'))
    joueurs = [j for j in JOUEURS if j in synthese['joueurs']]
    fig, axes = plt.subplots(1, len(PANNEAUX), figsize=(15, 5))
    for ax, (mesure, titre, echelle) in zip(axes, PANNEAUX):
        for x, nom in enumerate(joueurs):
            d = synthese['joueurs'][nom]['par_mesure'][mesure]
            if d is None:
                continue
            valeurs = [v * echelle for v in d['valeurs']]
            ax.scatter([x] * len(valeurs), valeurs, color='0.6', s=18, zorder=2)
            et = (d['ecart_type'] or 0) * echelle
            ax.errorbar(x, d['moyenne'] * echelle, yerr=et, fmt='o', color='C0' if
                        nom in ('A1', 'A2') else 'C1' if nom in ('B1', 'B2') else 'k',
                        capsize=5, markersize=8, zorder=3)
        ax.set_xticks(range(len(joueurs)), joueurs)
        ax.set_title(titre)
        ax.grid(axis='y', alpha=0.3)
    fig.suptitle('ESC — campagne finale esc-a26-protocole-v2 · mesure : 24 séances × 5 '
                 'répétitions/blocs, ≤ 300 mains, epsilon 0, modèle figé')
    fig.text(0.5, 0.01, 'Gris : un résultat par répétition (ou bloc pour les références). '
             'Couleur : moyenne ± écart-type (n − 1).', ha='center')
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    fig.savefig(dossier / 'comparaison-finale.png', dpi=150)


if __name__ == '__main__':
    graphique(Path(sys.argv[1]) if len(sys.argv) > 1 else Path('resultats-final'))
