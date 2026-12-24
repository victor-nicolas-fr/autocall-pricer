"""
Prix par simulation (Monte Carlo) : on tire au sort des milliers d'avenirs possibles, on
regarde ce que le produit paie dans chacun, et on fait la moyenne.
"""

import numpy as np
from scipy.stats import t as student

from src.produit import encaissements

NB_LOTS = 16


def chemins(produit, marche, z):
    """
    Transforme des tirages N(0,1) en niveaux de l'action a chaque date d'observation.

    Mouvement brownien geometrique, sous la probabilite risque-neutre :
        S(t + dt) = S(t) * exp( (r - q - vol^2 / 2) * dt + vol * racine(dt) * Z )
    La formule est exacte : inutile de simuler les jours entre deux observations.
    """
    dt = produit.periode
    derive = (marche.taux - marche.dividende - marche.volatilite ** 2 / 2) * dt
    variations = derive + marche.volatilite * np.sqrt(dt) * z
    return np.exp(np.cumsum(variations, axis=1))


def simuler(produit, marche, nb=2 ** 16, graine=1):
    """
    Prix et risques du produit, estimes sur nb chemins.

    La marge d'erreur vient de 16 lots independants : si les 16 prix obtenus se
    ressemblent, le resultat est fiable. "marge" est la demi-largeur de l'intervalle de
    confiance a 95 %, avec une loi de Student car 16 valeurs, c'est peu.
    """
    rng = np.random.default_rng(graine)
    lots = []
    for _ in range(NB_LOTS):
        z = rng.standard_normal((nb // NB_LOTS, produit.nb_dates))
        lots.append(encaissements(produit, marche, chemins(produit, marche, z)))
    valeur, sortie, perte = (np.concatenate(morceaux) for morceaux in zip(*lots))

    prix_par_lot = valeur.reshape(NB_LOTS, -1).mean(axis=1)
    erreur_type = prix_par_lot.std(ddof=1) / np.sqrt(NB_LOTS)
    touchees = perte > 0
    return {
        "prix": valeur.mean(),
        "marge": student.ppf(0.975, NB_LOTS - 1) * erreur_type,
        "rappels": np.array([(sortie == k).mean() for k in range(1, produit.nb_dates)]),
        "proba_perte": touchees.mean(),
        "perte_moyenne": perte[touchees].mean() if touchees.any() else 0.0,
        "duree": sortie.mean() * produit.periode,
    }
