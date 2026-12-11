"""Valide le modèle en étoile et calcule les KPI d'effectifs.

Les définitions appliquées ici sont exactement celles des mesures DAX
(powerbi/mesures.dax) et des vues SQL (sql/vues.sql) :

- effectif = stock de fin de période (photographie du dernier mois),
  jamais la somme des mois ;
- absentéisme = jours d'absence / jours ouvrés ;
- turnover sur 12 mois = sorties des 12 derniers mois / effectif
  mensuel moyen sur la même période ;
- salaire moyen lu sur les salariés-mois, avec une variante CDI pour
  ne pas mélanger les alternances au reste.
"""

import argparse
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent.parent
DOSSIER_DONNEES = DOSSIER / "donnees"


def lire_csv(nom):
    with (DOSSIER_DONNEES / nom).open(newline="", encoding="utf-8") as fichier:
        return list(csv.DictReader(fichier))


def charger():
    return {
        "mois": lire_csv("DimMois.csv"),
        "services": lire_csv("DimService.csv"),
        "contrats": lire_csv("DimContrat.csv"),
        "categories": lire_csv("DimCategorie.csv"),
        "sites": lire_csv("DimSite.csv"),
        "salaries": lire_csv("DimSalarie.csv"),
        "faits": lire_csv("FaitsEffectifs.csv"),
    }


def valider(donnees):
    """Lève AssertionError au premier problème d'intégrité rencontré."""
    faits = donnees["faits"]
    couples = [(int(f["MoisId"]), int(f["SalarieId"])) for f in faits]
    assert len(couples) == len(set(couples)), "couple mois/salarié en double"

    cles = {
        "MoisId": {int(m["MoisId"]) for m in donnees["mois"]},
        "SalarieId": {int(s["SalarieId"]) for s in donnees["salaries"]},
        "ServiceId": {int(s["ServiceId"]) for s in donnees["services"]},
        "ContratId": {int(c["ContratId"]) for c in donnees["contrats"]},
        "CategorieId": {int(c["CategorieId"])
                        for c in donnees["categories"]},
        "SiteId": {int(s["SiteId"]) for s in donnees["sites"]},
    }
    jours_par_mois = {int(m["MoisId"]): int(m["JoursOuvres"])
                      for m in donnees["mois"]}

    mois_par_salarie = defaultdict(list)
    for f in faits:
        for colonne, valeurs in cles.items():
            assert int(f[colonne]) in valeurs, f"{colonne} inconnu : {f}"
        assert int(f["JoursOuvres"]) == jours_par_mois[int(f["MoisId"])]
        assert 0 <= int(f["JoursAbsence"]) <= int(f["JoursOuvres"])
        assert float(f["SalaireBrut"]) > 0
        assert f["Entree"] in ("0", "1") and f["Sortie"] in ("0", "1")
        assert not (f["Entree"] == "1" and f["Sortie"] == "1")
        assert int(f["AncienneteMois"]) >= 0
        mois_par_salarie[int(f["SalarieId"])].append(f)

    # Parcours de chaque salarié : mois consécutifs, une seule entrée
    # éventuelle au premier mois, une seule sortie éventuelle au dernier,
    # ancienneté qui avance d'un mois à la fois.
    for salarie_id, lignes in mois_par_salarie.items():
        lignes.sort(key=lambda f: int(f["MoisId"]))
        mois_ids = [int(f["MoisId"]) for f in lignes]
        assert mois_ids == list(range(mois_ids[0], mois_ids[-1] + 1)), \
            f"mois non consécutifs pour le salarié {salarie_id}"
        assert sum(int(f["Entree"]) for f in lignes) <= 1
        assert sum(int(f["Sortie"]) for f in lignes) <= 1
        if lignes[0]["Entree"] == "1":
            assert int(lignes[0]["AncienneteMois"]) == 0
        if lignes[-1]["Sortie"] == "0":
            # Encore présent : il doit figurer au dernier mois du modèle.
            assert mois_ids[-1] == max(cles["MoisId"])
        anciennetes = [int(f["AncienneteMois"]) for f in lignes]
        assert anciennetes == list(range(
            anciennetes[0], anciennetes[0] + len(anciennetes)))
    return True


