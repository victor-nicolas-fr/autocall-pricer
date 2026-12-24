"""La simulation retrouve-t-elle des valeurs que l'on connait deja ?"""

import unittest

import numpy as np
from scipy.stats import multivariate_normal

from src.exact import prix_exact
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


class TestWorstOf(unittest.TestCase):

    def test_actions_parfaitement_liees(self):
        """Trois actions qui bougent ensemble : le worst-of est un autocall ordinaire."""
        r = simuler(Autocall(), Marche(nb_actions=3, correlation=0.999999))
        self.assertAlmostEqual(r["prix"], prix_exact(Autocall(), MARCHE)["prix"], delta=0.002)

    def test_rappel_a_la_premiere_date(self):
        """Il faut que les DEUX actions soient au-dessus de 100 % : loi normale a deux
        variables, dont la valeur est connue."""
        rho = 0.6
        r = simuler(Autocall(), Marche(nb_actions=2, correlation=rho))
        seuil = (0.03 - 0.02 - 0.2 ** 2 / 2) / 0.2
        attendu = multivariate_normal([0, 0], [[1, rho], [rho, 1]]).cdf([seuil, seuil])
        self.assertAlmostEqual(r["rappels"][0], attendu, delta=0.003)

    def test_moins_de_correlation_plus_de_risque(self):
        prix = [simuler(Autocall(), Marche(nb_actions=3, correlation=c))["prix"] for c in (0.2, 0.5, 0.8)]
        self.assertLess(prix[0], prix[1])
        self.assertLess(prix[1], prix[2])


if __name__ == "__main__":
    unittest.main()
