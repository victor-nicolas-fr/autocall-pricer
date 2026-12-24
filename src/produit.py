"""
Le produit : un autocall, et ce qu'il paie selon le chemin suivi par l'action.

A chaque date d'observation, dans cet ordre :
  1. coupon  : verse si l'action est au-dessus de la barriere de coupon. Avec l'effet
               memoire, les coupons manques aux dates precedentes sont verses avec.
  2. rappel  : si l'action est au-dessus de la barriere d'autocall, l'investisseur
               recupere 100 % et le produit s'arrete.
A maturite, si le produit n'a jamais ete rappele :
  3. capital : 100 % si l'action est au-dessus de la barriere de protection, sinon
               l'investisseur subit toute la baisse (action a 45 % -> il recoit 45 %).

Ces regles couvrent les deux produits les plus courants :
  Phoenix : barriere de coupon basse, le coupon tombe meme si l'action a un peu baisse.
  Athena  : barriere de coupon = barriere d'autocall, avec memoire. Tous les coupons
            sont alors verses d'un coup, le jour du rappel.
"""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Autocall:
    """Les barrieres sont des parts du niveau initial : 0.60 veut dire 60 %."""
    maturite: int = 5  # en annees
    observations_par_an: int = 1
    barriere_autocall: float = 1.00
    premier_rappel: int = 1  # numero de la premiere date ou le rappel est possible
    barriere_coupon: float = 0.70
    protection: float = 0.60
    coupon: float = 0.08  # par an
    memoire: bool = True

    @property
    def periode(self):
        """Temps entre deux observations, en annees."""
        return 1 / self.observations_par_an

    @property
    def nb_dates(self):
        return round(self.maturite * self.observations_par_an)


@dataclass(frozen=True)
class Marche:
    """Hypotheses de marche, par an. Avec plusieurs actions, le produit est un worst-of."""
    taux: float = 0.03
    dividende: float = 0.02
    volatilite: float = 0.20
    nb_actions: int = 1
    correlation: float = 0.0


def encaissements(produit, marche, niveaux):
    """
    niveaux : tableau (chemins, dates) du niveau de l'action, 1.0 = niveau initial.

    Renvoie, pour chaque chemin :
      valeur : tout ce que l'investisseur recoit, ramene en argent d'aujourd'hui
      sortie : numero de la date de remboursement (1 = premiere observation)
      perte  : part du capital perdue a maturite (0 si le capital est rendu)
    """
    nb_chemins, nb_dates = niveaux.shape
    coupon = produit.coupon * produit.periode
    valeur = np.zeros(nb_chemins)
    dus = np.zeros(nb_chemins)  # nombre de coupons en attente
    vivant = np.ones(nb_chemins, dtype=bool)  # vrai tant que le produit n'est pas rappele
    sortie = np.full(nb_chemins, nb_dates)

    for k in range(1, nb_dates + 1):
        niveau = niveaux[:, k - 1]
        actualisation = np.exp(-marche.taux * k * produit.periode)

        dus = dus + 1 if produit.memoire else np.ones(nb_chemins)
        verse = niveau >= produit.barriere_coupon
        valeur += actualisation * coupon * dus * (vivant & verse)
        dus = np.where(verse, 0, dus)

        if produit.premier_rappel <= k < nb_dates:
            rappele = vivant & (niveau >= produit.barriere_autocall)
            valeur += actualisation * rappele
            sortie[rappele] = k
            vivant = vivant & ~rappele

    entame = vivant & (niveau < produit.protection)
    perte = np.where(entame, 1 - niveau, 0)
    valeur += actualisation * (1 - perte) * vivant
    return valeur, sortie, perte
