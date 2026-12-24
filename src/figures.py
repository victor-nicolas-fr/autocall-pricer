"""
Les trois figures du README. Leurs textes sont en anglais, comme le README.

Chaque figure existe en deux versions, claire et sombre : GitHub affiche celle qui va
avec le theme choisi par le lecteur.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # on enregistre des images, sans ouvrir de fenetre
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter, NullLocator, PercentFormatter

DOSSIER = Path(__file__).resolve().parent.parent / "figures"
BLEU, ORANGE = "#257de0", "#f47230"  # lisibles sur les deux fonds

# "echeances" : trois bleus, du plus discret (loin de la maturite) au plus marque (proche)
CLAIR = {"suffixe": "", "fond": "#ffffff", "encre": "#191919", "encre_2": "#666666",
         "grille": "#e7e7e7", "axe": "#c2c2c2", "gris": "#b4b4b4",
         "echeances": ("#84b9f3", "#257de0", "#0e3d7e")}
SOMBRE = {"suffixe": "_dark", "fond": "#0d1117", "encre": "#f0f6fc", "encre_2": "#9198a1",
          "grille": "#21262d", "axe": "#3d444d", "gris": "#656c76",
          "echeances": ("#1b64be", "#519ced", "#cce3fd")}

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
    "font.size": 10, "axes.axisbelow": True, "ytick.left": False, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "legend.edgecolor": "none", "legend.framealpha": 1, "legend.fontsize": 9.5,
})


def appliquer(theme):
    """Regle les couleurs de toutes les figures dessinees ensuite."""
    fond, encre, encre_2 = theme["fond"], theme["encre"], theme["encre_2"]
    plt.rcParams.update({
        "axes.facecolor": fond, "savefig.facecolor": fond, "legend.facecolor": fond,
        "text.color": encre, "legend.labelcolor": encre_2, "axes.labelcolor": encre_2,
        "xtick.color": encre_2, "ytick.color": encre_2,
        "axes.edgecolor": theme["axe"], "grid.color": theme["grille"],
    })


def _deux_graphiques():
    return plt.subplots(1, 2, figsize=(11.5, 3.7), gridspec_kw={"wspace": 0.2})


def _titre(ax, titre, sous_titre, theme):
    ax.set_title(titre, loc="left", fontsize=12.5, fontweight="semibold", pad=26)
    ax.text(0, 1.035, sous_titre, transform=ax.transAxes, color=theme["encre_2"], fontsize=9.5)


def _enregistrer(fig, nom, theme):
    DOSSIER.mkdir(exist_ok=True)
    fig.savefig(DOSSIER / f"{nom}{theme['suffixe']}.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def figure_tirages(theme, nombres, erreurs, par_tendance):
    """
    erreurs      : {methode: erreur type pour chaque nombre de chemins}
    par_tendance : valeur moyenne du produit, des plus fortes baisses aux plus fortes hausses
    """
    fig, (g, d) = _deux_graphiques()
    g.plot(nombres, 1e4 * erreurs["brut"], color=theme["gris"], lw=5, solid_capstyle="round",
           label="Plain random draws")
    g.plot(nombres, 1e4 * erreurs["antithetique"], color=ORANGE, lw=1.6, marker="o", ms=5,
           label="Antithetic pairs")
    g.plot(nombres, 1e4 * erreurs["sobol"], color=BLEU, lw=1.6, marker="o", ms=5, label="Sobol points")
    g.set_xscale("log")
    g.set_yscale("log")
    g.set_xticks(nombres, [f"{n:,}" for n in nombres])
    g.set_yticks([3, 10, 30, 100], ["3", "10", "30", "100"])
    g.xaxis.set_minor_locator(NullLocator())
    g.yaxis.set_minor_locator(NullLocator())
    g.set_xlabel("Number of simulated paths")
    g.grid(axis="y")
    g.legend(loc="lower left")
    _titre(g, "Antithetic pairs bring nothing, Sobol points do",
           "Typical pricing error, in basis points of the nominal", theme)

    x = np.arange(1, len(par_tendance) + 1)
    valeurs = 100 * par_tendance
    d.axhline(100, color=theme["axe"], lw=1)
    d.plot(x, valeurs, color=BLEU, lw=1.6, marker="o", ms=5)
    for i, position in ((0, (17, -4)), (int(valeurs.argmax()), (0, 8)), (len(x) - 1, (0, 8))):
        d.annotate(f"{valeurs[i]:.0f}", (x[i], valeurs[i]), xytext=position,
                   textcoords="offset points", ha="center", fontweight="semibold")
    d.set_xticks([1, 5.5, 10], ["Strongest\nfalls", "Little\nchange", "Strongest\nrises"])
    d.tick_params(axis="x", length=0)
    d.set_ylim(50, 125)
    d.grid(axis="y")
    _titre(d, "Because a strong rise is not the best scenario",
           "Average value of the note, in % of the nominal, by group of paths", theme)
    _enregistrer(fig, "1_sampling", theme)


def figure_coupon(theme, volatilites, selon_volatilite, correlations, selon_correlation, reference):
    """reference : (volatilite, coupon juste) du produit de base, sur une seule action."""
    fig, (g, d) = _deux_graphiques()
    g.plot(volatilites, selon_volatilite, color=BLEU, lw=1.8)
    g.plot(*reference, marker="o", ms=8, color=BLEU, mec=theme["fond"], mew=1.5)
    g.annotate(f"{reference[1]:.1%} at {reference[0]:.0%} volatility", reference, xytext=(10, -14),
               textcoords="offset points", fontsize=9.5)
    g.set_xlabel("Volatility of the stock")
    _titre(g, "The more volatile the stock, the higher the coupon",
           "Yearly coupon that makes the note worth 100%, one stock", theme)

    d.plot(correlations, selon_correlation, color=BLEU, lw=1.8)
    d.axhline(reference[1], color=theme["encre_2"], lw=1.2, dashes=(6, 4))
    d.annotate("same note on one stock", (correlations[0], reference[1]), xytext=(2, -14),
               textcoords="offset points", color=theme["encre_2"], fontsize=9)
    d.set_xlabel("Correlation between the three stocks")
    _titre(d, "The less correlated the stocks, the higher the coupon",
           f"Same, worst of three stocks, {reference[0]:.0%} volatility each", theme)

    for ax, xs in ((g, volatilites), (d, correlations)):
        ax.set_xlim(xs[0], xs[-1])
        ax.set_ylim(0, 0.17)
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.grid(axis="y")
    _enregistrer(fig, "2_fair_coupon", theme)


def figure_couverture(theme, niveaux, courbes, barrieres):
    """
    courbes   : {temps restant: (valeurs, deltas)}, du plus loin au plus pres de la maturite
    barrieres : {niveau: nom affiche}
    """
    dernier_delta = list(courbes.values())[-1][1].max()
    fig, (g, d) = _deux_graphiques()
    for (nom, (valeurs, deltas)), couleur in zip(courbes.items(), theme["echeances"]):
        g.plot(niveaux, 100 * valeurs, color=couleur, lw=1.8, label=nom)
        d.plot(niveaux, deltas, color=couleur, lw=1.8, label=f"{nom}: up to {deltas.max():.0f}")
    g.legend(loc="lower right", title="Time left", title_fontsize=9.5, alignment="left")
    d.legend(loc="upper right", title="Time left", title_fontsize=9.5, alignment="left")
    for barriere, nom in barrieres.items():
        g.annotate(nom, (barriere, 114), xytext=(4, 0), textcoords="offset points",
                   color=theme["encre_2"], fontsize=9)
    g.set_ylim(40, 118)
    d.set_ylim(0, 24)
    for ax in (g, d):
        ax.set_xlim(niveaux[0], niveaux[-1])
        ax.set_xlabel("Stock level, in % of its initial level")
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{100 * x:.0f}"))
        ax.grid(axis="y")
        for barriere in barrieres:
            ax.axvline(barriere, color=theme["encre_2"], lw=1, dashes=(2, 3), zorder=0)
    _titre(g, "Near the end, the value falls off a cliff at 60%",
           "Value of the note, in % of the nominal", theme)
    _titre(d, f"The day before, the hedge swings from 0 to {dernier_delta:.0f} shares",
           "Delta of the note (the stock itself has a delta of 1)", theme)
    _enregistrer(fig, "3_hedging", theme)