def _resume(lignes, dernier_mois_id):
    """KPI d'un périmètre. dernier_mois_id fixe la photographie
    d'effectif ; les flux portent sur toutes les lignes fournies."""
    photographie = [f for f in lignes
                    if int(f["MoisId"]) == dernier_mois_id]
    mois_presents = {int(f["MoisId"]) for f in lignes}
    effectifs_mensuels = [
        sum(1 for f in lignes if int(f["MoisId"]) == mois_id)
        for mois_id in mois_presents
    ]
    sorties = [f for f in lignes if f["Sortie"] == "1"]
    salaires = [float(f["SalaireBrut"]) for f in lignes]
    salaires_photographie = [float(f["SalaireBrut"]) for f in photographie]
    return {
        "effectif": len(photographie),
        "effectif_moyen": round(statistics.mean(effectifs_mensuels), 1)
        if effectifs_mensuels else None,
        "entrees": sum(int(f["Entree"]) for f in lignes),
        "sorties": len(sorties),
        "solde_net": sum(int(f["Entree"]) for f in lignes) - len(sorties),
        "taux_absenteisme": round(
            sum(int(f["JoursAbsence"]) for f in lignes)
            / sum(int(f["JoursOuvres"]) for f in lignes), 4),
        "jours_absence_par_salarie": round(
            sum(int(f["JoursAbsence"]) for f in lignes)
            / statistics.mean(effectifs_mensuels), 1)
        if effectifs_mensuels else None,
        "masse_salariale": round(sum(salaires), 2),
        "salaire_moyen": round(statistics.mean(salaires), 2),
        "salaire_median": round(statistics.median(salaires_photographie), 2)
        if salaires_photographie else None,
        "anciennete_mediane_ans": round(statistics.median(
            [int(f["AncienneteMois"]) for f in photographie]) / 12, 1)
        if photographie else None,
        "part_sorties_premiere_annee": round(
            sum(1 for f in sorties if int(f["AncienneteMois"]) < 12)
            / len(sorties), 4) if sorties else None,
    }


def _par_dimension(lignes, dimension, lignes_dim, colonne_id, colonne_nom,
                   dernier_mois_id):
    noms = {int(l[colonne_id]): l[colonne_nom] for l in lignes_dim}
    groupes = defaultdict(list)
    for f in lignes:
        groupes[noms[int(f[dimension])]].append(f)
    return {nom: _resume(groupe, dernier_mois_id)
            for nom, groupe in sorted(
                groupes.items(),
                key=lambda kv: -_resume(kv[1], dernier_mois_id)["effectif"])}


