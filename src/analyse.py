"""
Ce que le prix apprend sur le produit : quel coupon est juste, quelle methode de tirage
est efficace, et pourquoi un autocall est difficile a couvrir pour la banque.
"""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import numpy as np

from src.exact import prix_exact
from src.monte_carlo import chemins, simuler, tirages
from src.produit import encaissements


def coupon_juste(produit, marche, prix_voulu=1.0):
    """
    Coupon annuel qui donne au produit la valeur voulue (100 % par defaut).

    Le prix est une droite en fonction du coupon : prix = capital + coupon * pente. Deux
    calculs suffisent pour la connaitre, avec les memes tirages dans les deux cas.
    """
    valoriser = prix_exact if marche.nb_actions == 1 else simuler
    capital = valoriser(replace(produit, coupon=0.0), marche)["prix"]
    pente = valoriser(replace(produit, coupon=1.0), marche)["prix"] - capital
    return (prix_voulu - capital) / pente


def erreur_type(produit, marche, methode, nb, repetitions):
    """
    Ecart typique entre un prix simule avec nb chemins et le prix exact, mesure en refaisant
    la simulation de nombreuses fois.
    """
    def un_prix(k):
        z = tirages(methode, nb, produit.nb_dates, np.random.default_rng([nb, k]))
        return encaissements(produit, marche, chemins(produit, marche, z))[0].mean()

    with ThreadPoolExecutor(max_workers=6) as equipe:  # 6 simulations en meme temps
        prix = np.array(list(equipe.map(un_prix, range(repetitions))))
    return np.sqrt(np.mean((prix - prix_exact(produit, marche)["prix"]) ** 2))


def correlation_des_opposes(produit, marche, nb=1_000_000):
    """
    Correlation entre la valeur du produit sur un chemin et sur le chemin oppose.

    Les tirages antithetiques multiplient la variance par (1 + correlation) : ils sont tres
    utiles si elle est proche de -1, et ne changent rien si elle est proche de 0.
    """
    z = tirages("antithetique", nb, produit.nb_dates, np.random.default_rng(1))
    valeur = encaissements(produit, marche, chemins(produit, marche, z))[0]
    return np.corrcoef(valeur[:nb // 2], valeur[nb // 2:])[0, 1]


def valeur_par_tendance(produit, marche, nb=1_000_000, groupes=10):
    """
    Valeur moyenne du produit selon que l'action a plutot baisse ou plutot monte.

    On classe les chemins par la moyenne de leurs tirages, puis on les coupe en groupes de
    meme taille, des plus fortes baisses aux plus fortes hausses.
    """
    z = tirages("brut", nb, produit.nb_dates, np.random.default_rng(1))
    valeur = encaissements(produit, marche, chemins(produit, marche, z))[0]
    ordre = np.argsort(z.mean(axis=1))
    return valeur[ordre].reshape(groupes, -1).mean(axis=1)


def avant_la_fin(produit, marche, attente, niveaux):
    """
    Valeur et delta du produit quand il ne reste que la derniere observation, dans
    `attente` annees, sans coupon en retard.

    delta = de combien varie la valeur quand l'action varie de 1. La banque doit detenir
    ce nombre d'actions pour se couvrir. Detenir l'action elle-meme, c'est un delta de 1.
    """
    dernier = replace(produit, maturite=1, observations_par_an=1)

    def valeur(niveau):
        return prix_exact(dernier, marche, depart=niveau, attente=attente)["prix"]

    h = 1e-4  # petit ecart pour mesurer la pente
    valeurs = np.array([valeur(s) for s in niveaux])
    deltas = np.array([(valeur(s + h) - valeur(s - h)) / (2 * h) for s in niveaux])
    return valeurs, deltas
