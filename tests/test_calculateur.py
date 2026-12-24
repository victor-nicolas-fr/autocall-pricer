"""Le calculateur web (JavaScript) et le moteur Python donnent-ils le meme prix ?"""

import json
import shutil
import subprocess
import unittest
from dataclasses import replace
from pathlib import Path

from src.analyse import coupon_juste
from src.exact import prix_exact
from src.monte_carlo import simuler
from src.produit import Autocall, Marche

DOCS = Path(__file__).resolve().parent.parent / "docs"


def calculateur(produit, marche, chemins=200_000):
    """Lance docs/pricer.js avec Node et renvoie ce qu'il calcule."""
    p = {"T": produit.maturite, "f": produit.observations_par_an, "first": produit.premier_rappel,
         "ac": produit.barriere_autocall, "cb": produit.barriere_coupon, "pb": produit.protection,
         "cpn": produit.coupon, "mem": produit.memoire, "vol": marche.volatilite, "r": marche.taux,
         "q": marche.dividende, "n": marche.nb_actions, "rho": marche.correlation,
         "sims": chemins, "seed": 42}
    code = ("const c = require('./pricer.js'), p = JSON.parse(process.argv[1]);"
            "console.log(JSON.stringify({simulated: c.simulate(p), exact: c.exactPrice(p)}))")
    sortie = subprocess.run(["node", "-e", code, json.dumps(p)], cwd=DOCS, capture_output=True,
                            text=True, check=True)
    return json.loads(sortie.stdout)


@unittest.skipUnless(shutil.which("node"), "Node.js n'est pas installe")
class TestCalculateur(unittest.TestCase):

    def test_une_action(self):
        phoenix = Autocall()
        cas = {
            "phoenix": phoenix,
            "sans memoire": replace(phoenix, memoire=False),
            "athena": replace(phoenix, barriere_coupon=1.0),
            "trimestriel, sans rappel la premiere annee":
                replace(phoenix, observations_par_an=4, maturite=3, premier_rappel=4),
        }
        for nom, produit in cas.items():
            with self.subTest(nom):
                web, python = calculateur(produit, Marche()), prix_exact(produit, Marche())
                self.assertAlmostEqual(web["exact"]["price"], python["prix"], places=9)
                self.assertAlmostEqual(web["exact"]["fairCoupon"], coupon_juste(produit, Marche()), places=9)
                simule = web["simulated"]
                self.assertAlmostEqual(simule["price"], python["prix"], delta=2 * simule["margin"])
                self.assertAlmostEqual(simule["lossProbability"], python["proba_perte"], delta=0.004)
                self.assertAlmostEqual(simule["life"], python["duree"], delta=0.02)

    def test_worst_of(self):
        marche = Marche(nb_actions=3, correlation=0.6)
        web, python = calculateur(Autocall(), marche), simuler(Autocall(), marche)
        self.assertIsNone(web["exact"])
        marge = web["simulated"]["margin"] + python["marge"]
        self.assertAlmostEqual(web["simulated"]["price"], python["prix"], delta=1.5 * marge)


if __name__ == "__main__":
    unittest.main()
