"""
Le meme prix SANS AUCUN tirage au sort, pour verifier la simulation.

Au lieu de tirer des chemins, on suit la loi de probabilite de l'action :
  1. on decoupe les niveaux possibles de l'action en quelques centaines de points ;
  2. on calcule la probabilite d'etre a chaque point a la premiere date ;
  3. on verse les coupons, on retire les cas ou le produit est rappele ;
  4. on fait avancer la probabilite restante d'une periode, et on recommence.

La methode partage les regles du produit avec la simulation, mais aucune ligne de calcul.
Elle ne marche que pour une seule action : avec trois, il faudrait des millions de points.
"""

import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.stats import norm


def grille(centre, demi_largeur, pas, barrieres):
    """
    Points de calcul (en logarithme) et leur poids dans la moyenne.

    La valeur du produit fait un saut a chaque barriere. On coupe donc l'axe exactement
    sur les barrieres, puis on place 8 points de Gauss-Legendre dans chaque intervalle :
    ce sont les emplacements qui donnent la somme la plus precise.
    """
    bas, haut = centre - demi_largeur, centre + demi_largeur
    coupes = sorted({bas, haut, *(np.log(b) for b in barrieres if np.exp(bas) < b < np.exp(haut))})
    gauss, poids_gauss = leggauss(8)
    points, poids = [], []
    for debut, fin in zip(coupes[:-1], coupes[1:]):
        bords = np.linspace(debut, fin, int(np.ceil((fin - debut) / pas)) + 1)
        for a, b in zip(bords[:-1], bords[1:]):
            points.append((a + b) / 2 + (b - a) / 2 * gauss)
            poids.append((b - a) / 2 * poids_gauss)
    return np.concatenate(points), np.concatenate(poids)


def prix_exact(produit, marche, depart=1.0, attente=None):
    """
    depart  : niveau actuel de l'action (1.0 = niveau initial)
    attente : temps avant la premiere observation, en annees (par defaut, une periode)
    Renvoie les memes informations que monte_carlo.simuler, sans marge d'erreur.
    """
    if marche.nb_actions != 1:
        raise ValueError("Le prix exact n'existe que pour une seule action.")
    dt, n = produit.periode, produit.nb_dates
    attente = dt if attente is None else attente
    vol, derive = marche.volatilite, marche.taux - marche.dividende - marche.volatilite ** 2 / 2
    duree = attente + (n - 1) * dt

    x, poids = grille(centre=np.log(depart),
                      demi_largeur=9 * vol * np.sqrt(duree) + abs(derive) * duree,
                      pas=vol * np.sqrt(min(dt, attente)),
                      barrieres=(produit.barriere_autocall, produit.barriere_coupon, produit.protection))
    niveau = np.exp(x)
    verse = niveau >= produit.barriere_coupon
    rappele = niveau >= produit.barriere_autocall
    entame = niveau < produit.protection

    def passage(origine, temps):
        """Probabilite d'aller de l'origine a chaque point de la grille en ce temps."""
        return norm.pdf(x, origine + derive * temps, vol * np.sqrt(temps)) * poids

    p = passage(np.log(depart), attente)  # probabilite de chaque niveau, produit en vie
    transition = passage(x[:, None], dt) if n > 1 else None
    dus = np.zeros_like(p)  # nombre moyen de coupons en attente a chaque niveau, fois p
    prix, rappels, dates = 0.0, [], attente + dt * np.arange(n)

    for k, date in enumerate(dates, start=1):
        actualisation = np.exp(-marche.taux * date)
        dus = dus + p if produit.memoire else p.copy()
        prix += actualisation * produit.coupon * dt * dus[verse].sum()
        dus[verse] = 0
        if k < n:
            rappels.append(p[rappele].sum() if k >= produit.premier_rappel else 0.0)
            if k >= produit.premier_rappel:
                prix += actualisation * rappels[-1]
                p[rappele] = dus[rappele] = 0
            p, dus = p @ transition, dus @ transition

    proba_perte = p[entame].sum()
    perte = (p * (1 - niveau))[entame].sum()
    prix += actualisation * (p.sum() - perte)
    rappels = np.array(rappels)
    return {
        "prix": prix,
        "rappels": rappels,
        "proba_perte": proba_perte,
        "perte_moyenne": perte / proba_perte if proba_perte > 0 else 0.0,
        "duree": (rappels * dates[:-1]).sum() + (1 - rappels.sum()) * dates[-1],
    }
