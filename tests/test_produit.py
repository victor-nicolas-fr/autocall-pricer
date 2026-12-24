"""Ce que paie le produit, verifie a la main sur des chemins ecrits un par un."""

import unittest
from dataclasses import replace

import numpy as np

from src.produit import Autocall, Marche, encaissements

SANS_TAUX = Marche(taux=0)  # sans actualisation, on lit directement les montants
PHOENIX = Autocall(maturite=4)  # coupon 8 %, barrieres 100 / 70 / 60


def recu(produit, *chemin):
    valeur, sortie, perte = encaissements(produit, SANS_TAUX, np.array([chemin]))
    return round(valeur[0], 10), sortie[0], round(perte[0], 10)


class TestProduit(unittest.TestCase):

    def test_rappel_des_la_premiere_date(self):
        """Rembourse a 108 : ce qui se passe ensuite ne compte plus."""
        self.assertEqual(recu(PHOENIX, 1.05, 0.30, 0.30, 0.30), (1.08, 1, 0))

    def test_quatre_coupons_puis_capital(self):
        self.assertEqual(recu(PHOENIX, 0.90, 0.80, 0.75, 0.95), (1.32, 4, 0))

    def test_effet_memoire(self):
        """Deux coupons manques, puis l'action repasse 70 % : les trois tombent ensemble."""
        self.assertEqual(recu(PHOENIX, 0.65, 0.65, 0.75, 0.65), (1.24, 4, 0))
        sans = replace(PHOENIX, memoire=False)
        self.assertEqual(recu(sans, 0.65, 0.65, 0.75, 0.65), (1.08, 4, 0))

    def test_perte_en_capital(self):
        """Sous la protection, l'investisseur subit toute la baisse depuis le depart."""
        self.assertEqual(recu(PHOENIX, 0.90, 0.65, 0.65, 0.45), (0.53, 4, 0.55))

    def test_la_protection_ne_compte_qu_a_maturite(self):
        self.assertEqual(recu(PHOENIX, 0.40, 0.40, 0.40, 0.62), (1.0, 4, 0))

    def test_athena(self):
        """Barriere de coupon = barriere d'autocall : tout est verse le jour du rappel."""
        athena = replace(PHOENIX, barriere_coupon=1.0)
        self.assertEqual(recu(athena, 0.90, 0.95, 1.01, 0.50), (1.24, 3, 0))
        self.assertEqual(recu(athena, 0.90, 0.95, 0.90, 0.90), (1.0, 4, 0))

    def test_pas_de_rappel_avant_la_date_prevue(self):
        """Rappel possible a partir de la 3e date : trois coupons et le capital."""
        tardif = replace(PHOENIX, premier_rappel=3)
        self.assertEqual(recu(tardif, 1.10, 1.10, 1.10, 1.10), (1.24, 3, 0))

    def test_actualisation(self):
        valeur, _, _ = encaissements(PHOENIX, Marche(taux=0.03), np.array([[1.2, 1, 1, 1]]))
        self.assertAlmostEqual(valeur[0], 1.08 * np.exp(-0.03))


if __name__ == "__main__":
    unittest.main()
