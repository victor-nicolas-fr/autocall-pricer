"""La simulation retrouve-t-elle des valeurs que l'on connait deja ?"""

import unittest

import numpy as np

from src.monte_carlo import chemins, simuler, tirages
from src.produit import Autocall, Marche

MARCHE = Marche()
# barrieres impossibles a franchir, pas de coupon : il ne reste qu'une obligation
ZERO_COUPON = Autocall(barriere_autocall=1e6, barriere_coupon=1e6, protection=0, coupon=0)


class TestSimulation(unittest.TestCase):

    def test_obligation_zero_coupon(self):
        """Le produit rend 100 dans 5 ans a coup sur : il vaut 100 * exp(-r * T) = 86.07."""
        resultat = simuler(ZERO_COUPON, MARCHE, nb=2 ** 10)
        self.assertAlmostEqual(resultat["prix"], np.exp(-0.03 * 5), places=12)

    def test_les_tirages_suivent_la_loi_normale(self):
        for methode in ("brut", "antithetique", "sobol"):
            with self.subTest(methode):
                z = tirages(methode, 2 ** 15, 3, np.random.default_rng(3))
                self.assertEqual(z.shape, (2 ** 15, 3))
                # ecart-type attendu de ces mesures : environ 0.01
                np.testing.assert_allclose(z.mean(axis=0), 0, atol=0.05)
                np.testing.assert_allclose(np.cov(z.T), np.eye(3), atol=0.05)

    def test_l_action_rapporte_le_taux_sans_risque(self):
        """Principe risque-neutre : actualisee et dividendes compris, l'action ne gagne rien."""
        z = np.random.default_rng(2).standard_normal((400_000, 5))
        arrivee = chemins(Autocall(), MARCHE, z)[:, -1]
        self.assertAlmostEqual(np.exp(-0.03 * 5) * arrivee.mean(), np.exp(-0.02 * 5), delta=0.003)

    def test_les_probabilites_se_tiennent(self):
        """Toutes les sorties possibles, rappel ou maturite, font 100 %."""
        r = simuler(Autocall(), MARCHE)
        jusqu_au_bout = 1 - r["rappels"].sum()
        self.assertGreater(jusqu_au_bout, r["proba_perte"])
        attendu = (r["rappels"] * np.arange(1, 5)).sum() + 5 * jusqu_au_bout
        self.assertAlmostEqual(r["duree"], attendu)


if __name__ == "__main__":
    unittest.main()
