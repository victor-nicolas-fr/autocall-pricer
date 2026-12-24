"""Les analyses donnent-elles les bons resultats dans des cas ou la reponse est connue ?"""

import unittest
from dataclasses import replace

import numpy as np

from src.analyse import avant_la_fin, correlation_des_opposes, coupon_juste, erreur_type
from src.exact import prix_exact
from src.monte_carlo import simuler
from src.produit import Autocall, Marche


class TestAnalyse(unittest.TestCase):

    def test_au_coupon_juste_le_produit_vaut_100(self):
        for marche, valoriser in ((Marche(), prix_exact), (Marche(nb_actions=3, correlation=0.5), simuler)):
            with self.subTest(marche.nb_actions):
                produit = replace(Autocall(), coupon=coupon_juste(Autocall(), marche))
                self.assertAlmostEqual(valoriser(produit, marche)["prix"], 1, places=10)

    def test_quatre_fois_plus_de_chemins_deux_fois_moins_d_erreur(self):
        """Regle generale du Monte Carlo : l'erreur baisse comme 1 / racine(nombre)."""
        petite, grande = (erreur_type(Autocall(), Marche(), "brut", nb, 400) for nb in (4000, 1000))
        self.assertAlmostEqual(grande / petite, 2, delta=0.3)

    def test_chemins_opposes_sur_une_action_seule(self):
        """Protection inatteignable : le produit vaut l'action. La correlation entre un
        chemin et son oppose est alors connue : -exp(-vol^2 * T)."""
        action = Autocall(barriere_autocall=1e6, barriere_coupon=1e6, protection=1e6, coupon=0)
        self.assertAlmostEqual(correlation_des_opposes(action, Marche()), -np.exp(-0.2 ** 2 * 5), delta=0.005)

    def test_delta_loin_des_barrieres(self):
        """Tres bas, le produit se comporte comme l'action (delta 1). Tres haut, il ne
        reste qu'un remboursement certain (delta 0)."""
        valeurs, deltas = avant_la_fin(Autocall(), Marche(), 1 / 252, np.array([0.40, 0.90]))
        np.testing.assert_allclose(deltas, [1, 0], atol=1e-3)
        np.testing.assert_allclose(valeurs, [0.40, 1.08], atol=1e-3)


if __name__ == "__main__":
    unittest.main()
