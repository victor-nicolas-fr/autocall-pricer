"""
Lance tous les calculs et enregistre les figures du README :  python run_pricer.py

Cinq questions, une fonction pour chacune :
  1. Combien vaut le produit, et que risque l'investisseur ?
  2. Le prix est-il juste ?
  3. Quelle facon de tirer les scenarios est la plus efficace ?
  4. D'ou vient le coupon ?
  5. Pourquoi ce produit est-il difficile a couvrir pour la banque ?
"""

import time
from dataclasses import replace

import numpy as np

from src import figures
from src.analyse import (avant_la_fin, correlation_des_opposes, coupon_juste, erreur_type,
                         valeur_par_tendance)
from src.exact import prix_exact
from src.monte_carlo import simuler
from src.produit import Autocall, Marche

PRODUIT, MARCHE = Autocall(), Marche()  # l'exemple de reference, voir src/produit.py
METHODES = ("brut", "antithetique", "sobol")


def titre(texte):
    print(f"\n=== {texte} ===")


def question_1_valeur():
    titre("1. Le produit de reference")
    exact, simule = prix_exact(PRODUIT, MARCHE), simuler(PRODUIT, MARCHE)
    print(f"  prix                    : exact {exact['prix']:.3%} | simule {simule['prix']:.3%} "
          f"+/- {simule['marge']:.3%}")
    for k, (a, b) in enumerate(zip(exact["rappels"], simule["rappels"]), start=1):
        print(f"  rappele a l'annee {k}     : exact {a:6.2%} | simule {b:6.2%}")
    print(f"  tient jusqu'au bout     : exact {1 - exact['rappels'].sum():6.2%}")
    for nom, cle in (("perte en capital", "proba_perte"), ("perte moyenne si perte", "perte_moyenne")):
        print(f"  {nom:<23} : exact {exact[cle]:6.2%} | simule {simule[cle]:6.2%}")
    print(f"  duree de vie moyenne    : exact {exact['duree']:.2f} ans | simule {simule['duree']:.2f} ans")
    print(f"  coupon juste (prix 100) : {coupon_juste(PRODUIT, MARCHE):.2%}")

    print("  si une hypothese augmente d'un point, le prix varie de :")
    for nom in ("volatilite", "taux", "dividende"):
        change = replace(MARCHE, **{nom: getattr(MARCHE, nom) + 0.01})
        print(f"    {nom:<11} {100 * (prix_exact(PRODUIT, change)['prix'] - exact['prix']):+.2f}")


def question_2_verifications():
    """Le prix simule doit tomber sur le prix exact, a sa marge d'erreur pres."""
    titre("2. Verifications : prix simule contre prix exact")
    impossible = Autocall(barriere_autocall=1e6, barriere_coupon=1e6, protection=0, coupon=0)
    print(f"  zero-coupon : {simuler(impossible, MARCHE)['prix']:.4%}, attendu {np.exp(-0.03 * 5):.4%}")
    cas = {
        "Phoenix de reference": (PRODUIT, MARCHE),
        "Phoenix sans memoire": (replace(PRODUIT, memoire=False), MARCHE),
        "Athena": (replace(PRODUIT, barriere_coupon=1.0), MARCHE),
        "Phoenix trimestriel": (replace(PRODUIT, observations_par_an=4), MARCHE),
        "Phoenix, volatilite 40 %": (PRODUIT, replace(MARCHE, volatilite=0.40)),
    }
    for nom, (produit, marche) in cas.items():
        exact, simule = prix_exact(produit, marche)["prix"], simuler(produit, marche)
        print(f"  {nom:<25} exact {exact:9.4%} | simule {simule['prix']:9.4%} +/- {simule['marge']:.4%}"
              f" | ecart {simule['prix'] - exact:+.4%}")


def question_3_methodes():
    """Moins l'erreur est grande a nombre de chemins egal, plus la methode est efficace."""
    titre("3. Efficacite des methodes de tirage")
    nombres = [2 ** k for k in (8, 10, 12, 14)]
    erreurs = {m: np.array([erreur_type(PRODUIT, MARCHE, m, nb, 400) for nb in nombres]) for m in METHODES}
    for m in METHODES:
        gain = (erreurs["brut"][-1] / erreurs[m][-1]) ** 2
        print(f"  {m:<13} erreur en points de base : "
              + "  ".join(f"{nb}: {1e4 * e:5.1f}" for nb, e in zip(nombres, erreurs[m]))
              + f" | variance divisee par {gain:.1f}")
    action = Autocall(barriere_autocall=1e6, barriere_coupon=1e6, protection=1e6, coupon=0)
    print("  correlation entre un chemin et son oppose : "
          f"autocall {correlation_des_opposes(PRODUIT, MARCHE):+.3f}, "
          f"action seule {correlation_des_opposes(action, MARCHE):+.3f}")
    par_tendance = valeur_par_tendance(PRODUIT, MARCHE)
    print("  valeur moyenne, des plus fortes baisses aux plus fortes hausses :")
    print("   ", "  ".join(f"{100 * v:.1f}" for v in par_tendance))
    return nombres, erreurs, par_tendance


def question_4_coupon():
    titre("4. Coupon juste : celui qui donne au produit une valeur de 100 %")
    volatilites = np.arange(10, 41) / 100
    selon_volatilite = np.array([coupon_juste(PRODUIT, replace(MARCHE, volatilite=v)) for v in volatilites])
    correlations = np.array([0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 99]) / 100
    selon_correlation = np.array([coupon_juste(PRODUIT, replace(MARCHE, nb_actions=3, correlation=c))
                                  for c in correlations])
    print("  selon la volatilite, une action       : "
          + "  ".join(f"{v:.0%}: {c:.2%}" for v, c in zip(volatilites[::5], selon_volatilite[::5])))
    print("  selon la correlation, worst-of de 3   : "
          + "  ".join(f"{v:.0%}: {c:.2%}" for v, c in zip(correlations[:10:3], selon_correlation[:10:3])))
    return volatilites, selon_volatilite, correlations, selon_correlation


def question_5_couverture():
    titre("5. Juste avant la maturite, pres de la barriere de protection")
    niveaux = np.linspace(0.50, 0.80, 301)
    courbes = {nom: avant_la_fin(PRODUIT, MARCHE, attente, niveaux)
               for nom, attente in (("1 year", 1), ("1 month", 1 / 12), ("1 day", 1 / 252))}
    for nom, (valeurs, deltas) in courbes.items():
        a58, a62 = (valeurs[np.abs(niveaux - s).argmin()] for s in (0.58, 0.62))
        print(f"  {nom:<8} valeur a 58 % : {a58:.1%}, a 62 % : {a62:.1%} | delta maximal {deltas.max():.1f} "
              f"(action a {niveaux[deltas.argmax()]:.1%})")
    return niveaux, courbes


def main():
    chrono = time.time()
    question_1_valeur()
    question_2_verifications()
    tirages = question_3_methodes()
    coupons = question_4_coupon()
    couverture = question_5_couverture()

    reference = (MARCHE.volatilite, coupon_juste(PRODUIT, MARCHE))
    for theme in (figures.CLAIR, figures.SOMBRE):
        figures.appliquer(theme)
        figures.figure_tirages(theme, *tirages)
        figures.figure_coupon(theme, *coupons, reference)
        figures.figure_couverture(theme, *couverture, {PRODUIT.protection: "protection",
                                                       PRODUIT.barriere_coupon: "coupon"})
    print(f"\nFigures enregistrees dans figures/   ({time.time() - chrono:.0f} s)")


if __name__ == "__main__":
    main()
