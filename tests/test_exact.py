"""Le prix sans hasard est-il juste, et la simulation tombe-t-elle dessus ?"""

import unittest
from dataclasses import replace

import numpy as np
from scipy.stats import norm

from src.exact import prix_exact
from src.monte_carlo import simuler
from src.produit import Autocall, Marche

MARCHE = Marche()


class TestPrixExact(unittest.TestCase):

    def test_obligation_zero_coupon(self):
        produit = Autocall(barriere_autocall=1e6, barriere_coupon=1e6, protection=0, coupon=0)
        self.assertAlmostEqual(prix_exact(produit, MARCHE)["prix"], np.exp(-0.15), places=12)

    def test_une_seule_date_formule_de_black_scholes(self):
        """Avec une seule observation, le prix a une formule connue."""
        p, m = Autocall(maturite=1), MARCHE

        def d2(barriere):
            return (np.log(1 / barriere) + m.taux - m.dividende - m.volatilite ** 2 / 2) / m.volatilite

        coupon = p.coupon * norm.cdf(d2(p.barriere_coupon))
        capital_rendu = norm.cdf(d2(p.protection))
        action_recue = np.exp(m.taux - m.dividende) * norm.cdf(-d2(p.protection) - m.volatilite)
        attendu = np.exp(-m.taux) * (coupon + capital_rendu + action_recue)
        self.assertAlmostEqual(prix_exact(p, m)["prix"], attendu, places=12)

    def test_la_simulation_retrouve_le_prix_exact(self):
        """Sur des produits tres differents. On tolere 2 marges : 1 fois sur 20, un
        intervalle a 95 % passe a cote, et c'est normal."""
        phoenix = Autocall()
        cas = {
            "phoenix": (phoenix, MARCHE),
            "sans memoire": (replace(phoenix, memoire=False), MARCHE),
            "athena": (replace(phoenix, barriere_coupon=1.0), MARCHE),
            "trimestriel, sans rappel la premiere annee":
                (replace(phoenix, observations_par_an=4, maturite=3, premier_rappel=4), MARCHE),
            "volatilite forte": (phoenix, Marche(volatilite=0.45)),
            "coupon plus haut que le rappel": (replace(phoenix, barriere_coupon=1.1), MARCHE),
        }
        for nom, (produit, marche) in cas.items():
            with self.subTest(nom):
                exact, simule = prix_exact(produit, marche), simuler(produit, marche)
                self.assertAlmostEqual(simule["prix"], exact["prix"], delta=2 * simule["marge"])
                np.testing.assert_allclose(simule["rappels"], exact["rappels"], atol=0.008)
                self.assertAlmostEqual(simule["proba_perte"], exact["proba_perte"], delta=0.006)
                self.assertAlmostEqual(simule["perte_moyenne"], exact["perte_moyenne"], delta=0.01)
                self.assertAlmostEqual(simule["duree"], exact["duree"], delta=0.03)

    def test_la_marge_d_erreur_est_honnete(self):
        """Un intervalle a 95 % doit contenir le vrai prix environ 95 fois sur 100."""
        vrai = prix_exact(Autocall(), MARCHE)["prix"]
        for methode in ("brut", "antithetique", "sobol"):
            with self.subTest(methode):
                essais = [simuler(Autocall(), MARCHE, 2 ** 10, methode, graine=g) for g in range(150)]
                dedans = np.mean([abs(r["prix"] - vrai) < r["marge"] for r in essais])
                self.assertAlmostEqual(dedans, 0.95, delta=0.05)


if __name__ == "__main__":
    unittest.main()