def calculer_kpis(donnees):
    faits = donnees["faits"]
    mois_ids = sorted(int(m["MoisId"]) for m in donnees["mois"])
    dernier = mois_ids[-1]
    douze_derniers = [f for f in faits if int(f["MoisId"]) > dernier - 12]
    premier_mois = [f for f in faits if int(f["MoisId"]) == mois_ids[0]]

    global_12 = _resume(douze_derniers, dernier)
    global_12["turnover_12_mois"] = round(
        global_12["sorties"] / global_12["effectif_moyen"], 4)

    par_service = _par_dimension(
        douze_derniers, "ServiceId", donnees["services"],
        "ServiceId", "Service", dernier)
    for resume in par_service.values():
        resume["turnover_12_mois"] = round(
            resume["sorties"] / resume["effectif_moyen"], 4) \
            if resume["effectif_moyen"] else None

    # Écart salarial femmes / hommes, brut puis à catégorie comparable.
    genre_par_salarie = {int(s["SalarieId"]): s["Genre"]
                         for s in donnees["salaries"]}
    categorie_par_id = {int(c["CategorieId"]): c["Categorie"]
                        for c in donnees["categories"]}
    photographie = [f for f in faits if int(f["MoisId"]) == dernier]
    salaires_genre = defaultdict(list)
    salaires_genre_categorie = defaultdict(list)
    for f in photographie:
        genre = genre_par_salarie[int(f["SalarieId"])]
        salaires_genre[genre].append(float(f["SalaireBrut"]))
        salaires_genre_categorie[
            (categorie_par_id[int(f["CategorieId"])], genre)
        ].append(float(f["SalaireBrut"]))

    def ecart(moyennes):
        return round((moyennes["Homme"] - moyennes["Femme"])
                     / moyennes["Homme"], 4)

    moyennes_genre = {genre: round(statistics.mean(valeurs), 2)
                      for genre, valeurs in salaires_genre.items()}
    ecarts_categorie = {}
    for categorie in categorie_par_id.values():
        moyennes = {
            genre: statistics.mean(
                salaires_genre_categorie[(categorie, genre)])
            for genre in ("Femme", "Homme")
            if salaires_genre_categorie[(categorie, genre)]
        }
        if len(moyennes) == 2:
            ecarts_categorie[categorie] = ecart(moyennes)

    contrats = _par_dimension(
        douze_derniers, "ContratId", donnees["contrats"],
        "ContratId", "Contrat", dernier)
    categories = _par_dimension(
        douze_derniers, "CategorieId", donnees["categories"],
        "CategorieId", "Categorie", dernier)

    par_mois = {}
    annee_mois = {int(m["MoisId"]): m["AnneeMois"] for m in donnees["mois"]}
    for mois_id in mois_ids:
        lignes = [f for f in faits if int(f["MoisId"]) == mois_id]
        par_mois[annee_mois[mois_id]] = _resume(lignes, mois_id)

    return {
        "global_12_mois": global_12,
        "effectif_premier_mois": len(premier_mois),
        "par_service_12_mois": par_service,
        "par_contrat_12_mois": contrats,
        "par_categorie_12_mois": categories,
        "par_mois": par_mois,
        "salaire_moyen_par_genre": moyennes_genre,
        "ecart_salarial_brut": ecart(moyennes_genre),
        "ecart_salarial_par_categorie": ecarts_categorie,
        "mois_couverts": len(mois_ids),
        "salaries_distincts": len(donnees["salaries"]),
        "lignes_faits": len(faits),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true",
                        help="afficher les KPI en JSON")
    args = parser.parse_args()
    donnees = charger()
    valider(donnees)
    kpis = calculer_kpis(donnees)
    if args.json:
        print(json.dumps(kpis, ensure_ascii=False, indent=2))
        return
    g = kpis["global_12_mois"]
    print("Modèle valide.")
    print(f"Effectif : {kpis['effectif_premier_mois']} au premier mois, "
          f"{g['effectif']} au dernier "
          f"({kpis['mois_couverts']} mois, {kpis['lignes_faits']} lignes, "
          f"{kpis['salaries_distincts']} salariés distincts)")
    print(f"Turnover 12 mois : {g['turnover_12_mois']:.1%} "
          f"({g['sorties']} sorties, {g['entrees']} entrées)")
    print(f"Absentéisme 12 mois : {g['taux_absenteisme']:.2%} "
          f"({g['jours_absence_par_salarie']} jours par salarié)")
    print(f"Masse salariale 12 mois : {g['masse_salariale']:,.0f} €")
    print(f"Salaire brut moyen : {g['salaire_moyen']:,.0f} €, "
          f"médian (dernier mois) : {g['salaire_median']:,.0f} €")
    print(f"Ancienneté médiane : {g['anciennete_mediane_ans']} ans")
    print(f"Écart salarial brut femmes/hommes : "
          f"{kpis['ecart_salarial_brut']:.1%}")
    print("\nPar service (12 derniers mois) :")
    for nom, r in kpis["par_service_12_mois"].items():
        print(f"  {nom} : effectif {r['effectif']}, "
              f"turnover {r['turnover_12_mois']:.1%}, "
              f"absentéisme {r['taux_absenteisme']:.2%}, "
              f"salaire moyen {r['salaire_moyen']:,.0f} €, "
              f"ancienneté médiane {r['anciennete_mediane_ans']} ans")


if __name__ == "__main__":
    main()
