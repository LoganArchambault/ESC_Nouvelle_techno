"""Décisions publiques et moyennes de retours terminaux."""

from collections import Counter


REPRESENTATIONS = ('simple', 'as_utilisable')


def etat(observation, representation='simple'):
    """'simple' : (total, carte visible), état initial imposé (A1, A2, B1).
    'as_utilisable' : ajoute l'as compté pour 11, ajustement étudié en B2."""
    rang = observation['dealer_upcard']['rank']
    valeur = 11 if rang == 'A' else 10 if rang in ('J', 'Q', 'K') else int(rang)
    situation = observation['player_total'], valeur
    if representation == 'as_utilisable':
        return situation + (observation['player_usable_ace'],)
    if representation != 'simple':
        raise ValueError('Représentation inconnue.')
    return situation


def choisir(observation, politique, rng, bilans=None, epsilon=0, representation='simple'):
    if observation['session_status'] != 'active' or observation['hand_status'] != 'decision':
        raise ValueError('Aucune décision permise.')
    actions = observation['legal_actions']
    if not actions:
        raise ValueError('Aucune action légale.')
    if politique == 'fixed17':
        action = 'hit' if observation['player_total'] < 17 else 'hold'
        if action not in actions:
            raise ValueError('Action Fixed-17 absente de legal_actions.')
        return action
    if politique == 'aleatoire':
        return rng.choice(actions)
    if politique == 'apprise':
        if bilans is None:
            raise ValueError('La politique apprise nécessite une table de bilans.')
        if not 0 <= epsilon <= 1:
            raise ValueError('Epsilon doit être compris entre 0 et 1.')
        if epsilon and rng.random() < epsilon:
            return rng.choice(actions)
        situation = etat(observation, representation)
        valeurs = {action: bilans.consulter(situation, action)['Q'] for action in actions}
        maximum = max(valeurs.values())
        return rng.choice([action for action in actions if valeurs[action] == maximum])
    raise ValueError('Politique inconnue.')


def action_acceptee(avant, apres, action):
    """Une expiration peut changer la révision sans appliquer le choix demandé."""
    if (avant['session_status'] != 'active' or avant['hand_status'] != 'decision'
            or action not in avant['legal_actions']
            or apres['session_id'] != avant['session_id']
            or apres['hand_id'] != avant['hand_id']
            or apres['revision'] != avant['revision'] + 1):
        return False
    if action == 'hit':
        return (len(apres['player_cards']) == len(avant['player_cards']) + 1
                and apres['player_cards'][:-1] == avant['player_cards'])
    return apres['hand_status'] == 'hand_over' and apres['result'] is not None


class Bilans:
    def __init__(self, document=None):
        document = document or {}
        self.table = {}
        for ligne in document.get('bilans', []):
            cle = (tuple(ligne['etat']), ligne['action'])
            self.table[cle] = [ligne['N'], ligne['S']]
        self.attribuees = set(tuple(x) for x in document.get('mains_attribuees', []))

    def consulter(self, situation, action):
        n, s = self.table.get((tuple(situation), action), (0, 0))
        return {'N': n, 'S': s, 'Q': s / n if n else 0}

    def attribuer(self, session_id, hand_id, trajectoire, resultat, retour, gamma=1.0):
        """Ajoute une visite par décision acceptée de la main.

        gamma = 1 (branche A) : chaque visite reçoit le retour terminal entier.
        gamma < 1 (système B) : la dernière décision reçoit le retour entier, celle
        d'avant retour × gamma, puis retour × gamma², etc. Idée : la dernière décision
        (le hit qui fait dépasser, le hold) pèse le plus sur le résultat de la main.
        """
        identite = (session_id, hand_id)
        if resultat is None or identite in self.attribuees:
            return []
        if not 0 < gamma <= 1:
            raise ValueError('gamma doit être dans ]0, 1].')
        occurrences = Counter()
        parts = Counter()
        dernier = len(trajectoire) - 1
        for indice, visite in enumerate(trajectoire):
            cle = (tuple(visite['etat']), visite['action'])
            occurrences[cle] += 1
            # Avec gamma = 1, on garde des entiers : A reste identique à l'ancien calcul.
            parts[cle] += retour if gamma == 1 else retour * gamma ** (dernier - indice)
        changements = []
        for (situation, action), nombre in sorted(occurrences.items()):
            avant = self.consulter(situation, action)
            n, s = self.table.setdefault((situation, action), [0, 0])
            self.table[(situation, action)] = [n + nombre, s + parts[(situation, action)]]
            changements.append({'etat': situation, 'action': action, 'occurrences': nombre,
                                 'part_attribuee': parts[(situation, action)],
                                 'avant': avant, 'apres': self.consulter(situation, action)})
        self.attribuees.add(identite)
        return changements

    def exporter(self):
        return {'bilans': [dict(etat=s, action=a, **self.consulter(s, a))
                           for s, a in sorted(self.table)],
                'mains_attribuees': sorted(self.attribuees)}
