"""Génère l'aperçu visuel du README à partir des mêmes données.

Ce n'est pas une capture Power BI : c'est un résumé matplotlib des KPI
calculés par valider_et_calculer.py, pour illustrer les résultats.
"""

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from valider_et_calculer import calculer_kpis, charger  # noqa: E402

SORTIE = (Path(__file__).resolve().parent.parent
          / "apercu" / "apercu_indicateurs.png")
VERT = "#0f766e"
ORANGE = "#d97706"


def main():
    kpis = calculer_kpis(charger())
    fig, axes = plt.subplots(2, 2, figsize=(12, 7))
    fig.suptitle("Effectifs NovaMaison — indicateurs clés",
                 fontsize=14, fontweight="bold")

    mois = list(kpis["par_mois"])
    ax = axes[0][0]
    ax.plot(mois, [kpis["par_mois"][m]["effectif"] for m in mois],
            color=VERT, marker="o", markersize=3)
    ax.set_title("Effectif de fin de mois")
    ax.tick_params(axis="x", rotation=60, labelsize=7)

    ax = axes[0][1]
    ax.plot(mois,
            [kpis["par_mois"][m]["taux_absenteisme"] * 100 for m in mois],
            color=ORANGE, marker="o", markersize=3)
    ax.set_title("Absentéisme mensuel (%)")
    ax.tick_params(axis="x", rotation=60, labelsize=7)

    services = kpis["par_service_12_mois"]
    ax = axes[1][0]
    noms = sorted(services, key=lambda n: services[n]["turnover_12_mois"])
    ax.barh(noms,
            [services[n]["turnover_12_mois"] * 100 for n in noms],
            color=VERT)
    ax.set_title("Turnover 12 mois par service (%)")
    ax.tick_params(labelsize=8)

    ax = axes[1][1]
    noms = sorted(services, key=lambda n: services[n]["taux_absenteisme"])
    ax.barh(noms,
            [services[n]["taux_absenteisme"] * 100 for n in noms],
            color=ORANGE)
    ax.set_title("Absentéisme 12 mois par service (%)")
    ax.tick_params(labelsize=8)

    fig.tight_layout()
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(SORTIE, dpi=130)
    print(f"Aperçu écrit : {SORTIE}")


if __name__ == "__main__":
    main()
